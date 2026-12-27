"""Synthetic demo datasets that follow each model's data contract exactly.
FOR CODE TESTING ONLY - they contain planted effects so the models have something to find; results say nothing about real markets."""
import os

import numpy as np
import pandas as pd

from .models.converts import convert_fair_value
from .common import bs_call


def _bd(start, end):
    return pd.bdate_range(start, end)


def _gbm(rng, n, mu=0.08, vol=0.3, s0=50.0):
    r = (mu - 0.5 * vol ** 2) / 252 + vol / np.sqrt(252) * rng.standard_normal(n)
    return s0 * np.exp(np.cumsum(r))


def _ou(rng, n, phi, sd):
    x = np.zeros(n)
    sig = sd * np.sqrt(1 - phi ** 2)
    for i in range(1, n):
        x[i] = phi * x[i - 1] + sig * rng.standard_normal()
    return x


def _stock_long(idx, px):
    return pd.DataFrame([(d, t, v) for t, s in px.items() for d, v in zip(idx, s)], columns=["date", "ticker", "close"])


def warrant_hedge(seed=1):
    rng = np.random.default_rng(seed)
    idx = _bd("2021-01-04", "2023-12-29")
    px = {f"W{k}": _gbm(rng, len(idx), vol=0.45, s0=10 + 3 * k) for k in range(6)}
    stock = _stock_long(idx, {k: pd.Series(v) for k, v in px.items()})
    terms, wrows = [], []
    for k, (t, s) in enumerate(px.items()):
        K, exp = round(s[0] * 1.1, 2), pd.Timestamp("2026-12-31")
        ratio = 1.0 if k % 3 else 0.5
        wid = f"{t}.WS"
        terms.append((wid, t, K, exp.date(), ratio, 0.0))
        T = (exp - idx).days.values / 365.25
        fair = ratio * bs_call(s, K, T, 0.45, 0.02, 0)[0]
        mis = _ou(rng, len(idx), 0.93, 0.10)                       # planted mean-reverting mispricing
        px_w = np.maximum(fair * (1 + mis), 0.02)
        wrows += [(d, wid, round(v, 4)) for d, v in zip(idx, px_w)]
    return {"stock_prices.csv": stock.round({"close": 4}),
            "warrant_prices.csv": pd.DataFrame(wrows, columns=["date", "warrant_id", "price"]),
            "warrant_terms.csv": pd.DataFrame(terms, columns=["warrant_id", "underlying", "strike", "expiry", "ratio", "dividend_yield"])}


def convert_arb(seed=2):
    rng = np.random.default_rng(seed)
    idx = _bd("2020-01-02", "2023-12-29")
    px = {f"C{k}": _gbm(rng, len(idx), vol=0.35, s0=40 + 5 * k) for k in range(5)}
    stock = _stock_long(idx, {k: pd.Series(v) for k, v in px.items()})
    terms, brows = [], []
    for k, (t, s) in enumerate(px.items()):
        bid = f"{t} 2.5 2027"
        cr = 1000.0 / (s[0] * 1.3)
        mat = pd.Timestamp("2027-06-15")
        terms.append((bid, t, 1000.0, 2.5, 2, mat.date(), round(cr, 4), 0.04, 0.0))
        T = (mat - idx).days.values / 365.25
        fair, _, _ = convert_fair_value(s, T, np.full(len(idx), 0.35), np.full(len(idx), 0.02), 0.04, 0.0, cr * 100 / 1000, 2.5, 2)
        mis = _ou(rng, len(idx), 0.95, 0.025)
        brows += [(d, bid, round(v, 3)) for d, v in zip(idx, fair * (1 + mis))]
    return {"stock_prices.csv": stock.round({"close": 4}),
            "convertible_prices.csv": pd.DataFrame(brows, columns=["date", "bond_id", "clean_price"]),
            "convertible_terms.csv": pd.DataFrame(terms, columns=["bond_id", "underlying", "par", "coupon_pct", "coupon_freq", "maturity", "conversion_ratio", "credit_spread", "dividend_yield"])}


