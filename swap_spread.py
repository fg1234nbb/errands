import numpy as np
import pandas as pd

from ..common import Result
from ..schema import Col, FileSpec
from .base import Model

DURATION = {"2y": 1.9, "3y": 2.8, "5y": 4.6, "7y": 6.3, "10y": 8.5, "30y": 16.0}


class SwapSpreadArb(Model):
    key = "swap_spread"
    name = "Swap-spread / fixed-income relative value (LTCM-style)"
    family = "Rates relative value"
    concept = ("The swap spread = swap rate - Treasury yield of the same maturity. It tends to mean-revert around a level set by bank credit and "
               "Treasury supply/demand. A spread-narrowing trade is: receive fixed on a swap, short the Treasury (financed in repo). Long-Term Capital "
               "Management ran this and similar convergence trades with ~25x leverage until the 1998 Russian default blew spreads out.")
    risks = "Leverage + spread widening in a flight to quality (the LTCM failure mode), repo funding squeezes, structural regime changes (post-2008 negative long-end swap spreads)."
    simplifications = ("P&L = position x change in spread x modified duration (a constant per tenor) + carry of the spread; leverage is a flat multiple; "
                       "financing at the repo/OIS basis is a parameter; no convexity, no curve roll.")
    SPECS = [FileSpec("rates.csv", "Daily par swap rates and Treasury yields in percent. Add one swap_X and ust_X column pair per tenor (X in 2y,3y,5y,7y,10y,30y).",
                      [Col("date", "date", "Trading date", example="2024-03-15"),
                       Col("swap_10y", "float", "10y fixed-rate swap rate (SOFR), percent", example="3.95"),
                       Col("ust_10y", "float", "10y on-the-run Treasury yield, percent", example="4.20"),
                       Col("swap_5y", "float", "optional: 5y swap rate, percent", required=False, example="3.90"),
                       Col("ust_5y", "float", "optional: 5y Treasury yield, percent", required=False, example="4.15"),
                       Col("swap_2y", "float", "optional: 2y swap rate", required=False, example="4.40"),
                       Col("ust_2y", "float", "optional: 2y Treasury yield", required=False, example="4.60"),
                       Col("swap_30y", "float", "optional: 30y swap rate", required=False, example="3.70"),
                       Col("ust_30y", "float", "optional: 30y Treasury yield", required=False, example="4.40")],
                      key=("date",), min_rows=250, history="10+ years if possible (spread regimes change)",
                      sources="Bloomberg/Refinitiv (swap rates are licensed; the ICE Swap Rate series previously on FRED was removed, so check what your vendor offers); Treasury yields from FRED (DGS10 etc.) or treasury.gov")]
    DEFAULTS = dict(z_window=252, entry_z=1.5, exit_z=0.3, stop_z=4.0, cooldown=20, leverage=5.0,
                    financing_bp=0.0, cost_bp_per_trade=0.5, tenors=None)

    def run(self, data):
        p = self.p
        df = data["rates.csv"].set_index("date").sort_index()
        tenors = p["tenors"] or [c[5:] for c in df.columns if c.startswith("swap_") and f"ust_{c[5:]}" in df.columns]
        if not tenors:
            raise ValueError("rates.csv needs at least one matching swap_X / ust_X column pair")
        total = pd.Series(0.0, index=df.index)
        trades, spreads = [], {}
        for ten in tenors:
            sp = (df[f"swap_{ten}"] - df[f"ust_{ten}"]) * 100.0                 # bp
            spreads[ten] = sp
            z = (sp - sp.rolling(p["z_window"]).mean()) / sp.rolling(p["z_window"]).std()
            dur = DURATION.get(ten, 8.5)
            state, cool = 0, 0
            pos = np.zeros(len(sp))
            for t in range(len(sp)):
                zt = z.iloc[t]
                cool = max(0, cool - 1)
                if not np.isfinite(zt):
                    pos[t] = 0
                    continue
                if state == 0 and cool == 0:
                    if zt > p["entry_z"]:
                        state = -1                                             # spread rich -> bet on narrowing
                    elif zt < -p["entry_z"]:
                        state = 1
                    if state:
                        trades.append({"date": sp.index[t], "tenor": ten, "side": "short spread (receive swap/short UST)" if state < 0 else "long spread", "z": zt, "spread_bp": sp.iloc[t]})
                elif state != 0:
                    if abs(zt) < p["exit_z"]:
                        state = 0
                    elif -state * zt > p["stop_z"]:
                        state, cool = 0, p["cooldown"]                         # stop-out: spread moved against us beyond stop_z
                pos[t] = state
            s = pd.Series(pos, index=sp.index)
            held = s.shift(1).fillna(0)
            pnl = held * sp.diff() * dur * 1e-4 - held * ((sp / 1e4) + p["financing_bp"] / 1e4) / 252.0
            cost = s.diff().abs().fillna(0) * p["cost_bp_per_trade"] * dur * 1e-4
            total += p["leverage"] / len(tenors) * (pnl.fillna(0) - cost.fillna(0))
        res = Result(self.name, total, pd.DataFrame(trades), {"spread_bp": pd.DataFrame(spreads)})
        res.notes.append("Leverage multiplies both P&L and drawdown linearly. Try -p leverage=15 to see how LTCM-style sizing behaves.")
        return res
