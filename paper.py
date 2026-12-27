"""Paper-trading sandbox.

A persistent simulated brokerage account (JSON file) that follows one strategy:
  * `create`  - open an account with starting cash
  * `run`     - pull the latest bars, mark the book to market, rebalance to the strategy's
                target weights at the latest close (with slippage + fees), log every fill
  * `replay`  - fast-forward: start N trading days ago and walk forward bar by bar through
                real history using exactly the same code path as `run`, so you can watch the
                strategy "trade" immediately instead of waiting for new days to arrive.

Fills are at the close (slippage applied), matching the backtest convention (signal at close t,
trade at close t). Shorts are allowed; margin and borrow availability are not modelled.
Option strategies (shortvol, coveredcall) are tracked as model return streams.
"""
from __future__ import annotations

import json
import os
from datetime import datetime

import numpy as np
import pandas as pd

from . import data as D
from . import strategies as S

ACCOUNT_DIR = os.environ.get("QUANTLAB_ACCOUNTS", "paper_accounts")
MIN_TRADE_FRAC = 0.002           # ignore rebalance trades smaller than 0.2% of equity


def _path(name):
    return os.path.join(ACCOUNT_DIR, f"{name}.json")


def exists(name):
    return os.path.exists(_path(name))


def list_accounts():
    if not os.path.isdir(ACCOUNT_DIR):
        return []
    return sorted(f[:-5] for f in os.listdir(ACCOUNT_DIR) if f.endswith(".json"))


def create(name, strategy_key, capital=100_000.0, cost_bps=5.0, slippage_bps=2.0, params=None, overwrite=False):
    if exists(name) and not overwrite:
        raise FileExistsError(f"account '{name}' already exists (use overwrite)")
    strat = S.get(strategy_key, **(params or {}))
    acct = {
        "name": name, "strategy": strategy_key, "params": params or {},
        "mode": "stream" if strat.is_stream else "book",
        "capital0": capital, "cash": capital, "positions": {}, "equity_stream": capital,
        "cost_bps": cost_bps, "slippage_bps": slippage_bps,
        "last_date": None, "created": datetime.utcnow().isoformat(timespec="seconds"),
        "history": [], "trades": [],
    }
    save(acct)
    return acct


def save(acct):
    os.makedirs(ACCOUNT_DIR, exist_ok=True)
    with open(_path(acct["name"]), "w") as f:
        json.dump(acct, f, indent=1, default=str)


def load(name):
    with open(_path(name)) as f:
        return json.load(f)


def _equity(acct, px_row):
    return acct["cash"] + sum(sh * px_row[t] for t, sh in acct["positions"].items() if t in px_row.index and pd.notna(px_row[t]))


def _mark(acct, d, px_row):
    eq = _equity(acct, px_row)
    acct["history"].append({"date": str(d.date()), "equity": float(eq), "cash": float(acct["cash"])})


def _rebalance(acct, d, px_row, target_w):
    eq = _equity(acct, px_row)
    slip, fee = acct["slippage_bps"] / 1e4, acct["cost_bps"] / 1e4
    tickers = set(target_w.index) | set(acct["positions"])
    orders = []
    for t in tickers:
        px = px_row.get(t, np.nan)
        if pd.isna(px):
            continue
        tgt_sh = float(target_w.get(t, 0.0)) * eq / px
        cur = acct["positions"].get(t, 0.0)
        delta = tgt_sh - cur
        if abs(delta * px) < MIN_TRADE_FRAC * eq and not (abs(tgt_sh) < 1e-12 and abs(cur) > 0):
            continue
        orders.append((t, delta, px))
    # sells first so cash is realistic, then buys
    for t, delta, px in sorted(orders, key=lambda o: o[1]):
        fill = px * (1 + slip) if delta > 0 else px * (1 - slip)
        cost = abs(delta) * fill * fee
        acct["cash"] -= delta * fill + cost
        new = acct["positions"].get(t, 0.0) + delta
        if abs(new) < 1e-9:
            acct["positions"].pop(t, None)
        else:
            acct["positions"][t] = new
        acct["trades"].append({"date": str(d.date()), "ticker": t, "side": "BUY" if delta > 0 else "SELL",
                               "shares": round(abs(delta), 4), "price": round(fill, 4), "fee": round(cost, 2)})


