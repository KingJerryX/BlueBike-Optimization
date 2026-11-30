from pathlib import Path
REPO = Path(__file__).resolve().parents[3]  # repo root
import pandas as pd, numpy as np, glob, os
R=str(REPO / "results") + "/"
def tot(n): d=pd.read_csv(R+n+'.csv'); return (d.failed_rentals+d.failed_returns)
F={os.path.basename(f)[:-4]:tot(os.path.basename(f)[:-4]) for f in glob.glob(R+'*.csv') if not f.endswith('-solver.csv')}
m={k:v.mean() for k,v in F.items()}
for k in ['none','reset-stochastic','reset-lyft','mip-1','mip-1-plus-midday','mip-4','mip-2-plus-midday','mip-2','mip-3','reset-half']: print(k, round(m[k],2))
print('1-trk marg per h', (m['none']-m['mip-1'])/6, 'with mid',(m['none']-m['mip-1-plus-midday'])/9, 'two+mid',(m['none']-m['mip-2-plus-midday'])/18)
print('2nd overnight per added h',(m['mip-1']-m['mip-2'])/6, 'midday added per h',(m['mip-1']-m['mip-1-plus-midday'])/3, '2trk midday added', (m['mip-2']-m['mip-2-plus-midday'])/3)
print('4 trucks',(m['none']-m['mip-4'])/24,'3',(m['none']-m['mip-3'])/18,'2',(m['none']-m['mip-2'])/12)
print('3rd per added h',(m['mip-2']-m['mip-3'])/6,'4th',(m['mip-3']-m['mip-4'])/6)
# pct
print('stoch vs none',1-m['reset-stochastic']/m['none'],'vs lyft',1-m['reset-stochastic']/m['reset-lyft'], 'lyft vs none',1-m['reset-lyft']/m['none'])
print('plusmid vs lyft', 1-m['reset-stochastic-plus-midday']/m['reset-lyft'], 'mip2mid vs lyft',1-m['mip-2-plus-midday']/m['reset-lyft'], 'mip1mid vs lyft',1-m['mip-1-plus-midday']/m['reset-lyft'],'mip4 vs lyft',1-m['mip-4']/m['reset-lyft'])
print('mip2 mid vs none',1-m['mip-2-plus-midday']/m['none'])
# paired daily
def paired(a,b):
    d=F[a]-F[b]; return f"{a} - {b}: mean {d.mean():.1f}, wins(b better) {int((d>0).sum())}/14, sd {d.std():.1f}, t {d.mean()/(d.std()/np.sqrt(14)):.2f}"
for a,b in [('reset-lyft','reset-stochastic'),('none','reset-stochastic'),('reset-half','reset-stochastic'),('reset-deterministic','reset-stochastic'),('greedy-1','mip-1'),('greedy-2-plus-midday','mip-2-plus-midday'),('mip-4','mip-1-plus-midday'),('reset-lyft','reset-stochastic-plus-midday'),('reset-lyft','mip-2-plus-midday'),('reset-robust','reset-stochastic'),('mip-2','mip-2-plus-midday')]:
    print(paired(a,b))
# weekday vs weekend split
d=pd.read_csv(R+'none.csv'); days=pd.to_datetime(d.service_day); we=(days.dt.weekday>=5).values
for k in ['none','reset-lyft','reset-stochastic','reset-half','mip-2-plus-midday']:
    print(k,'weekday',round(F[k][~we].mean()),'weekend',round(F[k][we].mean()))
print(days.dt.strftime('%a %m-%d').tolist())
# solver
for f in sorted(glob.glob(R+'*-solver.csv')):
    s=pd.read_csv(f); n=os.path.basename(f)[:-11]
    print(n,len(s),'opt%',round(100*s.optimal.mean(),1),'avg sec',round(s.seconds.mean(),1),'median gap',round(s.gap.median(),4),'mean gap',round(s.gap.mean(),4),'gap<=0.01 %',round(100*(s.gap<=0.0101).mean(),1), 'nulls',s.gap.isna().sum())