def merger_arb(seed=3, n_deals=60):
    rng = np.random.default_rng(seed)
    idx = _bd("2018-01-02", "2024-12-31")
    n = len(idx)
    acq_names = [f"AQ{k}" for k in range(8)]
    series = {a: pd.Series(_gbm(rng, n, vol=0.25, s0=60), index=idx) for a in acq_names}
    deals, tgt_series = [], {}
    for k in range(n_deals):
        t = f"TG{k:03d}"
        start = int(rng.integers(60, n - 400))
        dur = int(rng.integers(80, 220))
        end = min(n - 2, start + dur)
        base = pd.Series(_gbm(rng, n, vol=0.30, s0=rng.uniform(15, 60)), index=idx)
        stock_deal = rng.random() < 0.4
        acq = acq_names[int(rng.integers(0, 8))] if stock_deal else ""
        P0 = base.iloc[start - 1]
        offer = P0 * 1.30
        ratio = round(offer / series[acq].iloc[start], 4) if stock_deal else 0.0
        completes = rng.random() < 0.88
        s0 = rng.uniform(0.03, 0.08) if completes else rng.uniform(0.05, 0.12)
        path = base.copy()
        for i in range(start, end + 1):
            frac = (i - start) / max(1, end - start)
            v = ratio * series[acq].iloc[i] if stock_deal else offer
            sp = s0 * (1 - frac) if completes else s0 * (1 + 0.5 * frac)
            path.iloc[i] = v * (1 - sp) * (1 + 0.003 * rng.standard_normal())
        if completes:
            path.iloc[end] = (ratio * series[acq].iloc[end] if stock_deal else offer) * 0.998
            path.iloc[end + 1:] = np.nan
        else:
            drop = P0 * 0.92
            path.iloc[end:] = drop * np.exp(np.cumsum(np.r_[0, 0.02 * rng.standard_normal(n - end - 1)]))
        tgt_series[t] = path
        deals.append((f"D{k:03d}", t, acq, idx[start - 1].date(), idx[min(n - 1, start + dur + 10)].date(), 0.0 if stock_deal else round(offer, 2),
                      ratio, "completed" if completes else "terminated", idx[end].date()))
    allp = {**series, **tgt_series}
    stock = pd.DataFrame([(d, t, round(v, 4)) for t, s in allp.items() for d, v in s.dropna().items()], columns=["date", "ticker", "close"])
    return {"stock_prices.csv": stock,
            "deals.csv": pd.DataFrame(deals, columns=["deal_id", "target", "acquirer", "announce_date", "expected_close", "cash_per_share", "exchange_ratio", "outcome", "resolution_date"])}


def etf_arb(seed=4):
    rng = np.random.default_rng(seed)
    idx = _bd("2019-01-02", "2023-12-29")
    rows = []
    for k, t in enumerate(["ETFA", "ETFB", "ETFC", "ETFD", "ETFE"]):
        nav = _gbm(rng, len(idx), vol=0.2, s0=100 + 20 * k)
        prem = _ou(rng, len(idx), 0.5, 0.0012) + (rng.random(len(idx)) < 0.01) * rng.choice([-1, 1], len(idx)) * 0.006
        close = nav * (1 + prem)
        rows += [(d, t, round(c, 4), round(v, 4)) for d, c, v in zip(idx, close, nav)]
    return {"etf_nav.csv": pd.DataFrame(rows, columns=["date", "ticker", "close", "nav"])}


