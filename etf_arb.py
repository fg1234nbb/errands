import numpy as np
import pandas as pd

from ..common import Result
from ..schema import Col, FileSpec
from .base import Model


class ETFPremiumArb(Model):
    key = "etf_arb"
    name = "ETF premium/discount arbitrage (index arbitrage)"
    family = "Index / ETF arbitrage"
    concept = ("An ETF's price should equal the value of its underlying basket (NAV). Authorised participants create or redeem shares when the "
               "ETF trades rich or cheap, which pins the price to NAV. The trade: sell a rich ETF and buy its basket (or the reverse) and "
               "unwind as the gap closes. True index arbitrage is intraday and latency-driven; this daily model captures the slower part, "
               "premium/discount mean-reversion, so it is a conservative research proxy.")
    risks = ("Stale NAV for international ETFs (time-zone gap makes 'premium' an artefact), basket tracking error, creation/redemption fees, "
             "borrow cost on short ETF, discount widening in stress (Mar 2020 bond ETFs).")
    simplifications = ("Uses official end-of-day NAV, equal capital per ETF, signal at the close and P&L of ETF return minus NAV return the next day(s); "
                       "no intraday iNAV, no creation unit economics beyond a flat cost.")
    SPECS = [FileSpec("etf_nav.csv", "End-of-day ETF market close and official NAV per share. Use US-domestic-equity or Treasury ETFs first (NAV timing is clean).",
                      [Col("date", "date", "Trading date", example="2024-03-15"),
                       Col("ticker", "str", "ETF ticker", example="SPY"),
                       Col("close", "float", "ETF closing market price", positive=True, example="512.34"),
                       Col("nav", "float", "Official NAV per share for the same date", positive=True, example="512.10")],
                      key=("date", "ticker"), history="3+ years, 3+ ETFs",
                      sources="ETF issuer websites (daily NAV/premium-discount history downloads), Bloomberg (NAV, INAV), Morningstar Direct")]
    DEFAULTS = dict(entry_prem=0.0030, exit_prem=0.0005, max_hold=5, cost_bps=6.0, borrow_bps=40.0, gross_per_etf=None)

    def run(self, data):
        p = self.p
        df = data["etf_nav.csv"]
        close = df.pivot_table(index="date", columns="ticker", values="close").sort_index()
        nav = df.pivot_table(index="date", columns="ticker", values="nav").sort_index()
        prem = close / nav - 1
        n = close.shape[1]
        alloc = p["gross_per_etf"] or 1.0 / n
        diff = close.pct_change() - nav.pct_change()
        total = pd.Series(0.0, index=close.index)
        trades = []
        for tkr in close.columns:
            pr, d = prem[tkr].values, diff[tkr].fillna(0).values
            state, held = 0, 0
            pos = np.zeros(len(pr))
            for t in range(len(pr)):
                if not np.isfinite(pr[t]):
                    state = 0
                elif state == 0:
                    if pr[t] > p["entry_prem"]:
                        state, held = -1, 0
                    elif pr[t] < -p["entry_prem"]:
                        state, held = 1, 0
                    if state:
                        trades.append({"date": close.index[t], "ticker": tkr, "side": "short ETF/long basket" if state < 0 else "long ETF/short basket", "premium": pr[t]})
                else:
                    held += 1
                    if abs(pr[t]) < p["exit_prem"] or held >= p["max_hold"] or (state == -1 and pr[t] < 0) or (state == 1 and pr[t] > 0):
                        state = 0
                pos[t] = state
            sp = pd.Series(pos, index=close.index)
            held_prev = sp.shift(1).fillna(0)
            gross = held_prev * pd.Series(d, index=close.index)
            turn = sp.diff().abs().fillna(sp.abs())
            costs = turn * 2 * p["cost_bps"] / 1e4 + (held_prev < 0) * p["borrow_bps"] / 1e4 / 252
            total += alloc * (gross - costs)
        res = Result(self.name, total, pd.DataFrame(trades), {"premium": prem})
        res.extras["avg_abs_premium_bps"] = float(prem.abs().stack().mean() * 1e4)
        res.notes.append(f"Average |premium| in your data: {res.extras['avg_abs_premium_bps']:.1f} bps. "
                         "If it is below the cost assumption (2 legs x cost_bps) there is nothing to harvest.")
        return res
