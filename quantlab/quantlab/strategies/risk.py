"""Risk-based allocation family: #9 risk parity, #10 volatility targeting,
#14 yield-curve steepener / flattener (duration-neutral, swap-like)."""
import numpy as np
import pandas as pd

from .base import Strategy, ann_vol, rebalance_every


class RiskParity(Strategy):
    """#9  Bridgewater's All Weather / risk parity (Ray Dalio, Bob Prince, 1996). Allocate
    equal RISK, not equal dollars, across stocks, bonds, commodities, gold; lever the whole
    thing to a target volatility. Pays off when growth/inflation surprises are balanced."""
    key = "riskparity"
    name = "Risk parity (All Weather style)"
    universe = "assets"
    family = "Allocation"
    horizon = "months"
    vol_window = 60
    target_vol = 0.10
    max_leverage = 2.5
    rebalance = 21
    PARAMS = ("vol_window", "target_vol", "max_leverage", "rebalance")

    def weights(self, p):
        r = p.pct_change()
        vol = r.rolling(self.vol_window).std() * np.sqrt(252)
        inv = 1 / vol
        w = inv.div(inv.sum(axis=1), axis=0)
        # portfolio vol using full covariance
        T = len(p)
        lev = pd.Series(np.nan, index=p.index)
        rv = r.values
        wv = w.values
        for t in range(self.vol_window, T):
            win = rv[t - self.vol_window + 1:t + 1]
            if np.isnan(win).any() or np.isnan(wv[t]).any():
                continue
            cov = np.cov(win, rowvar=False) * 252
            pv = np.sqrt(wv[t] @ cov @ wv[t])
            lev.iloc[t] = min(self.max_leverage, self.target_vol / pv) if pv > 0 else 1.0
        w = w.mul(lev, axis=0).fillna(0.0)
        return rebalance_every(w, self.rebalance)


class VolTargeting(Strategy):
    """#10  Volatility-managed portfolios (Moreira & Muir 2017) - the engine behind risk-control
    indices and many target-vol funds. Scale exposure inversely to trailing volatility: take less
    risk when markets are turbulent (volatility clusters, returns per unit of risk fall)."""
    key = "voltarget"
    name = "Volatility targeting (managed vol)"
    universe = "spy"
    family = "Risk overlay"
    horizon = "weeks"
    target_vol = 0.10
    window = 21
    max_leverage = 1.5
    rebalance = 5
    PARAMS = ("target_vol", "window", "max_leverage", "rebalance")

    def weights(self, p):
        vol = p.pct_change().ewm(span=self.window).std() * np.sqrt(252)
        w = (self.target_vol / vol).clip(upper=self.max_leverage)
        return rebalance_every(w.fillna(0.0), self.rebalance)


class CurveTrade(Strategy):
    """#14  Yield-curve steepener/flattener - a rates-swap style relative-value trade, here built
    with duration-matched Treasury ETFs (equal DV01 on each leg) so only the CURVE SHAPE is
    bet, not the level of rates. Direction follows trailing momentum of the spread. Rates desks
    run the same trade with swaps/futures; ETFs make it accessible with free data."""
    key = "curve"
    name = "Curve steepener/flattener (duration-neutral)"
    universe = "curve"
    family = "Rates relative value"
    horizon = "weeks-months"
    front, back = "SHY", "TLT"
    dur_front, dur_back = 1.9, 17.5
    mom_window = 63
    target_vol = 0.06
    max_leverage = 8.0
    rebalance = 5
    PARAMS = ("mom_window", "target_vol", "max_leverage", "rebalance")

    def weights(self, p):
        r = p.pct_change()
        wf, wb = self.dur_back, -self.dur_front                       # DV01-neutral
        scale = abs(wf) + abs(wb)
        wf, wb = wf / scale, wb / scale
        spread_ret = wf * r[self.front] + wb * r[self.back]           # steepener P&L (long front, short back)
        mom = spread_ret.rolling(self.mom_window).sum()
        sign = np.sign(mom)
        vol = spread_ret.rolling(60).std() * np.sqrt(252)
        lev = (self.target_vol / vol).clip(upper=self.max_leverage)
        w = pd.DataFrame(0.0, index=p.index, columns=p.columns)
        w[self.front] = sign * lev * wf
        w[self.back] = sign * lev * wb
        return rebalance_every(w.fillna(0.0), self.rebalance)
