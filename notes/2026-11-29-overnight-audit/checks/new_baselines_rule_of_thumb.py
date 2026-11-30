from pathlib import Path
REPO = Path(__file__).resolve().parents[3]  # repo root
import sys, pickle
sys.path.insert(0, str(REPO))
import numpy as np, pandas as pd
import rebalance as rb
D=str(REPO / "data") + "/"
inp=pickle.load(open(D+"model_inputs.pkl","rb"))
st=inp['stations']; docks=st.docks.to_numpy(); B=inp['total_bikes']
shifts={"overnight": rb.OVERNIGHT, "midday": rb.MIDDAY}
def run(vec_fn,label):
    def policy(inv,day,shift):
        return vec_fn(day) if shift=='overnight' else inv
    r=rb.simulate(inp['test_trips'],st,inp['start_inventory'],policy,inp['test_days'],shifts)
    tot=(r.failed_rentals+r.failed_returns)
    we=np.array([rb.day_type(d)=='weekend' for d in r.index])
    print(f"{label}: {tot.mean():.1f}/day  rentals {r.failed_rentals.mean():.0f} returns {r.failed_returns.mean():.0f} weekday {tot[~we].mean():.0f} weekend {tot[we].mean():.0f}")
    return tot
def fit(levels):
    levels=np.clip(levels,0,docks); lev=np.floor(levels*min(1,B/levels.sum())).astype(int)
    # distribute remaining bikes
    rem=B-lev.sum(); frac=levels*min(1,B/levels.sum())-lev
    for i in np.argsort(-frac)[:max(rem,0)]:
        if lev[i]<docks[i]: lev[i]+=1
    return lev
const=lambda v:(lambda day:v)
t0=run(const(np.array(inp['start_inventory'])*0),'zero (sanity: all empty)') if False else None
none=run(lambda day: None,'x') if False else None
lyft=run(const(inp['lyft_morning']),'current 6am (repro)')
half=run(const(docks//2),'half full (repro)')
prop=run(const(fit(docks*B/docks.sum())),'equal fraction of docks (42%), 830 bikes')
# rule of thumb by morning net flow (weekday training mean)
p,d=inp['pickups'],inp['dropoffs']
isw=np.array([rb.day_type(x)=='weekend' for x in inp['train_days']])
net=(d[~isw].mean(0)-p[~isw].mean(0))[:,4:7].sum(1)  # 7-10am clock
for thr,lo,hi in [(2,0.25,0.75),(2,0.1,0.9),(1,0.25,0.75)]:
    frac=np.where(net>thr,lo,np.where(net<-thr,hi,0.5))
    rule=fit(np.round(frac*docks))
    run(const(rule),f'rule of thumb thr {thr} lo {lo} hi {hi}')
    print('  n dest',(net>thr).sum(),'n origin',(net<-thr).sum())
# weekday/weekend aware stochastic reference
tg={k:rb.solve_targets(rb.at_hour(inp['curves'][k,'stochastic'],0),B)[0] for k in ('weekday','weekend')}
run(lambda day: tg[rb.day_type(day)],'optimized stochastic (repro)')
# optimized weekday targets on weekdays only? compare with lyft weekdays: 

# ---- table row numbers
def full(vec,label):
    pol=lambda inv,day,shift: vec if shift=='overnight' else inv
    r=rb.simulate(inp['test_trips'],st,inp['start_inventory'],pol,inp['test_days'],shifts)
    f=(r.failed_rentals+r.failed_returns).sum(); ev=r.rentals.sum()+r.returns.sum()
    print(f"{label}: failures/day {f/14:.1f}, failed returns/day {r.failed_returns.sum()/14:.0f}, failed rentals/day {r.failed_rentals.sum()/14:.0f}, pct of attempts {100*f/ev:.2f}, vs none {100*(1-f/14/831.64):.1f}%, bikes needed {vec.sum()}")
frac=np.where(net>2,0.25,np.where(net<-2,0.75,0.5)); full(fit(np.round(frac*docks)),'rule 25/75')
frac=np.where(net>2,0.1,np.where(net<-2,0.9,0.5)); full(fit(np.round(frac*docks)),'rule 10/90')
full(fit(docks*B/docks.sum()),'equal share 42%')
