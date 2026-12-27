import numpy as np
import pandas as pd

from ..common import Result, bs_call
from ..schema import Col, FileSpec
from ._hedged import hedged_book
from .base import Model, pivot_prices

STOCK = FileSpec("stock_prices.csv", "Daily closing prices of the underlying stocks.",
                 [Col("date", "date", "Trading date", example="2024-03-15"),
                  Col("ticker", "str", "Underlying ticker", example="ABCD"),
                  Col("close", "float", "Closing price per share, split-adjusted but NOT dividend-adjusted", positive=True, example="12.34")],
                 key=("date", "ticker"), history="2+ years (60 trading days are burned for the volatility estimate)",
                 sources="Any EOD vendor (Bloomberg, Refinitiv, Polygon, Tiingo, Norgate), Yahoo for rough work")


class WarrantHedge(Model):
    key = "warrant_hedge"
    name = "Warrant hedging (Thorp-Kassouf)"
    family = "Derivatives relative value"
    concept = ("Ed Thorp and Sheen Kassouf (1967, 'Beat the Market') showed warrants are often mispriced against their stock. "
               "Buy the cheap warrant and short the right number of shares (the hedge ratio, i.e. the option delta) so stock moves "
               "cancel; you keep the mispricing plus convexity profit as the warrant converges to fair value. Rich warrants are the mirror image.")
    risks = ("Model error (volatility is estimated, not observed); wide warrant bid/ask; hard-to-borrow stock and recalls; dilution, "
             "reset and call features that change value; illiquidity near expiry.")
    simplifications = ("European Black-Scholes, realised volatility, no dilution adjustment, no early-exercise value, "
                       "no call/redemption clause, continuous dividend yield, daily delta re-hedge at the close.")
    SPECS = [
        STOCK,
        FileSpec("warrant_prices.csv", "Daily closing price of each warrant (per warrant).",
                 [Col("date", "date", "Trading date", example="2024-03-15"),
                  Col("warrant_id", "str", "Unique id for the warrant (any string)", example="ABCD.WS"),
                  Col("price", "float", "Closing price per warrant", positive=True, example="2.15")],
                 key=("date", "warrant_id"), history="Whole life of each warrant you want to test",
                 sources="Bloomberg/Refinitiv; SPAC and rights-issue warrants are the most plentiful modern universe (prices from any EOD vendor that lists .WS tickers)"),
        FileSpec("warrant_terms.csv", "One row per warrant with its contract terms.",
                 [Col("warrant_id", "str", "Matches warrant_prices.csv", example="ABCD.WS"),
                  Col("underlying", "str", "Underlying ticker, matches stock_prices.csv", example="ABCD"),
                  Col("strike", "float", "Exercise price per share", positive=True, example="11.50"),
                  Col("expiry", "date", "Expiration date", example="2028-03-15"),
                  Col("ratio", "float", "Shares received per warrant (e.g. 1, 0.5, 0.25)", positive=True, example="1"),
                  Col("dividend_yield", "float", "Annual dividend yield of the stock as a decimal", required=False, example="0.00")],
                 key=("warrant_id",), min_rows=1, freq="static", history="n/a",
                 sources="Prospectus / SEC filings (S-1, 8-K for SPACs), vendor reference data"),
        FileSpec("rates.csv", "Risk-free rate time series. If omitted the `rate` parameter (default 2%) is used.",
                 [Col("date", "date", "Date", example="2024-03-15"),
                  Col("rate", "float", "Annual continuously-compounded risk-free rate as a decimal", example="0.045")],
                 optional=True, sources="FRED (DGS3MO etc.)"),
    ]
    DEFAULTS = dict(vol_window=60, vol_floor=0.15, entry=0.12, exit=0.03, stop=0.60, allow_short=True,
                    min_days=30, max_positions=10, max_gross_per_position=2.0,
                    cost_bps=60.0, borrow_bps=500.0, rate=0.02, vol_override=None)

    def run(self, data):
        p = self.p
        px = pivot_prices(data["stock_prices.csv"], "ticker", "close")
        wp = pivot_prices(data["warrant_prices.csv"], "warrant_id", "price")
        terms = data["warrant_terms.csv"].set_index("warrant_id")
        ids = [i for i in wp.columns if i in terms.index and terms.loc[i, "underlying"] in px.columns]
        if not ids:
            raise ValueError("No warrant ids match both warrant_terms.csv and stock_prices.csv")
        idx = wp.index.intersection(px.index)
        px, wp = px.loc[idx], wp.loc[idx, ids]
        r = self._rates(data, idx)
        fair, dsh, valid = (pd.DataFrame(np.nan, index=idx, columns=ids) for _ in range(3))
        carry = pd.DataFrame(0.0, index=idx, columns=ids)
        tick_of = {}
        for i in ids:
            t = terms.loc[i]
            tick_of[i] = t["underlying"]
            S = px[t["underlying"]]
            vol = (np.log(S).diff().rolling(p["vol_window"]).std() * np.sqrt(252)).clip(lower=p["vol_floor"])
            if p["vol_override"]:
                vol = vol * 0 + p["vol_override"]
            q = 0.0 if pd.isna(t.get("dividend_yield", np.nan)) else t["dividend_yield"]
            T = ((t["expiry"] - idx).days.values) / 365.25
            c, d = bs_call(S.values, t["strike"], T, vol.values, r.values, q)
            fair[i], dsh[i] = t["ratio"] * c, t["ratio"] * d
            valid[i] = (T * 365.25 > p["min_days"]) & np.isfinite(c) & (c > 1e-6) & wp[i].notna().values & vol.notna().values
        net, st, mis, w, trades = hedged_book(px, wp, fair, dsh, carry, tick_of, valid.astype(bool), p)
        res = Result(self.name, net, trades, {"mispricing": mis, "state": st, "weights": w})
        res.notes.append("Warrant spreads are wide: default cost is 60 bps per traded notional. Test sensitivity with -p cost_bps=...")
        return res

    def _rates(self, data, idx):
        if "rates.csv" in data:
            return data["rates.csv"].set_index("date")["rate"].reindex(idx, method="ffill").fillna(self.p["rate"])
        return pd.Series(self.p["rate"], index=idx)