def futures_basis(seed=5):
    rng = np.random.default_rng(seed)
    idx = _bd("2018-01-02", "2023-12-29")
    spot = pd.Series(_gbm(rng, len(idx), vol=0.16, s0=2700), index=idx)
    rows = []
    r, q = 0.03, 0.015
    expiries = [pd.Timestamp(y, m, 1) + pd.offsets.WeekOfMonth(week=2, weekday=4) for y in range(2018, 2025) for m in (3, 6, 9, 12)]
    for e in expiries:
        win = idx[(idx > e - pd.Timedelta(days=95)) & (idx <= e)]
        if len(win) < 10:
            continue
        noise = _ou(rng, len(win), 0.7, 0.0015)
        for j, d in enumerate(win):
            tau = max((e - d).days, 0) / 365.0
            m = noise[j] * min(1.0, tau / 0.15)
            F = spot[d] * np.exp((r - q) * tau) * (1 + m)
            rows.append((d, f"ES{e.strftime('%y%m')}", e.date(), round(F, 2), round(spot[d], 2), r, q))
    return {"futures_basis.csv": pd.DataFrame(rows, columns=["date", "contract", "expiry", "futures_price", "spot", "rate", "div_yield"])}


def swap_spread(seed=6):
    rng = np.random.default_rng(seed)
    idx = _bd("2010-01-04", "2023-12-29")
    n = len(idx)
    ust10 = 3.0 + np.cumsum(0.03 * rng.standard_normal(n)) * 0.4
    ust5 = ust10 - 0.4 + 0.05 * rng.standard_normal(n).cumsum() * 0.1
    sp10 = 20 + _ou(rng, n, 0.985, 10)
    sp5 = 15 + _ou(rng, n, 0.985, 8)
    return {"rates.csv": pd.DataFrame({"date": idx, "swap_10y": (ust10 + sp10 / 100).round(4), "ust_10y": ust10.round(4),
                                       "swap_5y": (ust5 + sp5 / 100).round(4), "ust_5y": ust5.round(4)})}


def market_making(seed=7, days=8, events_per_day=40000):
    rng = np.random.default_rng(seed)
    rows = []
    for dnum in range(days):
        day = pd.Timestamp("2024-03-04") + pd.offsets.BDay(dnum)
        n = events_per_day
        t = np.cumsum(rng.exponential(23400 / n, n))
        t = t[t < 23400]
        n = len(t)
        b = np.zeros(n, dtype=int)
        b0 = 10000
        spread = np.where(rng.random(n) < 0.7, 1, 2)
        is_trade = rng.random(n) < 0.25
        side = rng.choice(["B", "S"], n)
        move = (rng.random(n) < 0.12) * rng.choice([-1, 1], n)
        cur = b0 + 0
        bid = np.zeros(n); ask = np.zeros(n)
        tp = np.full(n, np.nan); tsz = np.full(n, np.nan); ts_side = np.full(n, "", dtype=object)
        for i in range(n):
            cur += move[i]
            if is_trade[i]:
                tp[i] = (cur + (spread[i] if side[i] == "B" else 0)) * 0.01
                tsz[i] = max(100, round(float(rng.lognormal(5.5, 0.6)), -2))
                ts_side[i] = side[i]
                if rng.random() < 0.3:                                # adverse selection: price moves with the aggressor
                    cur += 1 if side[i] == "B" else -1
            bid[i] = cur * 0.01
            ask[i] = (cur + spread[i]) * 0.01
        stamp = day + pd.Timedelta(hours=9, minutes=30) + pd.to_timedelta(t, unit="s")
        rows.append(pd.DataFrame({"timestamp": stamp, "bid": bid.round(2), "ask": ask.round(2),
                                  "bid_size": rng.integers(1, 10, n) * 100, "ask_size": rng.integers(1, 10, n) * 100,
                                  "trade_price": np.round(tp, 2), "trade_size": tsz, "trade_side": ts_side}))
    return {"ticks.csv": pd.concat(rows, ignore_index=True)}


