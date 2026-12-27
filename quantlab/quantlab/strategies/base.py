"""Strategy interface + shared helpers."""
from __future__ import annotations

import numpy as np
import pandas as pd


class Strategy:
    key = "base"
    name = "Base"
    universe = "equities"       # key into quantlab.data.UNIVERSES
    family = ""
    horizon = ""
    is_stream = False           # True => provides returns() instead of weights()
    needs_history = 300         # bars required before the first signal (paper trading fetch window)

    def __init__(self, **params):
        for k, v in params.items():
            if not hasattr(self, k):
                raise TypeError(f"{self.key}: unknown parameter '{k}'")
            setattr(self, k, v)

    # --- weight-book strategies implement this: target weights at each close -------------
    def weights(self, prices: pd.DataFrame) -> pd.DataFrame:
        raise NotImplementedError

    # --- return-stream strategies (options) implement this instead ------------------------
    def returns(self, prices: pd.DataFrame):
        return None

    def params(self) -> dict:
        return {k: getattr(self, k) for k in self.__class__.PARAMS}

    PARAMS: tuple = ()


# ------------------------------- helpers -----------------------------------------------
def rebalance_every(w: pd.DataFrame, n: int) -> pd.DataFrame:
    """Hold weights fixed between rebalances (every n bars)."""
    if n <= 1:
        return w
    # anchor to the calendar (business days since 2000-01-03) so the schedule does not shift
    # when the data window start moves - important for live/paper trading
    pos = np.busday_count("2000-01-03", w.index.values.astype("datetime64[D]"))
    mask = pos % n == 0
    return w.where(pd.Series(mask, index=w.index), np.nan).ffill()


def ann_vol(prices: pd.DataFrame, span=60) -> pd.DataFrame:
    return prices.pct_change().ewm(span=span, min_periods=20).std() * np.sqrt(252)


def zscore_xs(df: pd.DataFrame) -> pd.DataFrame:
    return df.sub(df.mean(axis=1), axis=0).div(df.std(axis=1).replace(0, np.nan), axis=0)


def long_short_quantile(score: pd.DataFrame, q=0.2, gross=2.0) -> pd.DataFrame:
    """Dollar-neutral: equal-weight top q (long) and bottom q (short). gross = total |w|."""
    r = score.rank(axis=1, pct=True)
    n = score.notna().sum(axis=1)
    k = np.maximum(1, (n * q).round())
    rk = score.rank(axis=1, ascending=False, method="first")
    long = (rk.le(k, axis=0)) & score.notna()
    rk2 = score.rank(axis=1, ascending=True, method="first")
    short = (rk2.le(k, axis=0)) & score.notna()
    wl = long.astype(float).div(long.sum(axis=1).replace(0, np.nan), axis=0) * gross / 2
    ws = short.astype(float).div(short.sum(axis=1).replace(0, np.nan), axis=0) * gross / 2
    return (wl - ws).fillna(0.0)


def proportional_neutral(score: pd.DataFrame, gross=2.0) -> pd.DataFrame:
    """Weights proportional to demeaned score, scaled to |w| sum = gross."""
    s = score.sub(score.mean(axis=1), axis=0)
    return s.div(s.abs().sum(axis=1).replace(0, np.nan), axis=0).mul(gross).fillna(0.0)


def xs_rank_corr(a: pd.DataFrame, b: pd.DataFrame) -> pd.Series:
    """Row-wise Spearman correlation (information coefficient)."""
    ra, rb = a.rank(axis=1), b.rank(axis=1)
    mask = ra.notna() & rb.notna()
    ra, rb = ra.where(mask), rb.where(mask)
    ra = ra.sub(ra.mean(axis=1), axis=0)
    rb = rb.sub(rb.mean(axis=1), axis=0)
    num = (ra * rb).sum(axis=1)
    den = np.sqrt((ra ** 2).sum(axis=1) * (rb ** 2).sum(axis=1))
    return num / den.replace(0, np.nan)
