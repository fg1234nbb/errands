"""Backtest engine.

Convention (no look-ahead): a strategy produces target weights at the CLOSE of day t using
data up to and including t. Those weights are executed at that close and earn the return of
day t+1. Costs are charged on turnover; shorts pay a borrow fee.

Strategies that are not simple weight books (option strategies) provide `returns()` instead
and handle their own costs.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

TRADING_DAYS = 252


@dataclass
class Result:
    name: str
    returns: pd.Series                 # net daily returns
    equity: pd.Series                  # starts at 1.0
    weights: pd.DataFrame | None       # executed weights (None for return-stream strategies)
    turnover: pd.Series | None
    metrics: dict = field(default_factory=dict)


def run_backtest(strategy, prices: pd.DataFrame, cost_bps=5.0, borrow_bps=30.0, cash_rate=0.0) -> Result:
    """cost_bps: one-way cost per unit of traded notional (commission + spread + impact).
    borrow_bps: annual fee on short notional. cash_rate: annual yield on un-invested cash."""
    stream = strategy.returns(prices)
    if stream is not None:
        net = stream.reindex(prices.index).fillna(0.0)
        w = turn = None
    else:
        w_tgt = strategy.weights(prices).reindex(prices.index).fillna(0.0)
        w_tgt = w_tgt.reindex(columns=prices.columns).fillna(0.0)
        w = w_tgt.shift(1).fillna(0.0)                      # trade at close t, earn t+1
        ret = prices.pct_change().fillna(0.0).clip(-0.5, 0.5)
        gross = (w * ret).sum(axis=1)
        turn = w.diff().abs().sum(axis=1)
        turn.iloc[0] = w.iloc[0].abs().sum()
        shorts = (-w.clip(upper=0)).sum(axis=1)
        cash = (1.0 - w.sum(axis=1)).clip(lower=0)
        net = (gross - turn * cost_bps / 1e4 - shorts * borrow_bps / 1e4 / TRADING_DAYS
               + cash * cash_rate / TRADING_DAYS)
    # drop the warm-up period where the strategy holds nothing
    active = (w.abs().sum(axis=1) > 0) if w is not None else (net != 0)
    if active.any():
        first = active.idxmax()
        net, w, turn = net.loc[first:], (w.loc[first:] if w is not None else None), (turn.loc[first:] if turn is not None else None)
    equity = (1 + net).cumprod()
    res = Result(strategy.name, net, equity, w, turn)
    res.metrics = metrics(net, turn)
    return res


def metrics(r: pd.Series, turnover: pd.Series | None = None, bench: pd.Series | None = None) -> dict:
    r = r.dropna()
    if len(r) < 20:
        return {}
    yrs = len(r) / TRADING_DAYS
    eq = (1 + r).cumprod()
    cagr = eq.iloc[-1] ** (1 / yrs) - 1
    vol = r.std() * np.sqrt(TRADING_DAYS)
    downside = r[r < 0].std() * np.sqrt(TRADING_DAYS)
    dd = eq / eq.cummax() - 1
    m = {
        "CAGR": cagr,
        "Vol": vol,
        "Sharpe": r.mean() * TRADING_DAYS / vol if vol > 0 else np.nan,
        "Sortino": r.mean() * TRADING_DAYS / downside if downside and downside > 0 else np.nan,
        "MaxDD": dd.min(),
        "Calmar": cagr / abs(dd.min()) if dd.min() < 0 else np.nan,
        "HitRate": (r > 0).mean(),
        "Skew": r.skew(),
        "WorstDay": r.min(),
        "TotalRet": eq.iloc[-1] - 1,
        "Years": yrs,
    }
    if turnover is not None:
        m["Turnover/yr"] = turnover.mean() * TRADING_DAYS
    if bench is not None:
        b = bench.reindex(r.index).fillna(0)
        cov = np.cov(r, b)
        m["Beta"] = cov[0, 1] / cov[1, 1] if cov[1, 1] > 0 else np.nan
        m["Corr"] = np.corrcoef(r, b)[0, 1]
    return m


def compare(results: dict[str, Result], bench: pd.Series | None = None) -> pd.DataFrame:
    rows = {}
    for k, res in results.items():
        m = metrics(res.returns, res.turnover, bench)
        rows[k] = m
    df = pd.DataFrame(rows).T
    return df


def fmt_table(df: pd.DataFrame) -> str:
    pct = ["CAGR", "Vol", "MaxDD", "HitRate", "WorstDay", "TotalRet"]
    out = df.copy()
    for c in out.columns:
        if c in pct:
            out[c] = out[c].map(lambda x: f"{x*100:6.1f}%" if pd.notna(x) else "   n/a")
        elif c == "Years":
            out[c] = out[c].map(lambda x: f"{x:4.1f}")
        else:
            out[c] = out[c].map(lambda x: f"{x:6.2f}" if pd.notna(x) else "   n/a")
    return out.to_string()