def fx_carry(seed=8):
    rng = np.random.default_rng(seed)
    idx = _bd("2010-01-04", "2023-12-29")
    n = len(idx)
    ccys = {"AUD": 0.045, "NZD": 0.05, "NOK": 0.03, "MXN": 0.07, "BRL": 0.10, "GBP": 0.02, "CAD": 0.02, "EUR": 0.005, "CHF": 0.0, "JPY": 0.0, "SEK": 0.01}
    usd_rate = 0.015 + _ou(rng, n, 0.999, 0.01)
    spot_rows, rate_rows = [], []
    risk_off = np.zeros(n)
    for c in rng.integers(300, n - 100, 4):                          # planted carry crashes
        risk_off[c:c + 25] = 1
    for k, (c, base) in enumerate(ccys.items()):
        rate = np.maximum(base + _ou(rng, n, 0.999, 0.008), -0.005)
        diff = rate - usd_rate
        drift = -0.6 * diff / 252                                         # high yielders depreciate, but by less than the carry
        crash = -risk_off * np.sign(diff) * 0.004                         # high yielders crash in risk-off, funders rally
        r = drift + crash + 0.007 * rng.standard_normal(n)
        s = 1.0 * np.exp(np.cumsum(r))
        spot_rows += [(d, c, round(v, 6)) for d, v in zip(idx, s)]
        rate_rows += [(d, c, round(v, 5)) for d, v in zip(idx, rate)]
    rate_rows += [(d, "USD", round(v, 5)) for d, v in zip(idx, usd_rate)]
    return {"fx_spot.csv": pd.DataFrame(spot_rows, columns=["date", "currency", "usd_per_unit"]),
            "short_rates.csv": pd.DataFrame(rate_rows, columns=["date", "currency", "rate"])}


def value_quality(seed=9, n_stocks=90):
    rng = np.random.default_rng(seed)
    idx = _bd("2012-01-02", "2023-12-29")
    n = len(idx)
    mkt = 0.0004 + 0.01 * rng.standard_normal(n)
    prow, frows = [], []
    quarters = pd.date_range("2011-12-31", "2023-09-30", freq="QE")
    secs = ["Tech", "Health", "Fin", "Energy", "Staples", "Indus"]
    for k in range(n_stocks):
        t = f"S{k:03d}"
        shares = rng.uniform(50, 500)
        bm0, gpa = np.exp(rng.normal(-0.6, 0.6)), rng.uniform(0.1, 0.5)
        assets = rng.uniform(2000, 20000)
        r = 0.9 * mkt + 0.014 * rng.standard_normal(n) + (0.025 * (np.log(bm0) + 0.6) + 0.04 * (gpa - 0.3)) / 252   # planted mild premium
        adj = 40 * np.exp(np.cumsum(r))
        for d, v in zip(idx, adj):
            prow.append((d, t, round(v, 4), round(v, 4)))
        mc0 = adj[0] * shares
        for q in quarters:
            book = bm0 * mc0 * rng.uniform(0.95, 1.05) * (1 + 0.02 * ((q.year - 2012) + 1))
            ni = max(-0.02, rng.normal(0.07, 0.04)) * book
            frows.append((t, q.date(), (q + pd.Timedelta(days=40)).date(), round(book, 1), round(ni, 1), round(gpa * assets, 1),
                          round(ni * 1.4, 1), round(assets, 1), round(0.2 * assets, 1), round(0.05 * assets, 1), round(shares, 2), secs[k % 6]))
    return {"prices.csv": pd.DataFrame(prow, columns=["date", "ticker", "adj_close", "close"]),
            "fundamentals.csv": pd.DataFrame(frows, columns=["ticker", "period_end", "filing_date", "book_equity", "net_income_ttm", "gross_profit_ttm",
                                                             "ebit_ttm", "total_assets", "total_debt", "cash", "shares_out", "sector"])}


GENERATORS = {"warrant_hedge": warrant_hedge, "convert_arb": convert_arb, "merger_arb": merger_arb, "etf_arb": etf_arb,
              "futures_basis": futures_basis, "swap_spread": swap_spread, "market_making": market_making,
              "fx_carry": fx_carry, "value_quality": value_quality}


def write(key, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for name, df in GENERATORS[key]().items():
        first = df.columns[0] if df.columns[0] in ("date", "timestamp") else None
        if first:
            df = df.sort_values([first] + [c for c in df.columns[1:2]], kind="stable")
        df.to_csv(os.path.join(out_dir, name), index=False)
    return out_dir
