import numpy as np
import pandas as pd

from ..common import Result
from ..schema import Col, FileSpec
from .base import Model


class MarketMaking(Model):
    key = "market_making"
    name = "Market making (Avellaneda-Stoikov)"
    family = "High-frequency / liquidity provision"
    concept = ("A market maker posts a bid and an ask and earns the spread when both sides trade, but ends up holding inventory whose value moves. "
               "Avellaneda & Stoikov (2008) solve the optimal quotes: shift the 'reservation price' away from mid in proportion to inventory "
               "(r = mid - q*gamma*sigma^2*tau, with q in lots and prices in ticks) and set the spread from volatility and order-arrival intensity "
               "(delta = gamma*sigma^2*tau + (2/gamma)*ln(1 + gamma/k)). Quote skew pushes inventory back toward zero.")
    risks = ("Adverse selection (informed flow picks you off), inventory blow-ups in trends, latency and queue position (the main real-world edge), "
             "exchange fee tiers, and model misfit of the order-arrival parameter k.")
    simplifications = ("Quotes are refreshed each event (with `latency_events` delay); a quote is filled when a trade prints through it, for "
                       "`fill_ratio` of the printed size (a crude queue-position proxy); no market impact of our own orders; fixed order size; "
                       "inventory flattened at the session end at mid minus half-spread.")
    SPECS = [FileSpec("ticks.csv", "Top-of-book quotes and trade prints for ONE instrument, time-ordered. One row per quote update or trade.",
                      [Col("timestamp", "datetime", "Event time (ISO, at least 100 ms resolution, exchange timezone consistent)", example="2024-03-15 09:30:00.250"),
                       Col("bid", "float", "Best bid price after this event", positive=True, example="100.01"),
                       Col("ask", "float", "Best ask price after this event", positive=True, example="100.03"),
                       Col("bid_size", "float", "Best bid size (shares); optional", required=False, example="500"),
                       Col("ask_size", "float", "Best ask size (shares); optional", required=False, example="300"),
                       Col("trade_price", "float", "Price of a trade print at this event; leave blank on quote-only rows", required=False, example=""),
                       Col("trade_size", "float", "Size of the trade print", required=False, example=""),
                       Col("trade_side", "str", "Aggressor: B = buyer-initiated, S = seller-initiated; optional (inferred from prior quote if blank)", required=False, example="")],
                      min_rows=5000, freq="tick / L1", history="20+ trading days of a liquid name",
                      sources="Databento, Polygon, LOBSTER (Nasdaq ITCH reconstructions), Refinitiv Tick History, Bloomberg B-PIPE history, exchange historical feeds; avoid consolidated 1-second bars - you need quotes AND trades")]
    DEFAULTS = dict(gamma=0.1, k=1.5,   # gamma: risk aversion per lot*tick; k: order-flow decay per tick;
                     horizon_s=60.0, vol_halflife_s=300.0, size=100, max_inventory=500,
                    tick=0.01, fill_ratio=0.3, latency_events=1, maker_fee_bps=0.0, capital=100000.0,
                    flatten_cost_ticks=0.5, min_spread_ticks=1)

    def run(self, data):
        p = self.p
        df = data["ticks.csv"].reset_index(drop=True)
        ts = df["timestamp"].values.astype("datetime64[ns]").astype("int64") / 1e9
        bid, ask = df["bid"].values, df["ask"].values
        tp = df["trade_price"].values if "trade_price" in df else np.full(len(df), np.nan)
        tsz = df["trade_size"].values if "trade_size" in df else np.full(len(df), np.nan)
        side = df["trade_side"].astype("string").str.upper().values if "trade_side" in df else np.full(len(df), None)
        day = df["timestamp"].dt.date.values
        mid = (bid + ask) / 2
        mt = mid / p["tick"]                              # mid in ticks: all A-S maths below is in tick units
        tick, gam, k = p["tick"], p["gamma"], p["k"]
        n = len(df)
        lam = np.log(2) / p["vol_halflife_s"]
        var_s = np.nan
        q, cash = 0.0, 0.0
        live_bid = live_ask = np.nan                      # quotes in force (set from earlier events)
        pending = []                                      # (activation_event, bid, ask)
        fills, day_pnl, day_flat = [], {}, {}
        inv_path = np.zeros(n)
        cum = np.zeros(n)
        cur_day = day[0]
        eq_start = 0.0
        def close_day(i_last):
            nonlocal q, cash
            flat = p["flatten_cost_ticks"] * tick * abs(q)
            cash += q * mid[i_last] - flat
            q = 0.0
            return cash
        for i in range(n):
            if day[i] != cur_day:
                end_cash = close_day(i - 1)
                day_pnl[cur_day] = end_cash - eq_start
                eq_start, cur_day = end_cash, day[i]
                live_bid = live_ask = np.nan
                pending.clear()
                var_s = np.nan
            # activate quotes whose latency has elapsed
            while pending and pending[0][0] <= i:
                _, live_bid, live_ask = pending.pop(0)
            # fills from a trade print at this event against quotes live BEFORE it
            if np.isfinite(tp[i]) and np.isfinite(tsz[i]):
                prev = i - 1
                s = side[i]
                if s is None or s is pd.NA or s not in ("B", "S"):
                    s = "S" if tp[i] <= bid[prev] else ("B" if tp[i] >= ask[prev] else "?")
                if s == "S" and np.isfinite(live_bid) and tp[i] <= live_bid and q < p["max_inventory"]:
                    qty = min(p["size"], p["fill_ratio"] * tsz[i], p["max_inventory"] - q)
                    if qty > 0:
                        q += qty; cash -= qty * live_bid + qty * live_bid * p["maker_fee_bps"] / 1e4
                        fills.append((i, +1, qty, live_bid, mid[i]))
                if s == "B" and np.isfinite(live_ask) and tp[i] >= live_ask and q > -p["max_inventory"]:
                    qty = min(p["size"], p["fill_ratio"] * tsz[i], q + p["max_inventory"])
                    if qty > 0:
                        q -= qty; cash += qty * live_ask - qty * live_ask * p["maker_fee_bps"] / 1e4
                        fills.append((i, -1, qty, live_ask, mid[i]))
            # volatility estimate (price units per sqrt second) from mid changes
            if i > 0 and day[i - 1] == day[i]:
                dt = max(ts[i] - ts[i - 1], 1e-3)
                dm2 = (mt[i] - mt[i - 1]) ** 2 / dt
                var_s = dm2 if not np.isfinite(var_s) else var_s + (1 - np.exp(-lam * dt)) * (dm2 - var_s)
            inv_path[i] = q
            cum[i] = cash + q * mid[i]
            # new quotes from Avellaneda-Stoikov
            if np.isfinite(var_s):
                tau = p["horizon_s"]
                q_lots = q / p["size"]
                res_t = mt[i] - q_lots * gam * var_s * tau                       # reservation price (ticks)
                half_t = 0.5 * (gam * var_s * tau + (2.0 / gam) * np.log(1 + gam / k))
                half_t = max(half_t, 0.5 * p["min_spread_ticks"])
                qb = np.floor(res_t - half_t) * tick
                qa = np.ceil(res_t + half_t) * tick
                qb = min(qb, ask[i] - tick)           # never cross the market
                qa = max(qa, bid[i] + tick)
                if q >= p["max_inventory"]:
                    qb = np.nan
                if q <= -p["max_inventory"]:
                    qa = np.nan
                pending.append((i + 1 + p["latency_events"], qb if np.isfinite(qb) else -np.inf, qa if np.isfinite(qa) else np.inf))
        end_cash = close_day(n - 1)
        day_pnl[cur_day] = end_cash - eq_start
        daily = pd.Series(day_pnl)
        daily.index = pd.to_datetime(daily.index)
        rets = daily / p["capital"]
        f = pd.DataFrame(fills, columns=["event", "side", "qty", "price", "mid_at_fill"])
        extras = {"daily_pnl": daily, "intraday_pnl": pd.Series(cum, index=df["timestamp"]), "inventory": pd.Series(inv_path, index=df["timestamp"])}
        if len(f):
            f["spread_captured"] = f["side"] * (f["mid_at_fill"] - f["price"])      # signed vs mid at fill
            extras.update(fills=len(f), volume=float(f.qty.sum()), avg_abs_inventory=float(np.abs(inv_path).mean()),
                          max_abs_inventory=float(np.abs(inv_path).max()), pnl_per_share=float(daily.sum() / f.qty.sum()))
        res = Result(self.name, rets, f, extras)
        res.notes.append(f"Returns are daily P&L / capital ({p['capital']:,.0f}). Sharpe over a few weeks of data is noisy; use 60+ days.")
        res.notes.append("Fill model is the key assumption: re-run with fill_ratio=0.1 and latency_events=3 - if P&L vanishes, the edge was queue position.")
        return res
