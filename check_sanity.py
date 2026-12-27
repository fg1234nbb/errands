import sys, numpy as np, pandas as pd
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__file__), '..'))
from quantlab import data, engine, strategies as S
# 1) option engine fair-value test: constant-vol GBM, VIX == true vol, zero drift/rates/costs -> short straddle mean return ~ 0
rng=np.random.default_rng(1); n=252*40
sig=0.2; r=rng.standard_normal(n)*sig/np.sqrt(252) - 0.5*sig**2/252   # martingale in price
idx=pd.bdate_range("2000-01-01",periods=n)
p=pd.DataFrame({"SPY":100*np.exp(r.cumsum()),"^VIX":20.0},index=idx)
for cls,kw in ((S.ShortVolStraddle,{}),(S.CoveredCall,{}),(S.CoveredCall,{"put_write":True})):
    s=cls(slippage=0.0,r=0.0,**kw)
    ret=s.returns(p); ann=ret.mean()*252
    se=ret.std()*np.sqrt(252)/np.sqrt(40)
    print(cls.key,kw,f"ann mean ret={ann:+.4f}  (std err {se:.4f}) vol={ret.std()*np.sqrt(252):.3f}")
# 2) engine: buyhold == SPY returns minus nothing
ps=data.synthetic_prices(["SPY"],"2015-01-01","2020-01-01")
res=engine.run_backtest(S.BuyHold(),ps,cost_bps=0,borrow_bps=0)
print("buyhold vs SPY total return:", f"{res.equity.iloc[-1]:.4f}", f"{ps.SPY.iloc[-1]/ps.SPY.iloc[1]:.4f}")
# 3) pairs: did it find planted pairs?
pe=data.synthetic_prices(data.UNIVERSES["equities"],"2012-01-01","2024-12-31")
pt=S.PairsTrading()
print("selected:",[(pe.columns[i] if False else None) for i in []])
lp=np.log(pe).iloc[-252:].dropna(axis=1)
sel=pt._select(lp)
cols=list(lp.columns)
print([(cols[i],cols[j],round(pv,4),round(hl,1)) for pv,i,j,h,a,sd,hl in sel])
