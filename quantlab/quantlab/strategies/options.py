"""Options / volatility family: #12 short volatility (variance risk premium), #13 covered call (BXM).

Pricing model: Black-Scholes with the VIX index as the implied vol for every strike and tenor
(flat smile, no skew, r constant, no dividends). That is a deliberate simplification: real
OTM puts carry skew premium and real fills have wide spreads. Treat results as an
illustration of the payoff profile, not a tradable P&L estimate.
"""
import math

import numpy as np
import pandas as pd
from scipy.stats import norm

from .base import Strategy


def bs_price(kind, S, K, T, sigma, r=0.0):
    T = max(T, 1e-8)
    sigma = max(sigma, 1e-4)
    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    if kind == "call":
        return S * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2)
    return K * math.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)


def _simulate(prices, spy, vix, cycle, legs, stock_qty, slip, r):
    """Roll a package of options every `cycle` bars. Capital is 1.0 at the start of each cycle;
    quantities are per unit of capital, expressed as multiples of (1/S0).
    legs: list of (kind, strike_multiple_of_S0, qty) with qty<0 meaning short."""
    S, V = prices[spy].values, prices[vix].values / 100.0
    n = len(S)
    rets = np.zeros(n)
    t = 0
    while t + 1 < n:
        if np.isnan(S[t]) or np.isnan(V[t]):
            t += 1
            continue
        expiry = t + cycle
        end = min(expiry, n - 1)
        S0 = S[t]
        strikes = [k * S0 for _, k, _ in legs]
        prem0 = [bs_price(kind, S0, K, cycle / 252, V[t], r) for (kind, _, _), K in zip(legs, strikes)]
        equity = 1.0
        prev_val = sum(q * pr for (_, _, q), pr in zip(legs, prem0)) / S0
        entry_cost = slip * sum(abs(q) * pr for (_, _, q), pr in zip(legs, prem0)) / S0
        prev_stock = S0
        rets_cycle = []
        for d in range(t + 1, end + 1):
            T_rem = (expiry - d) / 252
            vals = [bs_price(kind, S[d], K, T_rem, V[d] if not np.isnan(V[d]) else V[t], r)
                    for (kind, _, _), K in zip(legs, strikes)]
            val = sum(q * v for (_, _, q), v in zip(legs, vals)) / S0
            pnl = stock_qty * (S[d] - prev_stock) / S0 + (val - prev_val)
            if d == t + 1:
                pnl -= entry_cost
            rets_cycle.append(pnl / equity)
            equity += pnl
            prev_val, prev_stock = val, S[d]
        rets[t + 1:end + 1] = rets_cycle
        t = end
    return pd.Series(rets, index=prices.index)


class ShortVolStraddle(Strategy):
    """#12  Variance risk premium / short volatility. Implied volatility (what options charge)
    tends to exceed realised volatility (what markets deliver), so systematically selling
    options earns a premium - at the cost of rare, violent losses (Feb 2018 'Volmageddon',
    Mar 2020). Sells a 1-month at-the-money SPY straddle each cycle, sized by `notional`."""
    key = "shortvol"
    name = "Short volatility (monthly ATM straddle)"
    universe = "spy_vix"
    family = "Volatility"
    horizon = "months"
    notional = 0.5        # option notional as a multiple of capital
    cycle = 21
    slippage = 0.02       # 2% of premium per trade (half-spread + fees)
    r = 0.02
    needs_history = 60
    is_stream = True
    PARAMS = ("notional", "cycle", "slippage", "r")

    def weights(self, prices):
        raise NotImplementedError

    def returns(self, prices):
        n = self.notional
        return _simulate(prices, "SPY", "^VIX", self.cycle,
                         legs=[("call", 1.0, -n), ("put", 1.0, -n)], stock_qty=0.0, slip=self.slippage, r=self.r)


class CoveredCall(Strategy):
    """#13  Covered call / buy-write (CBOE BXM index, 1986-): hold the index, sell a 1-month
    at-the-money call. Trades upside for premium income; same volatility-premium harvest as
    #12 but with the stock as collateral. Set put_write=True for the CBOE PUT index variant."""
    key = "coveredcall"
    name = "Covered call / buy-write (BXM)"
    universe = "spy_vix"
    family = "Volatility"
    horizon = "months"
    cycle = 21
    slippage = 0.02
    strike_pct = 1.0
    put_write = False
    r = 0.02
    needs_history = 60
    is_stream = True
    PARAMS = ("cycle", "slippage", "strike_pct", "put_write", "r")

    def weights(self, prices):
        raise NotImplementedError

    def returns(self, prices):
        if self.put_write:
            return _simulate(prices, "SPY", "^VIX", self.cycle, legs=[("put", self.strike_pct, -1.0)],
                             stock_qty=0.0, slip=self.slippage, r=self.r)
        return _simulate(prices, "SPY", "^VIX", self.cycle, legs=[("call", self.strike_pct, -1.0)],
                         stock_qty=1.0, slip=self.slippage, r=self.r)
