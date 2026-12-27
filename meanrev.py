"""Mean-reversion / statistical-arbitrage family:
#3 short-term reversal, #4 pairs trading (Morgan Stanley APT desk),
#5 PCA / factor-residual stat-arb (Avellaneda-Lee; arbitrage-pricing-theory residuals)."""
import itertools
import warnings

import numpy as np
import pandas as pd

from .base import Strategy, proportional_neutral, rebalance_every


class ShortTermReversal(Strategy):
    """#3  Contrarian / liquidity provision (Lehmann 1990, Lo-MacKinlay 1990, Khandani-Lo 2007).
    Last week's losers bounce, winners fade - the premium for providing liquidity. This is
    the trade that blew up in the August 2007 'quant quake' described in The Quants."""
    key = "streversal"
    name = "Short-term reversal (contrarian)"
    universe = "equities"
    family = "Mean reversion"
    horizon = "days"
    lookback = 5
    hold = 5
    gross = 2.0
    PARAMS = ("lookback", "hold", "gross")

    def weights(self, p):
        score = -(p / p.shift(self.lookback) - 1)
        return rebalance_every(proportional_neutral(score, self.gross), self.hold)


class PairsTrading(Strategy):
    """#4  Pairs trading / 'APT' - Morgan Stanley's Automated Proprietary Trading group
    (Nunzio Tartaglia, 1980s) and Gatev-Goetzmann-Rouwenhorst (2006). Find cointegrated
    stocks, short the spread when it is stretched, close when it reverts."""
    key = "pairs"
    name = "Pairs trading (APT desk)"
    universe = "equities"
    family = "Stat arb"
    horizon = "days-weeks"
    formation = 252
    trade_window = 63
    n_pairs = 8
    candidates = 40
    entry_z = 2.0
    exit_z = 0.5
    stop_z = 4.0
    max_pvalue = 0.05
    gross = 2.0
    needs_history = 320
    PARAMS = ("formation", "trade_window", "n_pairs", "entry_z", "exit_z", "stop_z", "gross")

    def _select(self, lp):
        from statsmodels.tsa.stattools import coint
        corr = lp.diff().corr().values
        cols = list(lp.columns)
        pairs = [(corr[i, j], i, j) for i, j in itertools.combinations(range(len(cols)), 2)]
        pairs.sort(reverse=True)
        out = []
        for c, i, j in pairs[: self.candidates]:
            y, x = lp.iloc[:, i].values, lp.iloc[:, j].values
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    pval = coint(y, x)[1]
            except Exception:  # noqa: BLE001
                continue
            if pval > self.max_pvalue:
                continue
            h, a = np.polyfit(x, y, 1)
            spread = y - h * x - a
            # half-life of mean reversion from AR(1)
            ds, lag = np.diff(spread), spread[:-1]
            b = np.polyfit(lag, ds, 1)[0]
            if b >= 0:
                continue
            hl = -np.log(2) / np.log(1 + b)
            if not (2 <= hl <= 40) or h <= 0:
                continue
            out.append((pval, i, j, h, a, spread.std(), hl))
        out.sort()
        return out[: self.n_pairs]

    def weights(self, p):
        lp = np.log(p)
        w = pd.DataFrame(0.0, index=p.index, columns=p.columns)
        n = len(p)
        start = self.formation
        t0 = start
        while t0 < n - 1:
            form = lp.iloc[t0 - self.formation:t0].dropna(axis=1)
            sel = self._select(form) if form.shape[1] > 3 else []
            t1 = min(n, t0 + self.trade_window)
            if sel:
                cols = list(form.columns)
                budget = self.gross / len(sel)
                for pval, i, j, h, a, sd, hl in sel:
                    ci, cj = cols[i], cols[j]
                    z = (lp[ci].iloc[t0 - 1:t1] - h * lp[cj].iloc[t0 - 1:t1] - a) / sd
                    state, ws = 0, []
                    for zz in z.values:
                        if state == 0:
                            state = -1 if zz > self.entry_z else (1 if zz < -self.entry_z else 0)
                        elif abs(zz) > self.stop_z or (state == 1 and zz > -self.exit_z) or (state == -1 and zz < self.exit_z):
                            state = 0
                        ws.append(state)
                    s = pd.Series(ws, index=z.index).iloc[1:]       # state decided at close t
                    # long spread (state=+1): long ci, short h*cj
                    w.loc[s.index, ci] += s * budget / (1 + h)
                    w.loc[s.index, cj] -= s * budget * h / (1 + h)
            t0 = t1
        return w


