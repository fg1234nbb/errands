"""Shared engine for delta-hedged 'cheap/rich option-like instrument vs stock' books
(used by warrant hedging and convertible arbitrage)."""
import numpy as np
import pandas as pd

from ..common import weights_backtest


def hedged_book(S, inst, fair, dsh, carry, ticker_of, valid, p):
    """S: date x ticker; inst/fair/dsh/carry/valid: date x id.
    dsh = shares of underlying per unit of instrument (hedge delta, >0).
    Long instrument when market < fair*(1-entry); short when > fair*(1+entry) if allow_short."""
    ids = list(inst.columns)
    mis = inst / fair - 1.0
    st = pd.DataFrame(0, index=inst.index, columns=ids)
    mv, vv = mis.values, valid.values
    for j, i in enumerate(ids):
        state = 0
        col = np.zeros(len(inst), dtype=int)
        for t in range(len(inst)):
            m, ok = mv[t, j], vv[t, j] and np.isfinite(mv[t, j])
            if state == 0:
                if ok and m < -p["entry"]:
                    state = 1
                elif ok and m > p["entry"] and p["allow_short"]:
                    state = -1
            elif not ok:
                state = 0
            elif state == 1 and (m > -p["exit"] or m < -p["stop"]):
                state = 0
            elif state == -1 and (m < p["exit"] or m > p["stop"]):
                state = 0
            col[t] = state
        st[i] = col
    n_active = (st != 0).sum(axis=1)
    alloc = 1.0 / np.maximum(p["max_positions"], n_active)
    und = pd.DataFrame({i: S[ticker_of[i]].reindex(inst.index) for i in ids})
    hr = (dsh * und / inst).replace([np.inf, -np.inf], np.nan)             # $ stock hedge per $ instrument
    k = np.minimum(1.0, p["max_gross_per_position"] / (1.0 + hr.abs()))
    w_inst = st.mul(alloc, axis=0) * k
    w_stk_each = -(st.mul(alloc, axis=0) * k * hr)
    tick = pd.DataFrame(0.0, index=inst.index, columns=sorted(set(ticker_of[i] for i in ids)))
    for i in ids:
        tick[ticker_of[i]] = tick[ticker_of[i]] + w_stk_each[i].fillna(0.0)
    prices = pd.concat([inst.add_prefix("I:"), S[tick.columns].reindex(inst.index).add_prefix("S:")], axis=1)
    weights = pd.concat([w_inst.fillna(0.0).add_prefix("I:"), tick.add_prefix("S:")], axis=1)
    extra = pd.concat([carry.reindex(inst.index).add_prefix("I:"),
                       pd.DataFrame(0.0, index=inst.index, columns=["S:" + c for c in tick.columns])], axis=1)
    net, w, turn = weights_backtest(prices, weights, p["cost_bps"], p["borrow_bps"], extra_return=extra)
    trades = []
    for i in ids:
        s = st[i]
        chg = s.diff().fillna(s.iloc[0])
        for d in s.index[chg != 0]:
            trades.append({"date": d, "id": i, "state": int(s.loc[d]), "mispricing": float(mis.loc[d, i])})
    return net, st, mis, w, pd.DataFrame(trades)
