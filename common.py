"""Shared utilities: result object, metrics, Black-Scholes, weight-book backtester."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.stats import norm

TD = 252


@dataclass
class Result:
    name: str
    returns: pd.Series
    trades: pd.DataFrame | None = None
    extras: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)

    @property
    def equity(self):
        return (1 + self.returns.fillna(0)).cumprod()

    def metrics(self):
        return metrics(self.returns)


def metrics(r: pd.Series) -> dict:
    r = r.dropna()
    r = r.loc[r.ne(0).idxmax():] if r.ne(0).any() else r
    if len(r) < 20:
        return {}
    yrs = len(r) / TD
    eq = (1 + r).cumprod()
    vol = r.std() * math.sqrt(TD)
    dd = eq / eq.cummax() - 1
    cagr = eq.iloc[-1] ** (1 / yrs) - 1
    return {"CAGR": cagr, "Vol": vol, "Sharpe": r.mean() * TD / vol if vol > 0 else np.nan,
            "MaxDD": dd.min(), "Calmar": cagr / abs(dd.min()) if dd.min() < 0 else np.nan,
            "HitRate": (r > 0).mean(), "Skew": r.skew(), "WorstDay": r.min(), "Years": yrs}


def fmt_metrics(m: dict) -> str:
    pct = {"CAGR", "Vol", "MaxDD", "HitRate", "WorstDay"}
    return "  ".join(f"{k} {m[k]*100:.1f}%" if k in pct else f"{k} {m[k]:.2f}" for k in m)


# ---------------------------------------------------------------- Black-Scholes (vectorised)
def bs_call(S, K, T, sigma, r=0.0, q=0.0):
    S, K, T, sigma = (np.asarray(x, dtype=float) for x in (S, K, T, sigma))
    T = np.maximum(T, 1e-8)
    sigma = np.maximum(sigma, 1e-4)
    d1 = (np.log(S / K) + (r - q + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    price = S * np.exp(-q * T) * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    delta = np.exp(-q * T) * norm.cdf(d1)
    return price, delta


# ---------------------------------------------------------------- weight-book backtester
def weights_backtest(prices: pd.DataFrame, target_w: pd.DataFrame, cost_bps=5.0, borrow_bps=30.0,
                     lag=1, extra_return: pd.DataFrame | None = None):
    """target_w decided at close t earns return of day t+lag.
    extra_return: per-asset daily carry/accrual added to the asset return (same shape as prices)."""
    target_w = target_w.reindex(prices.index).reindex(columns=prices.columns).fillna(0.0)
    w = target_w.shift(lag).fillna(0.0)
    ret = prices.pct_change().fillna(0.0).clip(-0.9, 5.0)
    if extra_return is not None:
        ret = ret + extra_return.reindex_like(ret).fillna(0.0)
    gross = (w * ret).sum(axis=1)
    turn = w.diff().abs().sum(axis=1)
    turn.iloc[0] = w.iloc[0].abs().sum()
    shorts = (-w.clip(upper=0)).sum(axis=1)
    net = gross - turn * cost_bps / 1e4 - shorts * borrow_bps / 1e4 / TD
    return net, w, turn