class PCAStatArb(Strategy):
    """#5  Statistical arbitrage on factor residuals (Avellaneda & Lee 2010). Arbitrage Pricing
    Theory says returns = factor exposures + idiosyncratic noise. Strip the PCA factors out;
    the cumulative residual of each stock is mean-reverting (Ornstein-Uhlenbeck). Trade the
    s-score: buy cheap residuals, sell rich ones."""
    key = "pcastatarb"
    name = "PCA factor-residual stat-arb (APT model)"
    universe = "equities"
    family = "Stat arb"
    horizon = "days"
    window = 60
    n_factors = 5
    s_open = 1.25
    s_close_long = 0.50      # close long when s > -0.50
    s_close_short = 0.75     # close short when s < +0.75
    kappa_min = 252 / 30     # require mean-reversion faster than ~30 days
    gross = 2.0
    needs_history = 120
    PARAMS = ("window", "n_factors", "s_open", "gross")

    def weights(self, p):
        r = p.pct_change()
        n_assets = p.shape[1]
        T = len(p)
        state = np.zeros(n_assets)
        out = np.zeros((T, n_assets))
        W = self.window
        rv = r.values
        for t in range(W + 1, T):
            R = rv[t - W + 1:t + 1]                       # window x N, includes day t
            ok = ~np.isnan(R).any(axis=0)
            if ok.sum() < self.n_factors + 5:
                continue
            Rk = R[:, ok]
            mu, sd = Rk.mean(0), Rk.std(0)
            sd[sd == 0] = np.nan
            Z = (Rk - mu) / sd
            C = np.corrcoef(Z, rowvar=False)
            vals, vecs = np.linalg.eigh(C)
            top = vecs[:, -self.n_factors:]
            F = Z @ top                                    # factor returns (window x k)
            Fx = np.column_stack([F, np.ones(W)])
            beta, *_ = np.linalg.lstsq(Fx, Rk, rcond=None)
            resid = Rk - Fx @ beta
            X = resid.cumsum(axis=0)                       # auxiliary process
            x0, x1 = X[:-1], X[1:]
            xm0, xm1 = x0.mean(0), x1.mean(0)
            b = ((x0 - xm0) * (x1 - xm1)).sum(0) / ((x0 - xm0) ** 2).sum(0)
            a = xm1 - b * xm0
            zeta = x1 - (a + b * x0)
            with np.errstate(all="ignore"):
                kappa = -np.log(b) * 252
                m = a / (1 - b)
                sig_eq = np.sqrt(zeta.var(0) / (1 - b ** 2))
                s = (X[-1] - m) / sig_eq
            tradable = (b > 0) & (b < 1) & (kappa > self.kappa_min) & np.isfinite(s)
            idx = np.where(ok)[0]
            for k, j in enumerate(idx):
                if not tradable[k]:
                    if state[j] != 0:
                        state[j] = 0
                    continue
                if state[j] == 0:
                    if s[k] < -self.s_open:
                        state[j] = 1
                    elif s[k] > self.s_open:
                        state[j] = -1
                elif state[j] == 1 and s[k] > -self.s_close_long:
                    state[j] = 0
                elif state[j] == -1 and s[k] < self.s_close_short:
                    state[j] = 0
            out[t] = state
        st = pd.DataFrame(out, index=p.index, columns=p.columns)
        longs, shorts = (st > 0).astype(float), (st < 0).astype(float)
        nl, ns = longs.sum(axis=1).replace(0, np.nan), shorts.sum(axis=1).replace(0, np.nan)
        # equal dollars per name, each side capped so a thin book is not over-levered
        wl = longs.div(np.maximum(nl, 8), axis=0) * (self.gross / 2)
        ws = shorts.div(np.maximum(ns, 8), axis=0) * (self.gross / 2)
        return (wl - ws).fillna(0.0)
