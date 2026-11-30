from pathlib import Path
REPO = Path(__file__).resolve().parents[3]  # repo root
import sys, pickle, glob
sys.path.insert(0, str(REPO))
import numpy as np, pandas as pd
import rebalance as rb
D=str(REPO / "data") + "/"
inp=pickle.load(open(D+"model_inputs.pkl","rb"))
st=inp['stations']
print('stations',len(st),'docks',st.docks.sum(),'bikes',inp['total_bikes'])
print('half full total', (st.docks//2).sum(), 'start_inv sum', inp['start_inventory'].sum(), 'lyft sum', inp['lyft_morning'].sum())
print('train days',len(inp['train_days']),'test',len(inp['test_days']), sum(rb.day_type(d)=='weekday' for d in inp['train_days']), sum(rb.day_type(d)=='weekend' for d in inp['train_days']))
tt=inp['test_trips']; print('test trips',len(tt))
print('curve keys', list(inp['curves'].keys())[:3])
# pickups/dropoffs train
p,dr=inp['pickups'],inp['dropoffs']
print('train pickups/day',p.sum()/len(p))
hr=p.sum((0,1)); print('share pickups service hours 23,0(2-4am?)', hr[23]/hr.sum(), hr[0]/hr.sum(), (hr[23]+hr[0])/hr.sum())
# 2-4am service hours: clock 2,3 -> service hour 23 and 0
# correction avg
pf,df=inp['pickup_factor'],inp['dropoff_factor']; wf,wd=inp['weekend_factors']
wk=np.ones(len(p),bool)
isw=np.array([rb.day_type(d)=='weekend' for d in inp['train_days']])
pm=p[~isw].mean(0); dm=dr[~isw].mean(0)
print('weekday pickup corr simple mean',pf.mean(),'weighted',(pm*pf).sum()/pm.sum()-1, 'dropoff simple',df.mean(),'weighted',(dm*df).sum()/dm.sum()-1)
pm=p[isw].mean(0); dm=dr[isw].mean(0)
print('weekend pickup',wf.mean(),(pm*wf).sum()/pm.sum()-1,'drop',wd.mean(),(dm*wd).sum()/dm.sum()-1)
# stochastic targets vs lyft
tgt=rb.solve_targets(rb.at_hour(inp['curves']['weekday','stochastic'],0),inp['total_bikes'])[0]
ly=inp['lyft_morning']; docks=st.docks.to_numpy()
print('targets sum',tgt.sum(),'abs diff/2',np.abs(tgt-ly).sum()/2,'pos diff',np.clip(tgt-ly,0,None).sum(),'neg',np.clip(ly-tgt,0,None).sum(),'n>=3',(np.abs(tgt-ly)>=3).sum())
tw=rb.solve_targets(rb.at_hour(inp['curves']['weekend','stochastic'],0),inp['total_bikes'])[0]
print('weekend tgt vs lyft abs/2',np.abs(tw-ly).sum()/2)
# net arrivals 7-10 am clock => service hours 4,5,6 (7,8,9 a.m.)? 7 to 10 -> clock 7,8,9 -> service 4,5,6
isk=~isw
net=(dr[isk].mean(0)-p[isk].mean(0))[:, 4:7].sum(1)
for lab,idx in (('top net arrivals',np.argsort(-net)[:10]),('top net departures',np.argsort(net)[:10])):
    print(lab,'ours %full',(tgt[idx]/docks[idx]).mean(), 'lyft %full',(ly[idx]/docks[idx]).mean(), 'ours mean bikes/docks sum ratio',tgt[idx].sum()/docks[idx].sum(), ly[idx].sum()/docks[idx].sum())
print('net 7-10 using service hours 4:7 names', st.name.to_numpy()[np.argsort(-net)[:5]])
# Ames
for i,n in enumerate(st.name):
    if 'Ames' in n: print(n, st.short_name[i], docks[i], 'net train', (dr[:,i,:].sum()-p[:,i,:].sum()))