def advance(acct, prices, weights=None, stream=None, rebalance_dates="last"):
    """Process every bar after acct['last_date'].
    rebalance_dates: 'last' (live: only rebalance at the newest bar) or 'all' (replay)."""
    idx = prices.index
    start = pd.Timestamp(acct["last_date"]) if acct["last_date"] else None
    new = idx[idx > start] if start is not None else idx[-1:]
    if len(new) == 0:
        return 0
    if acct["mode"] == "stream":
        for d in new:
            r = float(stream.get(d, 0.0)) if acct["last_date"] else 0.0
            acct["equity_stream"] *= (1 + r)
            acct["history"].append({"date": str(d.date()), "equity": float(acct["equity_stream"]), "cash": 0.0})
            acct["last_date"] = str(d.date())
        return len(new)
    for d in new:
        px_row = prices.loc[d]
        if acct["last_date"] is not None:
            _mark(acct, d, px_row)                       # mark existing positions to this close
        do_reb = (rebalance_dates == "all") or (d == new[-1])
        if do_reb:
            w = weights.loc[d].fillna(0.0)
            _rebalance(acct, d, px_row, w)
            if acct["last_date"] is None or acct["history"][-1]["date"] != str(d.date()):
                _mark(acct, d, px_row)
            else:                                       # re-mark after trading costs
                acct["history"][-1]["equity"] = float(_equity(acct, px_row))
                acct["history"][-1]["cash"] = float(acct["cash"])
        acct["last_date"] = str(d.date())
    return len(new)


def _prep(acct, source, start=None, extra_days=0):
    strat = S.get(acct["strategy"], **acct["params"])
    tick = D.UNIVERSES[strat.universe]
    start = start or (pd.Timestamp.today() - pd.Timedelta(days=int(365 * 7))).strftime("%Y-%m-%d")
    prices = D.load_prices(tick, start=start, source=source)
    if acct["mode"] == "stream":
        return strat, prices, None, strat.returns(prices)
    return strat, prices, strat.weights(prices).reindex(prices.index).reindex(columns=prices.columns).fillna(0.0), None


def run(name, source="auto"):
    """Live step: fetch the latest data, mark to market, rebalance at the newest close."""
    acct = load(name)
    strat, prices, weights, stream = _prep(acct, source)
    n = advance(acct, prices, weights, stream, "last")
    save(acct)
    return acct, n


def replay(name, days=60, source="auto"):
    """Replay the last `days` trading bars through the account (resets it first). Uses the same
    advance() code path as live runs, rebalancing at every bar."""
    acct = load(name)
    acct.update(cash=acct["capital0"], positions={}, equity_stream=acct["capital0"], history=[], trades=[], last_date=None)
    strat, prices, weights, stream = _prep(acct, source)
    first = prices.index[-days - 1]
    advance(acct, prices.loc[:first], weights, stream, "last")      # open the account on the start bar
    advance(acct, prices, weights, stream, "all")                   # walk forward bar by bar
    save(acct)
    return acct


def summary(acct, source_prices=None):
    hist = pd.DataFrame(acct["history"])
    out = {"name": acct["name"], "strategy": acct["strategy"], "mode": acct["mode"], "last_date": acct["last_date"],
           "capital0": acct["capital0"]}
    if hist.empty:
        out["equity"] = acct["capital0"]
        return out, hist
    out["equity"] = hist.equity.iloc[-1]
    out["pnl"] = out["equity"] - acct["capital0"]
    out["return"] = out["equity"] / acct["capital0"] - 1
    out["bars"] = len(hist)
    out["trades"] = len(acct["trades"])
    out["fees_paid"] = sum(t["fee"] for t in acct["trades"])
    return out, hist
