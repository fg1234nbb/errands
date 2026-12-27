import numpy as np
import pandas as pd

from ..common import Result
from ..schema import Col, FileSpec
from .base import Model, pivot_prices
from .warrants import STOCK as _STOCK


class MergerArb(Model):
    key = "merger_arb"
    name = "Merger (risk) arbitrage"
    family = "Event-driven"
    concept = ("After a takeover is announced the target trades below the deal value. The arbitrageur buys the target (and, in a stock deal, "
               "shorts the acquirer's shares in the exchange ratio) and collects the spread when the deal closes. It is effectively "
               "selling insurance against deal failure: many small gains, occasional large losses when a deal breaks.")
    risks = "Deal breaks (regulatory, financing, shareholder vote), long timelines, crowded positions in market stress, hidden selection bias in deal data."
    simplifications = ("Enters at the close `entry_lag` trading days after announcement; holds to the recorded resolution date; equal capital per deal "
                       "(max_deals at once); no bump/competing bids logic; short rebate ignored; idle cash earns `cash_rate`.")
    SPECS = [
        FileSpec("stock_prices.csv", "Daily closing prices of every target AND acquirer in deals.csv (include the days after delisting if available).",
                 _STOCK.cols, key=("date", "ticker"), history="From a month before the first announcement to the last resolution date",
                 sources="CRSP / Bloomberg / Refinitiv for delisted names (Yahoo drops delisted tickers, so it cannot test breaks reliably)"),
        FileSpec("deals.csv", "One row per announced deal, INCLUDING deals that failed. Dropping failed deals ruins the backtest.",
                 [Col("deal_id", "str", "Unique id", example="D001"),
                  Col("target", "str", "Target ticker", example="TGT"),
                  Col("acquirer", "str", "Acquirer ticker; leave blank for all-cash deals or private buyers", required=False, example="ACQ"),
                  Col("announce_date", "date", "First public announcement date", example="2023-02-01"),
                  Col("expected_close", "date", "Expected completion date at announcement (used for annualised spread)", example="2023-08-01"),
                  Col("cash_per_share", "float", "Cash paid per target share (0 for pure stock deals)", example="45.00"),
                  Col("exchange_ratio", "float", "Acquirer shares per target share (0 for all-cash)", example="0"),
                  Col("outcome", "str", "How it ended", choices=("completed", "terminated", "pending"), example="completed"),
                  Col("resolution_date", "date", "Date the deal closed or was terminated (blank if pending)", required=False, example="2023-07-20")],
                 key=("deal_id",), min_rows=5, freq="event", history="At least 5 years / 100+ deals for meaningful statistics",
                 sources="SDC Platinum, FactSet Mergers, Bloomberg MA, Refinitiv Deals; free-but-laborious: 8-K press releases on SEC EDGAR"),
    ]
    DEFAULTS = dict(entry_lag=1, min_ann_spread=0.04, max_spread=0.40, max_deals=15, cost_bps=15.0, cash_rate=0.0, round_trip=True)

    def run(self, data):
        p = self.p
        px = pivot_prices(data["stock_prices.csv"], "ticker", "close", ffill_limit=3)
        deals = data["deals.csv"].copy()
        deals["acquirer"] = deals["acquirer"].fillna("").replace("<NA>", "")
        deals = deals[deals["target"].isin(px.columns)].sort_values("announce_date")
        idx = px.index
        daily = np.zeros(len(idx))
        active_count = np.zeros(len(idx), dtype=int)
        rows = []
        alloc = 1.0 / p["max_deals"]
        for _, dl in deals.iterrows():
            pos = idx.searchsorted(dl["announce_date"], side="right") - 1 + p["entry_lag"]
            if pos < 1 or pos >= len(idx):
                continue
            e = idx[pos]
            res_date = dl["resolution_date"] if pd.notna(dl["resolution_date"]) else idx[-1]
            x = idx.searchsorted(res_date, side="right") - 1
            x = min(max(x, pos), len(idx) - 1)
            tgt = px[dl["target"]]
            acq = px[dl["acquirer"]] if dl["acquirer"] and dl["acquirer"] in px.columns else None
            ratio = float(dl["exchange_ratio"]) if pd.notna(dl["exchange_ratio"]) else 0.0
            if ratio > 0 and acq is None:
                continue
            P0 = tgt.iloc[pos]
            if not np.isfinite(P0):
                continue
            value = (dl["cash_per_share"] if pd.notna(dl["cash_per_share"]) else 0.0) + (ratio * acq.iloc[pos] if ratio > 0 else 0.0)
            spread = value / P0 - 1
            days = max(1, (dl["expected_close"] - e).days)
            ann = spread * 365 / days
            info = {"deal_id": dl["deal_id"], "target": dl["target"], "entry": e, "exit": idx[x], "outcome": dl["outcome"],
                    "spread": spread, "ann_spread": ann}
            # unaffected price = close before announcement
            u = idx.searchsorted(dl["announce_date"], side="left") - 1
            if u >= 0 and np.isfinite(tgt.iloc[u]) and value > tgt.iloc[u]:
                info["implied_prob"] = (P0 - tgt.iloc[u]) / (value - tgt.iloc[u])
            # entry filters use only information known at entry
            if not (spread > 0 and ann >= p["min_ann_spread"] and spread <= p["max_spread"]):
                info["taken"] = False
                rows.append(info)
                continue
            if active_count[pos:x + 1].max() >= p["max_deals"]:
                info["taken"] = False
                rows.append(info)
                continue
            seg = slice(pos + 1, x + 1)
            pnl = tgt.diff().iloc[seg].fillna(0.0).values
            if ratio > 0:
                pnl = pnl - ratio * acq.diff().iloc[seg].fillna(0.0).values
            capital = P0                                         # per target share (hedge is margin-funded)
            r = pnl / capital
            cost = p["cost_bps"] / 1e4 * (1 + (ratio * acq.iloc[pos] / P0 if ratio > 0 else 0))
            r[0] -= cost
            if p["round_trip"]:
                r[-1] -= cost
            daily[seg] += alloc * r
            active_count[pos:x + 1] += 1
            info["taken"] = True
            info["return_on_capital"] = float(np.prod(1 + r) - 1)
            rows.append(info)
        invested = np.minimum(active_count, p["max_deals"]) * alloc
        ret = pd.Series(daily + (1 - invested) * p["cash_rate"] / 252, index=idx)
        table = pd.DataFrame(rows)
        res = Result(self.name, ret, table, {"deals": table})
        if len(table) and table["taken"].any():
            t = table[table.taken]
            res.extras["completed_avg"] = t[t.outcome == "completed"]["return_on_capital"].mean()
            res.extras["terminated_avg"] = t[t.outcome == "terminated"]["return_on_capital"].mean()
            res.extras["break_rate"] = (t.outcome == "terminated").mean()
            res.notes.append(f"{len(t)} deals traded of {len(table)} seen; break rate {res.extras['break_rate']:.1%}")
        res.notes.append("If your deals file only contains completed deals the result is meaningless (survivorship). Include terminated deals.")
        return res
