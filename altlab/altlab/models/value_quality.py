import numpy as np
import pandas as pd

from ..common import Result, weights_backtest
from ..schema import Col, FileSpec
from .base import Model


def _z(s, clip=3.0):
    s = s.replace([np.inf, -np.inf], np.nan)
    lo, hi = s.quantile(0.01), s.quantile(0.99)
    s = s.clip(lo, hi)
    return ((s - s.mean()) / s.std()).clip(-clip, clip)


class ValueQuality(Model):
    key = "value_quality"
    name = "Fundamental value + quality (Fama-French HML, Greenblatt, Novy-Marx)"
    family = "Fundamental factor"
    concept = ("Buy cheap stocks (high book/market, earnings yield, EBIT/EV - Fama & French 1992, Graham, Greenblatt's 'magic formula') that are also "
               "profitable (gross profit / assets - Novy-Marx 2013, ROE), and short expensive, low-quality ones. Value and quality are "
               "negatively correlated, so combining them is smoother than either alone. The AQR/Dimensional/Fama-French core factor recipe.")
    risks = "Long value droughts (2010-2020), value traps, accounting-restatement and look-ahead errors in fundamentals data, sector bets."
    simplifications = ("Monthly rebalance; fundamentals become usable `lag_days` after the filing date (point-in-time); equal weight top/bottom quantile; "
                       "optional sector neutrality if a sector column is supplied; no industry-adjusted ratios, no Piotroski F-score.")
    SPECS = [
        FileSpec("prices.csv", "Daily prices per stock: adjusted close for returns and the raw close for market cap.",
                 [Col("date", "date", "Trading date", example="2024-03-15"),
                  Col("ticker", "str", "Ticker (stable id such as PERMNO/ISIN is better than reused tickers)", example="AAPL"),
                  Col("adj_close", "float", "Dividend- and split-adjusted close", positive=True, example="171.37"),
                  Col("close", "float", "Unadjusted close as traded on the date", positive=True, example="172.62")],
                 key=("date", "ticker"), history="10+ years, 100+ stocks for sensible quintiles (include delisted names!)",
                 sources="CRSP/Compustat via WRDS, Sharadar, Norgate, Bloomberg, Tiingo, Polygon"),
        FileSpec("fundamentals.csv", "One row per company per reporting period. Trailing-twelve-month (TTM) flows, period-end balance-sheet items.",
                 [Col("ticker", "str", "Matches prices.csv", example="AAPL"),
                  Col("period_end", "date", "Fiscal period end", example="2023-12-31"),
                  Col("filing_date", "date", "Date the numbers became PUBLIC (10-Q/10-K filing or earnings release). Critical for avoiding look-ahead", example="2024-02-02"),
                  Col("book_equity", "float", "Total shareholders' equity", example="62146"),
                  Col("net_income_ttm", "float", "Net income, trailing 12 months", example="97000"),
                  Col("gross_profit_ttm", "float", "Gross profit (revenue - COGS), TTM", example="170782"),
                  Col("ebit_ttm", "float", "Operating income (EBIT), TTM", example="114301"),
                  Col("total_assets", "float", "Total assets", positive=True, example="352583"),
                  Col("total_debt", "float", "Short + long term debt", example="111088"),
                  Col("cash", "float", "Cash and equivalents", example="73100"),
                  Col("shares_out", "float", "Shares outstanding (same unit scale as the other items per share, e.g. millions)", positive=True, example="15550"),
                  Col("sector", "str", "Optional sector label for sector-neutral ranking", required=False, example="Technology")],
                 key=("ticker", "period_end"), min_rows=100, freq="quarterly", history="10+ years",
                 sources="SEC EDGAR Financial Statement Data Sets (free, has filing dates), Compustat (use the report date RDQ), Sharadar SF1, FactSet, Bloomberg. Keep all amounts in the same currency/unit scale; shares_out x close must equal market cap in that unit"),
    ]
    DEFAULTS = dict(lag_days=2, max_age_days=540, w_value=0.5, w_quality=0.5, quantile=0.2, gross=2.0,
                    sector_neutral=False, rebalance=21, cost_bps=10.0, borrow_bps=50.0, min_names=20)

    def run(self, data):
        p = self.p
        pr = data["prices.csv"]
        adj = pr.pivot_table(index="date", columns="ticker", values="adj_close").sort_index().ffill(limit=5)
        raw = pr.pivot_table(index="date", columns="ticker", values="close").sort_index().ffill(limit=5)
        fu = data["fundamentals.csv"].copy()
        fu["avail"] = fu["filing_date"] + pd.Timedelta(days=p["lag_days"])
        fu = fu.sort_values("avail")
        idx = adj.index
        pos = np.busday_count("2000-01-03", idx.values.astype("datetime64[D]"))
        reb = [d for d, ps in zip(idx, pos) if ps % p["rebalance"] == 0]
        W = pd.DataFrame(np.nan, index=idx, columns=adj.columns)
        holdings = []
        has_sector = "sector" in fu.columns and fu["sector"].notna().any()
        for d in reb:
            avail = fu[(fu["avail"] <= d) & (fu["period_end"] >= d - pd.Timedelta(days=p["max_age_days"]))]
            if avail.empty:
                continue
            latest = avail.groupby("ticker").tail(1).set_index("ticker")
            latest = latest[latest.index.isin(adj.columns)]
            px = raw.loc[d].reindex(latest.index)
            mc = px * latest["shares_out"]
            ev = mc + latest["total_debt"].fillna(0) - latest["cash"].fillna(0)
            f = pd.DataFrame({
                "bm": np.where(latest["book_equity"] > 0, latest["book_equity"] / mc, np.nan),
                "ep": latest["net_income_ttm"] / mc,
                "ebit_ev": np.where(ev > 0, latest["ebit_ttm"] / ev, np.nan),
                "gp_assets": latest["gross_profit_ttm"] / latest["total_assets"],
                "roe": np.where(latest["book_equity"] > 0, latest["net_income_ttm"] / latest["book_equity"], np.nan),
            }, index=latest.index).dropna(how="all")
            if len(f) < p["min_names"]:
                continue
            groups = [(None, f.index)]
            if p["sector_neutral"] and has_sector:
                sec = latest.loc[f.index, "sector"].fillna("NA")
                groups = [(s, sec.index[sec == s]) for s in sec.unique() if (sec == s).sum() >= 8]
            score = pd.Series(np.nan, index=f.index)
            for _, g in groups:
                fg = f.loc[g]
                value = pd.concat([_z(fg["bm"]), _z(fg["ep"]), _z(fg["ebit_ev"])], axis=1).mean(axis=1)
                quality = pd.concat([_z(fg["gp_assets"]), _z(fg["roe"])], axis=1).mean(axis=1)
                score.loc[g] = p["w_value"] * value + p["w_quality"] * quality
            score = score.dropna()
            k = max(1, int(round(len(score) * p["quantile"])))
            longs, shorts = score.nlargest(k).index, score.nsmallest(k).index
            row = pd.Series(0.0, index=adj.columns)
            row[longs] = p["gross"] / 2 / k
            row[shorts] = -p["gross"] / 2 / k
            W.loc[d] = row.values
            holdings.append({"date": d, "n_scored": len(score), "longs": ", ".join(longs[:8]) + (" ..." if k > 8 else ""),
                             "shorts": ", ".join(shorts[:8]) + (" ..." if k > 8 else "")})
        W = W.ffill().fillna(0.0)
        net, w, turn = weights_backtest(adj, W, p["cost_bps"], p["borrow_bps"])
        res = Result(self.name, net, pd.DataFrame(holdings), {"weights": w, "turnover_pa": float(turn.mean() * 252)})
        res.notes.append("Sanity check your data: filing_date must be the public release date, not period_end. Using period_end creates look-ahead bias that flatters value strategies.")
        return res
