import sys, numpy as np, pandas as pd
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__file__), '..'))
from quantlab import data, strategies as S
# causality test: weights computed on truncated history must equal weights computed on full history
for cls in S.ALL:
    s=cls()
    if s.key in ("shortvol","coveredcall"): kind="stream"
    else: kind="w"
    p=data.synthetic_prices(data.UNIVERSES[s.universe],"2015-01-01","2022-12-31")
    cut=len(p)-300
    for c in (cut, cut+120):
        sub=p.iloc[:c+1]
        if kind=="w":
            a=s.weights(sub).iloc[-1].fillna(0); b=s.weights(p).iloc[c].fillna(0)
            # state-machine strategies depend on path start, both start at same row so should match
            d=np.abs(a-b).max()
        else:
            a=s.returns(sub).iloc[-1]; b=s.returns(p).iloc[c]; d=abs(a-b)
        print(f"{s.key:12s} cut={c} maxdiff={d:.2e}", "OK" if d<1e-9 else "LOOKAHEAD?!")
