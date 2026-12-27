"""Multi-signal / machine-learning family: #6 PDT-style ensemble, #7 Medallion-style weak signals,
#8 low-volatility / betting-against-beta."""
import numpy as np
import pandas as pd

from .base import (Strategy, ann_vol, long_short_quantile, proportional_neutral,
                   rebalance_every, xs_rank_corr, zscore_xs)


class PDTEnsemble(Strategy):
    """#6  'PDT' = Process Driven Trading, Peter Muller's group at Morgan Stanley. The idea:
    many modest, diversified signals (trend, reversal, value-like, risk), blended by statistical
    evidence of how well each has recently worked, run as one systematic book. The real PDT
    models are proprietary - this is the architecture, not the secret sauce."""
    key = "pdt"
    name = "PDT-style multi-signal ensemble"
    universe = "equities"
    family = "Multi-factor"
    horizon = "weeks"
    ic_window = 126
    fwd = 5
    quantile = 0.2
    gross = 2.0
    rebalance = 5
    PARAMS = ("ic_window", "fwd", "quantile", "gross", "rebalance")

    def signals(self, p):
        r1 = p.pct_change()
        return {
            "mom_12_1": p.shift(21) / p.shift(252) - 1,
            "reversal_5d": -(p / p.shift(5) - 1),
            "trend_200d": p / p.rolling(200).mean() - 1,
            "low_vol": -r1.rolling(60).std(),
            "lt_reversal": -(p.shift(63) / p.shift(504) - 1),     # long-horizon 'value proxy'
        }

    def weights(self, p):
        sigs = {k: zscore_xs(v) for k, v in self.signals(p).items()}
        fwd_ret = p.shift(-self.fwd) / p - 1
        blend, wsum = 0, 0
        for k, z in sigs.items():
            # IC at t uses forward returns realised by t; shift so only known information is used
            ic = xs_rank_corr(z, fwd_ret).shift(self.fwd)
            wk = ic.rolling(self.ic_window, min_periods=40).mean().clip(lower=0)
            wk = wk.fillna(0.0)
            blend = blend + z.fillna(0.0).mul(wk, axis=0)
            wsum = wsum + wk
        # before any signal has evidence, fall back to equal weighting of momentum+trend
        fallback = (sigs["mom_12_1"].fillna(0) + sigs["trend_200d"].fillna(0)) / 2
        score = blend.div(wsum.replace(0, np.nan), axis=0).where(wsum > 0, fallback)
        score = score.where(p.notna())
        return rebalance_every(long_short_quantile(score, self.quantile, self.gross), self.rebalance)


class MedallionStyle(Strategy):
    """#7  Renaissance Technologies / Medallion Fund (Jim Simons, Elwyn Berlekamp, Henry Laufer,
    Peter Brown, Robert Mercer). Principle: thousands of tiny, short-horizon, statistically weak
    edges, combined by regression, traded at high frequency with obsessive cost control; win
    slightly more than 50% of trades, millions of times. This version is a daily-bar, pooled ridge
    regression on lagged return features - a teaching model, NOT their system (which uses intraday
    data, proprietary signals and execution)."""
    key = "medallion"
    name = "Renaissance/Medallion-style weak-signal ML"
    universe = "equities"
    family = "ML / high-turnover"
    horizon = "days"
    train_days = 504
    retrain_every = 21
    ridge = 50.0
    gross = 2.0
    smooth = 3                 # average predictions over N days to cut turnover
    PARAMS = ("train_days", "retrain_every", "ridge", "gross", "smooth")

    def _features(self, p):
        r = p.pct_change()
        vol = r.rolling(20).std()
        feats = {}
        for h in (1, 2, 3, 5, 10, 21):
            feats[f"r{h}"] = (p / p.shift(h) - 1) / (vol * np.sqrt(h))
        feats["dist_ma50"] = p / p.rolling(50).mean() - 1
        feats["vol_ratio"] = vol / r.rolling(120).std()
        feats["rev_1_vs_mkt"] = r - r.mean(axis=1).values[:, None]
        return {k: zscore_xs(v) for k, v in feats.items()}

    def weights(self, p):
        feats = self._features(p)
        names = list(feats)
        X = np.stack([feats[k].values for k in names], axis=-1)           # T x N x F
        ret = p.pct_change()
        y = zscore_xs(ret.shift(-1)).values                               # next-day xs z-return
        T, N, F = X.shape
        pred = np.full((T, N), np.nan)
        coefs = None
        for t in range(self.train_days + 60, T):
            if (t - self.train_days - 60) % self.retrain_every == 0:
                lo, hi = max(0, t - self.train_days), t - 1               # y[hi] needs ret[hi+1] <= t
                Xt, yt = X[lo:hi].reshape(-1, F), y[lo:hi].reshape(-1)
                m = ~np.isnan(Xt).any(1) & ~np.isnan(yt)
                if m.sum() < 500:
                    coefs = None
                else:
                    A = Xt[m]
                    coefs = np.linalg.solve(A.T @ A + self.ridge * m.sum() / 1000 * np.eye(F), A.T @ yt[m])
            if coefs is not None:
                xt = X[t]
                ok = ~np.isnan(xt).any(1)
                pred[t, ok] = xt[ok] @ coefs
        score = pd.DataFrame(pred, index=p.index, columns=p.columns)
        score = score.rolling(self.smooth, min_periods=1).mean() if self.smooth > 1 else score
        return proportional_neutral(score, self.gross)


class LowVolBAB(Strategy):
    """#8  Betting-against-beta / low volatility (Frazzini-Pedersen 2014, Black 1972, AQR).
    Leverage-constrained investors overpay for high-beta stocks, so low-beta stocks earn
    more per unit of risk. Long levered low-beta, short de-levered high-beta, beta-neutral."""
    key = "bab"
    name = "Betting-against-beta / low-vol"
    universe = "equities"
    family = "Factor (risk)"
    horizon = "months"
    beta_window = 252
    shrink = 0.4
    rebalance = 21
    gross_per_leg = 1.0
    PARAMS = ("beta_window", "shrink", "rebalance", "gross_per_leg")

    def weights(self, p):
        r = p.pct_change()
        mkt = r.mean(axis=1)                                    # equal-weight universe as market proxy
        cov = r.rolling(self.beta_window, min_periods=120).cov(mkt)
        beta_raw = cov.div(mkt.rolling(self.beta_window, min_periods=120).var(), axis=0)
        beta = (1 - self.shrink) * beta_raw + self.shrink * 1.0
        rk = beta.rank(axis=1)
        k = beta.notna().sum(axis=1)
        z = rk.sub((k + 1) / 2, axis=0)
        wl_raw = (-z).clip(lower=0)                              # low beta -> long
        wh_raw = z.clip(lower=0)                                 # high beta -> short
        wl = wl_raw.div(wl_raw.sum(axis=1).replace(0, np.nan), axis=0)
        wh = wh_raw.div(wh_raw.sum(axis=1).replace(0, np.nan), axis=0)
        bl = (wl * beta).sum(axis=1)
        bh = (wh * beta).sum(axis=1)
        w = wl.mul(self.gross_per_leg / bl, axis=0) - wh.mul(self.gross_per_leg / bh, axis=0)
        w = w.clip(-0.5, 0.5).fillna(0.0)
        return rebalance_every(w, self.rebalance)
