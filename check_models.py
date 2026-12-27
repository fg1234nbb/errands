"""Correctness checks (run: python tests/check_models.py). Uses synthetic data only."""
import os, sys, shutil, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np, pandas as pd
from altlab import models as M, synth
from altlab.common import bs_call
from altlab.models.converts import convert_fair_value

ok = True
def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(("PASS " if cond else "FAIL ") + name + (f"   [{detail}]" if detail else ""))

tmp = tempfile.mkdtemp()
def folder(key, mod=None, gen=None):
    d = os.path.join(tmp, key); os.makedirs(d, exist_ok=True)
    for n, df in synth.GENERATORS[gen or key]().items():
        (mod(n, df) if mod else df).to_csv(os.path.join(d, n), index=False)
    return d

# 1. warrant hedge is delta-neutral: strategy return should be ~uncorrelated with the underlying basket
d = folder("warrant_hedge")
res = M.get("warrant_hedge").backtest(d)
stock = pd.read_csv(os.path.join(d, "stock_prices.csv"), parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
basket = stock.pct_change().mean(axis=1).reindex(res.returns.index)
c = res.returns.corr(basket)
check("warrant hedge ~market neutral (|corr| < 0.25)", abs(c) < 0.25, f"corr={c:.3f}")
w = res.extras["weights"]
ok_sign = all(((w[f"I:W{k}.WS"] * w[f"S:W{k}"]) <= 1e-12).all() for k in range(6))
check("each warrant's stock hedge has the opposite sign (and is non-zero when positioned)", ok_sign and (w[[c for c in w.columns if c.startswith("S:")]].abs().sum().sum() > 0))

# 2. convertible fair value limits
n = 3; T = np.array([4.0, 4.0, 4.0]); S = np.array([1e-4, 40.0, 1e4])
fv, dl, floor = convert_fair_value(S, T, np.full(n, .3), np.full(n, .02), .04, 0.0, 2.0, 2.5, 2)
check("convert value -> bond floor when stock ~ 0", abs(fv[0] - (floor[0] - 0)) < 3.0 and dl[0] < 1e-6, f"fair={fv[0]:.2f} floor={floor[0]:.2f}")
check("convert value -> parity when deep in the money, delta -> conversion ratio", abs(fv[2] / (2.0 * 1e4) - 1) < 0.01 and abs(dl[2] / 2.0 - 1) < 1e-6)
check("convertible book is market neutral", abs(M.get("convert_arb").backtest(folder("convert_arb")).returns.corr(
    pd.read_csv(os.path.join(tmp, "convert_arb", "stock_prices.csv"), parse_dates=["date"]).pivot(index="date", columns="ticker", values="close").pct_change().mean(axis=1))) < 0.25)

# 3. merger arb: completed deals earn roughly the entry spread; failed deals lose; no look-ahead in selection
d = folder("merger_arb")
res = M.get("merger_arb").backtest(d)
t = res.extras["deals"]; t = t[t.taken]
comp = t[t.outcome == "completed"]
gap = (comp.return_on_capital - comp.spread).mean()
check("completed deals return ~ entry spread (within 2.5 pts after costs & noise)", abs(gap) < 0.025, f"mean(ret-spread)={gap:.4f}")
check("terminated deals lose money on average", t[t.outcome == "terminated"].return_on_capital.mean() < -0.05)
# selection must not depend on outcome: flipping outcomes must not change which deals are taken
flip = os.path.join(tmp, "flip"); os.makedirs(flip)
for n_, df_ in synth.GENERATORS["merger_arb"]().items():
    if n_ == "deals.csv":
        df_ = df_.copy(); df_["outcome"] = df_["outcome"].map({"completed": "terminated", "terminated": "completed"})
    df_.to_csv(os.path.join(flip, n_), index=False)
t2 = M.get("merger_arb").backtest(flip).extras["deals"]
check("deal selection independent of eventual outcome", (t2.taken.values == res.extras["deals"].taken.values).all())

# 4. futures basis: hand-built single contract, mispricing converges linearly -> profit ~ mispricing captured
idx = pd.bdate_range("2023-01-02", periods=60)
exp = idx[-1]
m = np.linspace(0.003, 0, len(idx))
fb = pd.DataFrame({"date": idx, "contract": "X", "expiry": exp, "futures_price": 100 * (1 + m), "spot": 100.0, "rate": 0.0, "div_yield": 0.0})
d = os.path.join(tmp, "fb"); os.makedirs(d); fb.to_csv(os.path.join(d, "futures_basis.csv"), index=False)
r = M.get("futures_basis", max_positions=1, cost_bps=0.0).backtest(d)
check("futures basis captures mispricing (0.27%-0.30%)", 0.0025 < r.returns.sum() < 0.0031, f"profit={r.returns.sum():.4%}")
r2 = M.get("futures_basis", max_positions=1, cost_bps=5.0).backtest(d)
check("futures basis costs: 4 leg-trades x 5bps = 20bps off", abs((r.returns.sum() - r2.returns.sum()) - 0.0020) < 1e-4, f"{r.returns.sum()-r2.returns.sum():.4%}")

# 5. swap spread: edge on mean-reverting spreads, none on random-walk spreads
d = folder("swap_spread")
r_ou = M.get("swap_spread").backtest(d).metrics()["Sharpe"]
def rw(name, df):
    rng = np.random.default_rng(1); sp = np.cumsum(rng.standard_normal(len(df)) * 1.5)
    df = df.copy(); df["swap_10y"] = df["ust_10y"] + (20 + sp) / 100; df["swap_5y"] = df["ust_5y"] + (15 + np.cumsum(rng.standard_normal(len(df)) * 1.5)) / 100
    return df
r_rw = M.get("swap_spread").backtest(folder("swap_spread_rw", rw, gen="swap_spread")).metrics()["Sharpe"]
check("swap spread: positive on OU spreads, much worse on random walk", r_ou > 0.3 and r_rw < r_ou - 0.3, f"OU {r_ou:.2f} vs RW {r_rw:.2f}")

# 6. ETF arb: premium below costs -> (almost) no trades
def tiny(name, df):
    df = df.copy(); df["close"] = df["nav"] * (1 + np.random.default_rng(2).normal(0, 0.0003, len(df))); return df
r = M.get("etf_arb").backtest(folder("etf_tiny", tiny, gen="etf_arb"))
check("ETF arb: no trades when premium noise (3bp) < entry threshold (30bp)", r.trades is None or len(r.trades) == 0)

# 7. causality: value_quality and fx_carry weights up to a cut date are unchanged if later data is corrupted
d = folder("value_quality"); full = M.get("value_quality").backtest(d).extras["weights"]
cut = pd.Timestamp("2019-06-28")
def corrupt_vq(name, df):
    df = df.copy()
    if name == "fundamentals.csv":
        df.loc[pd.to_datetime(df.filing_date) > cut - pd.Timedelta(days=10), "book_equity"] *= 50
    if name == "prices.csv":
        df.loc[pd.to_datetime(df.date) > cut, ["adj_close", "close"]] *= 3
    return df
bad = M.get("value_quality").backtest(folder("vq_bad", corrupt_vq, gen="value_quality")).extras["weights"]
common = full.index[full.index <= cut - pd.Timedelta(days=5)]
check("value_quality: weights before the cut unaffected by later/unfiled data", np.allclose(full.loc[common].values, bad.loc[common].values))
d = folder("fx_carry"); full = M.get("fx_carry").backtest(d).extras["weights"]
def corrupt_fx(name, df):
    df = df.copy()
    if name == "short_rates.csv":
        df.loc[pd.to_datetime(df.date) > "2016-01-04", "rate"] = np.random.default_rng(3).random((pd.to_datetime(df.date) > "2016-01-04").sum()) * 0.1
    return df
bad = M.get("fx_carry").backtest(folder("fx_bad", corrupt_fx, gen="fx_carry")).extras["weights"]
common = full.index[full.index <= "2016-01-04"]
check("fx_carry: weights before the cut unaffected by later rates", np.allclose(full.loc[common].values, bad.loc[common].values))

# 8. market making: no trade prints -> no fills, no P&L ; vol of P&L reasonable
def notrades(name, df):
    df = df.copy(); df["trade_price"] = np.nan; df["trade_size"] = np.nan; return df
r = M.get("market_making").backtest(folder("mm_nt", notrades, gen="market_making"))
check("market making: no trades -> zero fills and zero P&L", r.trades is None or len(r.trades) == 0 and abs(r.extras["daily_pnl"]).sum() < 1e-9)
r = M.get("market_making").backtest(folder("market_making"))
check("market making: inventory limit respected", r.extras["max_abs_inventory"] <= 500 + 1e-9, f"max inv {r.extras['max_abs_inventory']:.0f}")
check("market making: worse fill assumptions reduce P&L",
      M.get("market_making", fill_ratio=0.1, latency_events=3).backtest(folder("market_making")).extras["daily_pnl"].sum() < r.extras["daily_pnl"].sum())

shutil.rmtree(tmp)
print("\nALL PASSED" if ok else "\nSOME CHECKS FAILED")
sys.exit(0 if ok else 1)
