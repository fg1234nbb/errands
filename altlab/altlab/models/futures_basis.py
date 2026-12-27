import numpy as np
import pandas as pd

from ..common import Result
from ..schema import Col, FileSpec
from .base import Model


class FuturesBasisArb(Model):
    key = "futures_basis"
    name = "Index futures cash-and-carry arbitrage (basis trade)"
    family = "Index / ETF arbitrage"
    concept = ("Futures fair value = spot x exp((r - q) x time-to-expiry). If the future is rich, buy the index (or basket) and sell the future, "
               "financing at r and collecting dividends q; if cheap, do the reverse. At expiry the future equals spot, so the mispricing is locked in. "
               "This is the original 'index arbitrage' of the 1980s (and the program-trading blamed in 1987).")
    risks = ("Execution slippage on 500 stocks, dividend forecast errors, financing/borrow spreads, margin calls on the futures leg, "
             "tracking error if you trade an ETF instead of the basket.")
    simplifications = ("Continuous compounding, constant per-contract r and q as supplied, closing prices (no intraday), "
                       "financing at the supplied rate, flat bps cost per leg, hold to expiry or until mispricing closes.")
    SPECS = [FileSpec("futures_basis.csv", "Daily futures settlement with matching spot index level, one row per (date, contract).",
                      [Col("date", "date", "Trading date", example="2024-03-15"),
                       Col("contract", "str", "Contract id, e.g. ESM4", example="ESM4"),
                       Col("expiry", "date", "Final settlement date of the contract", example="2024-06-21"),
                       Col("futures_price", "float", "Daily settlement price (index points)", positive=True, example="5120.25"),
                       Col("spot", "float", "Cash index level at the same close (e.g. S&P 500)", positive=True, example="5101.50"),
                       Col("rate", "float", "Financing rate to expiry as a continuously compounded decimal (OIS/SOFR/T-bill)", example="0.0530"),
                       Col("div_yield", "float", "Expected dividend yield to expiry, continuous decimal (implied or forecast)", example="0.0135")],
                      key=("date", "contract"), min_rows=30, history="Multiple contracts / 3+ years",
                      sources="CME settlements via your broker/vendor (Barchart, Norgate, Databento, Bloomberg); index level and dividend futures/implied yield from Bloomberg/Refinitiv")]
    DEFAULTS = dict(entry_thr=0.0020, exit_thr=0.0003, min_days=3, max_positions=3, cost_bps=3.0, hold_to_expiry=False)

    def run(self, data):
        p = self.p
        df = data["futures_basis.csv"].sort_values(["contract", "date"])
        idx = pd.DatetimeIndex(sorted(df["date"].unique()))
        total = pd.Series(0.0, index=idx)
        trades = []
        alloc = 1.0 / p["max_positions"]
        occupancy = pd.Series(0, index=idx)
        for c, g in df.groupby("contract"):
            g = g.set_index("date").reindex(idx).dropna(subset=["futures_price"])
            if len(g) < 5:
                continue
            tau = ((g["expiry"] - g.index).dt.days / 365.0).clip(lower=0)
            fair = g["spot"] * np.exp((g["rate"] - g["div_yield"]) * tau)
            mis = (g["futures_price"] - fair) / g["spot"]
            dt = pd.Series(g.index, index=g.index).diff().dt.days.fillna(0) / 365.0
            state, S0 = 0, np.nan
            sv = np.zeros(len(g))
            for t in range(len(g)):
                tdays = tau.iloc[t] * 365
                if state == 0:
                    if occupancy.loc[g.index[t]] < p["max_positions"] and tdays > p["min_days"]:
                        if mis.iloc[t] > p["entry_thr"]:
                            state, S0 = 1, g["spot"].iloc[t]
                        elif mis.iloc[t] < -p["entry_thr"]:
                            state, S0 = -1, g["spot"].iloc[t]
                        if state:
                            trades.append({"date": g.index[t], "contract": c, "side": "long spot/short future" if state > 0 else "short spot/long future", "mispricing_bps": mis.iloc[t] * 1e4})
                else:
                    done = tdays <= 0 or (not p["hold_to_expiry"] and abs(mis.iloc[t]) < p["exit_thr"])
                    if done:
                        state = 0
                sv[t] = state
            s = pd.Series(sv, index=g.index)
            held = s.shift(1).fillna(0)
            S, F = g["spot"], g["futures_price"]
            pnl = held * ((S.diff()) + g["div_yield"] * S.shift(1) * dt - g["rate"] * S.shift(1) * dt - F.diff())
            ret = pnl / S.shift(1)
            cost = s.diff().abs().fillna(s.abs()) * 2 * p["cost_bps"] / 1e4
            total = total.add(alloc * (ret.fillna(0) - cost.fillna(0)).reindex(idx).fillna(0), fill_value=0)
            occupancy = occupancy.add((s != 0).astype(int).reindex(idx).fillna(0).astype(int), fill_value=0)
        res = Result(self.name, total, pd.DataFrame(trades), {})
        res.notes.append("Entry threshold is in fraction of spot (0.002 = 20 bps). Compare it with your real round-trip execution cost before believing results.")
        return res
