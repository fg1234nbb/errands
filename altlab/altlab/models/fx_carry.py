import numpy as np
import pandas as pd

from ..common import Result, weights_backtest
from ..schema import Col, FileSpec
from .base import Model


class FXCarry(Model):
    key = "fx_carry"
    name = "FX carry trade"
    family = "Macro / currency"
    concept = ("Borrow in low-interest-rate currencies and invest in high-rate ones. Under uncovered interest parity the high-yielder should "
               "depreciate enough to cancel the extra interest, but empirically it does not (the 'forward premium puzzle'), so carry earns a premium "
               "- compensation for crash risk: carry unwinds violently in a risk-off shock (Aug 1998 yen, 2008, Aug 2024). "
               "Implementation: each month go long the top-k yielders and short the bottom-k funders against USD.")
    risks = "Sudden carry unwinds (negative skew), central-bank regime changes, intervention, bid/ask widening in stress, pegs breaking."
    simplifications = ("Return = spot move + interest differential accrued daily (no forward points, no rollover timing, no deposit-vs-swap basis); "
                       "equal weight per leg; optional volatility de-gearing.")
    SPECS = [
        FileSpec("fx_spot.csv", "Daily spot exchange rates expressed as USD per 1 unit of each currency (so a rise = currency appreciates vs USD).",
                 [Col("date", "date", "Date", example="2024-03-15"),
                  Col("currency", "str", "ISO code: EUR, JPY, GBP, AUD, NZD, CAD, CHF, NOK, SEK, MXN, ...", example="AUD"),
                  Col("usd_per_unit", "float", "USD per one unit of currency (invert quotes like USDJPY: 1/USDJPY)", positive=True, example="0.6532")],
                 key=("date", "currency"), history="10+ years, 8+ currencies",
                 sources="Refinitiv/Bloomberg WM-Reuters fixes, OANDA, Dukascopy, FRED (H.10 daily rates), ECB reference rates"),
        FileSpec("short_rates.csv", "Daily short-term interest rates per currency INCLUDING USD (3-month interbank / deposit / OIS - be consistent across currencies).",
                 [Col("date", "date", "Date", example="2024-03-15"),
                  Col("currency", "str", "ISO code; must include USD", example="AUD"),
                  Col("rate", "float", "Annual rate as a decimal (0.0435 = 4.35%)", example="0.0435")],
                 key=("date", "currency"), history="same as spot",
                 sources="FRED / OECD / central-bank sites (monthly series work: forward-filled), Bloomberg OIS/deposit curves; match tenor across currencies"),
    ]
    DEFAULTS = dict(n_long=3, n_short=3, rebalance=21, vol_filter=True, vol_window=60, vol_quantile=0.85, derisk=0.5,
                    cost_bps=3.0, include=None)

    def run(self, data):
        p = self.p
        spot = data["fx_spot.csv"].pivot_table(index="date", columns="currency", values="usd_per_unit").sort_index().ffill(limit=5)
        rate = data["short_rates.csv"].pivot_table(index="date", columns="currency", values="rate").sort_index().reindex(spot.index, method="ffill")
        if "USD" not in rate.columns:
            raise ValueError("short_rates.csv must include currency USD")
        ccys = [c for c in spot.columns if c in rate.columns and c != "USD" and (p["include"] is None or c in p["include"])]
        if len(ccys) < p["n_long"] + p["n_short"]:
            raise ValueError(f"need at least {p['n_long'] + p['n_short']} currencies with both spot and rates; have {len(ccys)}")
        spot, carry_rate = spot[ccys], rate[ccys].sub(rate["USD"], axis=0)
        w = pd.DataFrame(0.0, index=spot.index, columns=ccys)
        idx = spot.index
        pos = np.busday_count("2000-01-03", idx.values.astype("datetime64[D]"))
        last = None
        for t, d in enumerate(idx):
            if pos[t] % p["rebalance"] == 0 or last is None:
                r = carry_rate.loc[d].dropna()
                if len(r) >= p["n_long"] + p["n_short"]:
                    rk = r.sort_values()
                    ww = pd.Series(0.0, index=ccys)
                    ww[rk.index[-p["n_long"]:]] = 1.0 / p["n_long"]
                    ww[rk.index[:p["n_short"]]] = -1.0 / p["n_short"]
                    last = ww
            if last is not None:
                w.iloc[t] = last.values
        if p["vol_filter"]:
            rv = spot.pct_change().rolling(p["vol_window"]).std().mean(axis=1)
            thr = rv.expanding(min_periods=250).quantile(p["vol_quantile"])
            scale = pd.Series(np.where(rv > thr, p["derisk"], 1.0), index=idx)
            w = w.mul(scale, axis=0)
        extra = carry_rate.shift(1) / 252.0
        net, wx, turn = weights_backtest(spot, w, cost_bps=p["cost_bps"], borrow_bps=0.0, extra_return=extra)
        res = Result(self.name, net, None, {"weights": wx})
        res.extras["avg_carry_pa"] = float((wx * carry_rate).sum(axis=1).mean())
        res.notes.append(f"Average carry earned on the book: {res.extras['avg_carry_pa']*100:.2f}% p.a. (before spot moves). Crash risk shows up in Skew and MaxDD.")
        return res
