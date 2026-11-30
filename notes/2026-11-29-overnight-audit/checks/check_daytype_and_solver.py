from pathlib import Path
REPO = Path(__file__).resolve().parents[3]  # repo root
import sys, pickle, glob, os
sys.path.insert(0, str(REPO))
import numpy as np, pandas as pd
import rebalance as rb
R=str(REPO / "results") + "/"
D=str(REPO / "data") + "/"
inp=pickle.load(open(D+"model_inputs.pkl","rb")); st=inp['stations']
trips=rb.load_trips(set(st.short_name))
print('cambridge trips (start or end)',len(trips),'service_day>=Sep1')
tr=trips[trips.service_day<rb.TEST_START]; print('train trips',len(tr),'test',len(trips)-len(tr))
# raw count without service-day filter
print('start in cam',trips.start_station_id.isin(set(st.short_name)).sum(),'end in cam',trips.end_station_id.isin(set(st.short_name)).sum())
# Ames Oct net
a='M32037'
oct_=trips[(trips.start.dt.month==10)]
s=(oct_.start_station_id==a).sum(); 
oc_end=trips[(trips.end.dt.month==10)]; e=(oc_end.end_station_id==a).sum(); s2=(trips[trips.start.dt.month==10].start_station_id==a).sum()
print('Ames Oct starts',s2,'ends',e,'net',e-s2)
sep_s=(trips[trips.start.dt.month==9].start_station_id==a).sum(); sep_e=(trips[trips.end.dt.month==9].end_station_id==a).sum(); print('Sep net',sep_e-sep_s)
# pickups per day Sep-Oct all
days=sorted(trips.service_day.unique()); print('n days',len(days))
rent=trips.start_station_id.isin(set(st.short_name)).sum(); print('rentals/day over all days',rent/len(days))
# day-type table
def F(n):
    d=pd.read_csv(R+n+'.csv'); d['tot']=d.failed_rentals+d.failed_returns; d['we']=pd.to_datetime(d.service_day).dt.weekday>=5; return d
names=['none','reset-half','reset-lyft','reset-deterministic','reset-stochastic','reset-robust','reset-stochastic-plus-midday','reset-stochastic-corrected','reset-robust-corrected','greedy-1','mip-1','greedy-2','mip-2','mip-4','mip-1-plus-midday','greedy-2-plus-midday','mip-2-plus-midday']
print('name | all | weekday(10d) | weekend(4d) | wkday rentals fail | wkday returns fail')
for n in names:
    d=F(n); w=d[~d.we]; e=d[d.we]
    print(f"{n:34s} {d.tot.mean():7.0f} {w.tot.mean():7.0f} {e.tot.mean():7.0f}  {w.failed_rentals.mean():6.0f} {w.failed_returns.mean():6.0f}")
# solver by shift
for n,k in [('mip-1-plus-midday',1),('mip-2-plus-midday',2)]:
    s=pd.read_csv(R+n+'-solver.csv'); per=len(s)//14; 
    # order: per day overnight trucks (k) then midday trucks (k)
    s['pos']=np.arange(len(s))%(2*k); s['shift']=np.where(s.pos<k,'overnight','midday')
    for sh,g in s.groupby('shift'):
        print(n,sh,len(g),'proven<=1%',round(100*(g.gap<=0.0101).mean(),1),'avg sec',round(g.seconds.mean(),1),'median gap',round(g.gap.median(),4),'nulls',g.gap.isna().sum(),'optimal flag %',round(100*g.optimal.mean(),1))
