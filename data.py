"""Market data layer.

Sources (tried in order when source="auto"):
  1. yfinance            (pip install yfinance)
  2. Yahoo chart API     (plain HTTPS, no extra dependency)
  3. Stooq CSV           (plain HTTPS, split-adjusted only)
  4. synthetic           (offline smoke-test market, NOT real data)

Everything returns a DataFrame of adjusted closes: index = business days, columns = tickers.
Downloads are cached in ./.quantlab_cache so repeated runs are fast and paper trading
only re-downloads once a day.
"""
from __future__ import annotations

import functools
import hashlib
import io
import json
import os
import time
import urllib.request
import warnings
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd

CACHE_DIR = os.environ.get("QUANTLAB_CACHE", ".quantlab_cache")

# --------------------------------------------------------------------------------------
# Default universes. Static lists => survivorship bias (they contain today's winners).
# Swap in point-in-time constituents if you need unbiased equity backtests.
# --------------------------------------------------------------------------------------
EQUITIES_40 = [
    # tech / comm
    "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "AVGO", "ORCL", "CSCO", "INTC",
    # financials
    "JPM", "BAC", "WFC", "GS", "MS", "V", "MA",
    # health
    "JNJ", "PFE", "MRK", "UNH", "ABT",
    # staples / discretionary
    "KO", "PEP", "PG", "WMT", "COST", "MCD", "HD", "NKE",
    # energy / industrials / materials
    "XOM", "CVX", "COP", "CAT", "BA", "GE", "HON", "LIN",
    # telecom / utilities
    "VZ", "T",
]
ASSET_ETFS = [
    "SPY", "QQQ", "IWM", "EFA", "EEM",          # equities
    "TLT", "IEF", "SHY", "AGG", "LQD", "HYG",   # rates / credit
    "GLD", "DBC", "VNQ",                        # gold / commodities / real estate
]

UNIVERSES = {
    "equities": EQUITIES_40,
    "assets": ASSET_ETFS,
    "spy": ["SPY"],
    "spy_vix": ["SPY", "^VIX"],
    "curve": ["SHY", "IEF", "TLT"],
    "gem": ["SPY", "EFA", "SHY", "AGG"],
}


# --------------------------------------------------------------------------------------
# Public API
# --------------------------------------------------------------------------------------
def load_prices(tickers, start="2010-01-01", end=None, source="auto", use_cache=True, verbose=True):
    """Return adjusted-close DataFrame for `tickers`.

    source: auto | yfinance | yahoo | stooq | synthetic | csv:<path>
    """
    tickers = list(dict.fromkeys(tickers))
    end = end or date.today().isoformat()
    if source.startswith("csv:"):
        df = pd.read_csv(source[4:], index_col=0, parse_dates=True)
        return df[[t for t in tickers if t in df.columns]].loc[start:end]
    if source == "synthetic":
        return synthetic_prices(tickers, start, end)

    order = {"auto": ["yfinance", "yahoo", "stooq"], "yfinance": ["yfinance"],
             "yahoo": ["yahoo"], "stooq": ["stooq"]}[source]
    errors = []
    for src in order:
        try:
            df = _cached(src, tickers, start, end, use_cache)
            if df is not None and df.shape[1] > 0 and len(df) > 50:
                if verbose:
                    print(f"[data] {src}: {df.shape[1]} tickers, {len(df)} rows, last bar {df.index[-1].date()}")
                return df
            errors.append(f"{src}: empty result")
        except Exception as exc:  # noqa: BLE001 - we want to fall through to the next source
            errors.append(f"{src}: {type(exc).__name__}: {exc}"[:200])
    if source == "auto":
        warnings.warn(
            "No live data source worked -> using SYNTHETIC data. Results are NOT real market results.\n  "
            + "\n  ".join(errors), stacklevel=2)
        return synthetic_prices(tickers, start, end)
    raise RuntimeError("Data download failed: " + "; ".join(errors))


def latest_bar_date(prices: pd.DataFrame):
    return prices.index[-1].date()


# --------------------------------------------------------------------------------------
# Live sources
# --------------------------------------------------------------------------------------
def _cache_path(src, tickers, start, end):
    key = hashlib.md5(json.dumps([src, sorted(tickers), start]).encode()).hexdigest()[:12]
    return os.path.join(CACHE_DIR, f"{src}_{key}.csv")


def _cached(src, tickers, start, end, use_cache):
    path = _cache_path(src, tickers, start, end)
    if use_cache and os.path.exists(path):
        age_h = (time.time() - os.path.getmtime(path)) / 3600
        if age_h < 12:
            return pd.read_csv(path, index_col=0, parse_dates=True)
    fn = {"yfinance": _fetch_yfinance, "yahoo": _fetch_yahoo, "stooq": _fetch_stooq}[src]
    df = fn(tickers, start, end)
    if df is not None and len(df):
        os.makedirs(CACHE_DIR, exist_ok=True)
        df.to_csv(path)
    return df


def _fetch_yfinance(tickers, start, end):
    import yfinance as yf  # optional dependency

    raw = yf.download(tickers, start=start, end=end, auto_adjust=True, progress=False, threads=True)
    close = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]].rename(columns={"Close": tickers[0]})
    return _clean(close)


def _http_get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 quantlab"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _fetch_yahoo(tickers, start, end):
    p1 = int(pd.Timestamp(start).timestamp())
    p2 = int((pd.Timestamp(end) + pd.Timedelta(days=1)).timestamp())
    out = {}
    for t in tickers:
        url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{t}"
               f"?period1={p1}&period2={p2}&interval=1d&events=history&includeAdjustedClose=true")
        js = json.loads(_http_get(url))
        res = js["chart"]["result"][0]
        idx = pd.to_datetime(res["timestamp"], unit="s").normalize()
        adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose") or res["indicators"]["quote"][0]["close"]
        out[t] = pd.Series(adj, index=idx)
    return _clean(pd.DataFrame(out))


