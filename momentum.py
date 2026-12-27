"""Trend / momentum family: #1 time-series momentum, #2 cross-sectional momentum,
#11 Turtle (Donchian) breakout, #15 dual-momentum tactical allocation."""
import numpy as np
import pandas as pd

from .base import Strategy, ann_vol, long_short_quantile, rebalance_every


class TimeSeriesMomentum(Strategy):
    """#1  Trend following / managed futures (Moskowitz-Ooi-Pedersen 2012, the CTA playbook).
    Long each asset whose past `lookback`-day return is positive, short if negative, each
    position scaled to a constant risk budget."""
    key = "tsmom"
    name = "Time-series momentum (CTA trend)"
    universe = "assets"
    family = "Trend"
    horizon = "weeks-months"
    lookback = 252
    asset_vol_target = 0.15
    max_gross = 3.0
    rebalance = 5
    PARAMS = ("lookback", "asset_vol_target", "max_gross", "rebalance")

    def weights(self, p):
        sig = np.sign(p / p.shift(self.lookback) - 1)
        vol = ann_vol(p, 60)
        n = p.notna().sum(axis=1).replace(0, np.nan)
        w = sig * (self.asset_vol_target / vol)
        w = w.div(n, axis=0)
        g = w.abs().sum(axis=1)
        w = w.mul((self.max_gross / g).clip(upper=1.0), axis=0)
        return rebalance_every(w.fillna(0.0), self.rebalance)


class CrossSectionalMomentum(Strategy):
    """#2  Jegadeesh-Titman (1993) 12-1 momentum: buy last year's winners, short losers,
    skipping the most recent month (short-term reversal). The most replicated anomaly in finance."""
    key = "xsmom"
    name = "Cross-sectional momentum (12-1)"
    universe = "equities"
    family = "Momentum"
    horizon = "months"
    lookback = 252
    skip = 21
    quantile = 0.2
    gross = 2.0
    rebalance = 21
    PARAMS = ("lookback", "skip", "quantile", "gross", "rebalance")

    def weights(self, p):
        score = p.shift(self.skip) / p.shift(self.lookback) - 1
        return rebalance_every(long_short_quantile(score, self.quantile, self.gross), self.rebalance)


class TurtleBreakout(Strategy):
    """#11  Richard Dennis' Turtle Traders (1983-): Donchian channel breakouts, volatility-
    based position sizing ("N"), cut losers, let winners run. Close-only version."""
    key = "turtle"
    name = "Turtle / Donchian breakout"
    universe = "assets"
    family = "Trend"
    horizon = "weeks-months"
    entry = 55
    exit = 20
    risk_per_unit = 0.005       # 0.5% of equity per 1 'N' move
    max_gross = 3.0
    PARAMS = ("entry", "exit", "risk_per_unit", "max_gross")

    def weights(self, p):
        hi_e, lo_e = p.shift(1).rolling(self.entry).max(), p.shift(1).rolling(self.entry).min()
        hi_x, lo_x = p.shift(1).rolling(self.exit).max(), p.shift(1).rolling(self.exit).min()
        daily_vol = p.pct_change().rolling(20).std()
        unit = (self.risk_per_unit / daily_vol).clip(upper=4.0)     # 1 "unit" in weight terms
        pos = pd.DataFrame(0.0, index=p.index, columns=p.columns)
        pv, hev, lev, hxv, lxv = p.values, hi_e.values, lo_e.values, hi_x.values, lo_x.values
        state = np.zeros(p.shape[1])
        out = np.zeros(p.shape)
        for t in range(len(p)):
            px = pv[t]
            long_in, short_in = px > hev[t], px < lev[t]
            long_out, short_out = px < lxv[t], px > hxv[t]
            for j in range(p.shape[1]):
                if np.isnan(hev[t, j]) or np.isnan(px[j]):
                    continue
                if state[j] == 0:
                    state[j] = 1 if long_in[j] else (-1 if short_in[j] else 0)
                elif state[j] == 1 and (long_out[j] or short_in[j]):
                    state[j] = -1 if short_in[j] else 0
                elif state[j] == -1 and (short_out[j] or long_in[j]):
                    state[j] = 1 if long_in[j] else 0
            out[t] = state
        w = pd.DataFrame(out, index=p.index, columns=p.columns) * unit
        g = w.abs().sum(axis=1)
        w = w.mul((self.max_gross / g).clip(upper=1.0), axis=0)
        return w.fillna(0.0)


class DualMomentum(Strategy):
    """#15  Gary Antonacci's Global Equities Momentum: relative momentum (US vs ex-US) picks
    the stronger equity market; absolute momentum (vs T-bills) moves to bonds in bear markets."""
    key = "dualmom"
    name = "Dual momentum (GEM tactical allocation)"
    universe = "gem"
    family = "Tactical allocation"
    horizon = "months"
    lookback = 252
    rebalance = 21
    us, intl, bills, bonds = "SPY", "EFA", "SHY", "AGG"
    PARAMS = ("lookback", "rebalance")

    def weights(self, p):
        r = p / p.shift(self.lookback) - 1
        best_is_us = r[self.us] >= r[self.intl]
        best = np.where(best_is_us, r[self.us], r[self.intl])
        risk_on = pd.Series(best, index=p.index) > r[self.bills]
        w = pd.DataFrame(0.0, index=p.index, columns=p.columns)
        w[self.us] = (risk_on & best_is_us).astype(float)
        w[self.intl] = (risk_on & ~best_is_us).astype(float)
        w[self.bonds] = (~risk_on).astype(float)
        w[r[self.us].isna() | r[self.intl].isna() | r[self.bills].isna()] = 0.0
        return rebalance_every(w, self.rebalance)
