from pathlib import Path
REPO = Path(__file__).resolve().parents[3]  # repo root
import sys, glob
sys.path.insert(0, str(REPO))
import numpy as np, pandas as pd
import rebalance as rb
logs=rb.load_status_logs()
print(logs.columns.tolist())
print('rows',len(logs),'snapshots',logs.local_time.nunique(), 'first',logs.local_time.min(),'last',logs.local_time.max(), 'stations',logs.short_name.nunique())
logs['svc_date']=(logs.local_time-pd.Timedelta(hours=3)).dt.normalize()
logs['wd']=logs.svc_date.dt.weekday
logs['weekend']=logs.wd>=5
print(logs.groupby('weekend')[['was_empty','was_full']].mean())
print('service dates',sorted(logs.svc_date.dt.strftime('%m-%d').unique()))
# by clock-day instead of service day
logs['wd2']=logs.local_time.dt.weekday>=5
print('by clock day',logs.groupby('wd2')[['was_empty','was_full']].mean())
# snapshots per day
print(logs.groupby(logs.local_time.dt.date).local_time.nunique())
# weekend 2-4pm empty
we=logs[logs.weekend]; 
h=we.groupby(we.local_time.dt.hour).was_empty.mean(); print('weekend empty by hour',h.round(3).to_dict())
wk=logs[~logs.weekend]
h=wk.groupby(wk.local_time.dt.hour)[['was_empty','was_full']].mean(); print(h.round(3))
print('stations ever empty',logs.groupby('short_name').was_empty.any().sum(),'ever full',logs.groupby('short_name').was_full.any().sum())
# jumps
piv=logs.pivot_table(index='local_time',columns='short_name',values='num_bikes_available').sort_index()
dif=piv.diff()
# only consecutive 5-min
gap=piv.index.to_series().diff()
ok=gap<=pd.Timedelta(minutes=6)
dd=dif[ok.values]
big=(dd.abs()>=6)
print('jumps>=6 (abs)',int(big.sum().sum()), 'up',int((dd>=6).sum().sum()),'down',int((dd<=-6).sum().sum()))
bh=big.sum(axis=1).groupby(big.index.hour).sum(); print(bh.to_dict())
tot=piv.sum(axis=1); print('total bikes by hour', tot.groupby(tot.index.hour).median().round().to_dict(), tot.min(), tot.max())
# share of stations empty at 5am-6am weekdays
ew=piv[(piv.index.weekday<5)]
emp=(ew==0).mean(axis=1); print('frac stations empty by hour weekday', emp.groupby(emp.index.hour).mean().round(3).to_dict())