def _fetch_stooq(tickers, start, end):
    out = {}
    d1, d2 = pd.Timestamp(start).strftime("%Y%m%d"), pd.Timestamp(end).strftime("%Y%m%d")
    for t in tickers:
        sym = t.lower().replace("^", "^")
        sym = sym if sym.startswith("^") else sym + ".us"
        raw = _http_get(f"https://stooq.com/q/d/l/?s={sym}&d1={d1}&d2={d2}&i=d").decode()
        s = pd.read_csv(io.StringIO(raw), index_col="Date", parse_dates=True)["Close"]
        out[t] = s
    return _clean(pd.DataFrame(out))


def _clean(df):
    df = df.copy()
    df.index = pd.to_datetime(df.index).tz_localize(None) if getattr(df.index, "tz", None) else pd.to_datetime(df.index)
    df = df.sort_index()
    df = df[~df.index.duplicated(keep="last")]
    df = df.dropna(how="all").ffill(limit=5)
    return df.dropna(axis=1, how="all")


# --------------------------------------------------------------------------------------
# Synthetic market (offline testing only!)
# --------------------------------------------------------------------------------------
_BONDS = {"TLT": 17.5, "IEF": 7.5, "SHY": 1.9, "AGG": 6.0, "LQD": 8.5, "HYG": 3.5}
_SECTORS = 8


def _rng(*parts):
    h = hashlib.md5("|".join(map(str, parts)).encode()).hexdigest()
    return np.random.default_rng(int(h[:12], 16))


def synthetic_prices(tickers, start="2010-01-01", end=None, seed=7):
    """Slice of one fixed synthetic history (2000-2035), so any start/end window sees identical prices."""
    end = end or date.today().isoformat()
    full = _synthetic_full(tuple(tickers), seed)
    return full.loc[start:end]


@functools.lru_cache(maxsize=16)
def _synthetic_full(tickers, seed=7, start="2000-01-03", end="2035-12-31"):
    """Factor-model market: stochastic-vol market factor, sector factors, rate factor,
    idiosyncratic noise, plus *planted* mean-reverting pairs (so pairs-trading code has
    something to find). Deterministic per ticker. Useful ONLY for checking the code runs."""
    idx = pd.bdate_range(start, end)
    n = len(idx)
    g = _rng("global", seed)
    # market factor with persistent stochastic vol (regimes)
    logv = np.zeros(n)
    for i in range(1, n):
        logv[i] = 0.985 * logv[i - 1] + 0.12 * g.standard_normal()
    mkt_vol = 0.15 * np.exp(logv - logv.var() / 2)           # annualised
    mkt = 0.07 / 252 + mkt_vol / np.sqrt(252) * g.standard_normal(n)
    sector = 0.06 / np.sqrt(252) * g.standard_normal((n, _SECTORS))
    rate = 0.004 * g.standard_normal(n)                        # daily yield-change proxy (in % pts)
    rate = pd.Series(rate).rolling(3, min_periods=1).mean().values
    gold = 0.008 * g.standard_normal(n)
    out = {}
    all_stocks = [t for t in tickers if t not in _BONDS and t not in ("^VIX",)]
    for t in tickers:
        r = _rng("tkr", t, seed)
        if t == "^VIX":
            out[t] = np.clip(100 * mkt_vol * 1.1, 9, 85)
            continue
        if t in _BONDS:
            dur = _BONDS[t]
            ret = 0.03 / 252 - dur * rate / 100 + 0.002 * (dur / 10) * r.standard_normal(n) - 0.05 * mkt * (t in ("TLT", "IEF"))
            if t == "HYG":
                ret = ret + 0.35 * mkt
        elif t in ("GLD", "DBC"):
            ret = 0.02 / 252 + (1.0 if t == "GLD" else 1.3) * gold + 0.006 * r.standard_normal(n) + 0.1 * mkt
        elif t in ("SPY", "QQQ", "IWM", "EFA", "EEM", "VNQ"):
            beta = {"SPY": 1.0, "QQQ": 1.2, "IWM": 1.15, "EFA": 0.9, "EEM": 0.95, "VNQ": 0.9}[t]
            ret = beta * mkt + 0.003 * r.standard_normal(n)
        else:
            beta = r.uniform(0.6, 1.5)
            sec = int(hashlib.md5(t.encode()).hexdigest(), 16) % _SECTORS
            idio_vol = r.uniform(0.18, 0.32) / np.sqrt(252)
            order = sorted(EQUITIES_40)
            k = order.index(t) if t in order else -1
            mate = order[k + 1] if (k >= 0 and k % 2 == 0 and k + 1 < len(order)) else (order[k - 1] if k % 2 == 1 else None)
            if mate is not None and k < 24:
                # planted cointegrated pair: shared idiosyncratic shocks + a mean-reverting spread
                pr = _rng("pair", *sorted([t, mate]), seed)
                common = pr.standard_normal(n)
                shocks = pr.standard_normal(n)
                ou = np.zeros(n)
                for i in range(1, n):
                    ou[i] = 0.95 * ou[i - 1] + 0.018 * shocks[i]
                sgn = 1 if k % 2 == 0 else -1
                idio = idio_vol * (0.98 * common + 0.2 * r.standard_normal(n)) + sgn * 0.5 * np.diff(ou, prepend=0.0)
            else:
                idio = idio_vol * r.standard_normal(n)
            ret = beta * mkt + sector[:, sec] * r.uniform(0.7, 1.3) + idio
        out[t] = 100 * np.exp(np.cumsum(ret - 0.0))
    df = pd.DataFrame(out, index=idx)
    return df[list(tickers)]
