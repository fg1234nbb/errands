import numpy as np
import pandas as pd

from ..common import Result, bs_call
from ..schema import Col, FileSpec
from ._hedged import hedged_book
from .base import Model, pivot_prices
from .warrants import STOCK


def convert_fair_value(S, T, vol, r, spread, q, cr100, coupon_pct, freq):
    """Clean fair value per 100 par, hedge delta (shares per 100 par) and dirty bond floor."""
    n = len(T)
    cpn = coupon_pct / freq
    floor_dirty, accrued = np.full(n, np.nan), np.full(n, np.nan)
    for k_, Tn in enumerate(T):
        if Tn <= 0:
            continue
        m = int(np.floor(Tn * freq - 1e-9))
        taus = Tn - np.arange(0, m + 1) / freq
        taus = taus[taus > 0]
        y = r[k_] + spread
        floor_dirty[k_] = cpn * np.exp(-y * taus).sum() + 100.0 * np.exp(-y * Tn)
        tau_next = taus.min() if len(taus) else Tn
        accrued[k_] = cpn * (1.0 - min(1.0, tau_next * freq))
    c, d_ = bs_call(S, 100.0 / cr100, T, vol, r, q)
    return floor_dirty + cr100 * c - accrued, cr100 * d_, floor_dirty


class ConvertArb(Model):
    key = "convert_arb"
    name = "Convertible-bond arbitrage"
    family = "Derivatives relative value"
    concept = ("A convertible bond = straight bond + call option on the stock. Hedge funds buy cheap convertibles, short delta shares of the "
               "stock, and collect (1) coupon carry, (2) gamma profit from re-hedging as the stock whips around, and (3) richening toward "
               "fair value. A close cousin of Thorp's warrant hedging, run at scale by funds in the 1990s-2000s (and a famous victim of the 2005 and 2008 deleveraging).")
    risks = "Credit spread widening, borrow recalls/short bans (2008), crowded deleveraging, call/put features, volatility mis-estimation."
    simplifications = ("Bond floor discounts coupons at rate + a constant credit spread; option = BS call on conversion value; no call, put or "
                       "make-whole features; no credit-option interaction; daily delta re-hedge; coupon accrual added as carry.")
    SPECS = [
        STOCK,
        FileSpec("convertible_prices.csv", "Daily clean price of each convertible, quoted per 100 par.",
                 [Col("date", "date", "Trading date", example="2024-03-15"),
                  Col("bond_id", "str", "Unique bond id (ISIN/CUSIP/any string)", example="XYZ 2.5 2028"),
                  Col("clean_price", "float", "Clean price per 100 par (e.g. 104.25)", positive=True, example="104.25")],
                 key=("date", "bond_id"), history="3+ years; convertibles trade thinly so expect gaps (forward-filled up to 5 days)",
                 sources="Bloomberg/Refinitiv; TRACE for US corporate bond prints (convertibles included); broker runs"),
        FileSpec("convertible_terms.csv", "One row per convertible.",
                 [Col("bond_id", "str", "Matches convertible_prices.csv", example="XYZ 2.5 2028"),
                  Col("underlying", "str", "Underlying ticker", example="XYZ"),
                  Col("par", "float", "Face value of one bond (e.g. 1000)", positive=True, example="1000"),
                  Col("coupon_pct", "float", "Annual coupon, percent of par (2.5 = 2.5%)", example="2.5"),
                  Col("coupon_freq", "int", "Coupons per year (1, 2, 4)", positive=True, example="2"),
                  Col("maturity", "date", "Maturity date", example="2028-06-15"),
                  Col("conversion_ratio", "float", "Shares received per bond of face value `par`", positive=True, example="15.2"),
                  Col("credit_spread", "float", "Annual credit spread of the issuer's straight debt as a decimal", required=False, example="0.04"),
                  Col("dividend_yield", "float", "Stock dividend yield as decimal", required=False, example="0.00")],
                 key=("bond_id",), min_rows=1, freq="static", sources="Offering memorandum / prospectus; Bloomberg DES"),
        FileSpec("rates.csv", "Risk-free rate time series (optional; `rate` parameter used otherwise).",
                 [Col("date", "date", "Date", example="2024-03-15"),
                  Col("rate", "float", "Annual cont.-comp. risk-free rate, decimal", example="0.045")],
                 optional=True, sources="FRED"),
    ]
    DEFAULTS = dict(vol_window=60, vol_floor=0.20, entry=0.015, exit=0.0, stop=0.15, allow_short=False,
                    min_days=60, max_positions=10, max_gross_per_position=2.0, default_spread=0.03,
                    cost_bps=25.0, borrow_bps=150.0, rate=0.02, vol_override=None)

    def run(self, data):
        p = self.p
        px = pivot_prices(data["stock_prices.csv"], "ticker", "close")
        bp = pivot_prices(data["convertible_prices.csv"], "bond_id", "clean_price")
        terms = data["convertible_terms.csv"].set_index("bond_id")
        ids = [i for i in bp.columns if i in terms.index and terms.loc[i, "underlying"] in px.columns]
        if not ids:
            raise ValueError("No bond ids match both convertible_terms.csv and stock_prices.csv")
        idx = bp.index.intersection(px.index)
        px, bp = px.loc[idx], bp.loc[idx, ids]
        r = (data["rates.csv"].set_index("date")["rate"].reindex(idx, method="ffill").fillna(p["rate"])
             if "rates.csv" in data else pd.Series(p["rate"], index=idx))
        fair, dsh, valid = (pd.DataFrame(np.nan, index=idx, columns=ids) for _ in range(3))
        carry = pd.DataFrame(0.0, index=idx, columns=ids)
        tick_of = {}
        for i in ids:
            t = terms.loc[i]
            tick_of[i] = t["underlying"]
            S = px[t["underlying"]]
            vol = (np.log(S).diff().rolling(p["vol_window"]).std() * np.sqrt(252)).clip(lower=p["vol_floor"])
            if p["vol_override"]:
                vol = vol * 0 + p["vol_override"]
            q = 0.0 if pd.isna(t.get("dividend_yield", np.nan)) else t["dividend_yield"]
            spread = p["default_spread"] if pd.isna(t.get("credit_spread", np.nan)) else t["credit_spread"]
            T = ((t["maturity"] - idx).days.values) / 365.25
            cr100 = t["conversion_ratio"] * 100.0 / t["par"]
            fair[i], dsh[i], floor_dirty = convert_fair_value(S.values, T, vol.values, r.values, spread, q, cr100,
                                                              t["coupon_pct"], int(t["coupon_freq"]))
            valid[i] = (T * 365.25 > p["min_days"]) & np.isfinite(floor_dirty) & bp[i].notna().values & vol.notna().values
            carry[i] = (t["coupon_pct"] / bp[i]) / 252.0                   # coupon income per $ of bond per day
        net, st, mis, w, trades = hedged_book(px, bp, fair, dsh, carry, tick_of, valid.astype(bool), p)
        res = Result(self.name, net, trades, {"mispricing": mis, "state": st, "weights": w, "fair_value": fair})
        res.notes.append("Credit spread is a constant per bond (terms file or default_spread); spread changes are the main un-hedged risk here.")
        return res
