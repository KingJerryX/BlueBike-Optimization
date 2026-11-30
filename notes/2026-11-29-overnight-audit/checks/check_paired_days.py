from pathlib import Path
REPO = Path(__file__).resolve().parents[3]  # repo root
import pandas as pd, numpy as np
R=str(REPO / "results") + "/"
def F(n):
    d=pd.read_csv(R+n+'.csv'); return (d.failed_rentals+d.failed_returns).to_numpy(), (pd.to_datetime(d.service_day).dt.weekday>=5).to_numpy()
def cmp(a,b):
    x,we=F(a); y,_=F(b)
    for lab,m in (('weekday',~we),('weekend',we),('all',np.ones(14,bool))):
        d=(x-y)[m]; print(f"{a} vs {b} [{lab}] mean diff {d.mean():.0f} ({100*d.mean()/x[m].mean():.1f}%), {b} better on {(d>0).sum()}/{m.sum()} days")
cmp('reset-lyft','reset-stochastic'); cmp('reset-lyft','reset-stochastic-plus-midday'); cmp('reset-lyft','mip-2-plus-midday'); cmp('reset-lyft','mip-1-plus-midday')
cmp('none','reset-stochastic')
