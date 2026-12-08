"""Walk-to-neighbor sensitivity check for the trip-replay simulator.

Same rules as rebalance.simulate, plus one: a rider who finds their station empty walks to the nearest
Cambridge station that has a bike, if it is within `radius_m` metres of walking (straight line x 1.3, the
project's detour factor), and rides from there. That pickup counts as a "walk", not a failed rental.
radius_m = 0 is the official simulator; the script asserts it reproduces the official results.

Run: python notes/2026-12-01-study-guide/walk_check_archive.py   (writes walk_check_archive.json next to this file)

Copy of walk_check.py on the current run (Sep-Oct snapshot archive, results/); walk_check.py stays on the
earlier November-log run (results_nov25/). Adds the real 3 a.m. inventory benchmark (reset-actual).
"""
import json, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import rebalance as rb

assert rb.ARCHIVE
inp = pickle.load(open(rb.INPUTS, "rb"))
st = inp["stations"]; docks = st.docks.to_numpy(); B = inp["total_bikes"]
lat, lon = st.lat.to_numpy(), st.lon.to_numpy()
walk_m = rb.travel_minutes(lat[:, None], lon[:, None], lat[None, :], lon[None, :], 60) * 1000  # 60 km/h -> minutes = km
order = np.argsort(walk_m, axis=1)

trips, days = inp["test_trips"], inp["test_days"]
idx = {n: i for i, n in enumerate(st.short_name)}
events = sorted([(s, 0, t, idx.get(o, -1)) for t, (o, s) in enumerate(zip(trips.start_station_id, trips.start.values))]
                + [(e, 1, t, idx.get(d, -1)) for t, (d, e) in enumerate(zip(trips.end_station_id, trips.end.values))])
weekend = np.array([rb.day_type(d) == "weekend" for d in days])


def simulate(policy, shifts, radius_m):
    sh = {"overnight": rb.OVERNIGHT, "midday": rb.MIDDAY}
    moments = sorted((np.datetime64(d + pd.Timedelta(hours=rb.DAY_START_HOUR + sh[n]["service_hour"])), d, n)
                     for d in days for n in shifts)
    inv = np.array(inp["start_inventory"]).copy(); cancelled = set(); k = 0; cur = None
    tally = {d: [0, 0, 0] for d in days}                       # failed rentals, failed returns, walks
    for t, kind, tid, s in events:
        while k < len(moments) and t >= moments[k][0]:
            _, cur, name = moments[k]; inv = np.array(policy(inv, cur, name)); k += 1
        if cur is None or s < 0:
            continue
        if kind == 0:
            if inv[s] > 0:
                inv[s] -= 1
                continue
            for o in order[s][1:]:
                if walk_m[s, o] > radius_m:
                    break
                if inv[o] > 0:
                    inv[o] -= 1; tally[cur][2] += 1
                    break
            else:
                o = None
            if o is None or walk_m[s, o] > radius_m:
                tally[cur][0] += 1; cancelled.add(tid)
        elif tid not in cancelled:
            if inv[s] < docks[s]:
                inv[s] += 1
            else:
                tally[cur][1] += 1
                for o in order[s]:
                    if inv[o] < docks[o]:
                        inv[o] += 1
                        break
    return pd.DataFrame.from_dict(tally, orient="index", columns=["failed_rentals", "failed_returns", "walks"])


def half_feasible(inv, day, shift):
    lv = docks * B / docks.sum(); out = np.floor(lv).astype(int)
    for i in np.argsort(-(lv - out))[:B - out.sum()]: out[i] += 1
    return out


ON, BOTH = ("overnight",), ("overnight", "midday")
POLICIES = {   # name: (policy, shifts, official results file or None)
    "Do nothing": (rb.make_policy(inp, "none"), ON, "none"),
    "Half full (951 bikes)": (rb.make_policy(inp, "reset", curve_kind="half"), ON, "reset-half"),
    "Half full, 830 bikes": (half_feasible, ON, None),
    "Rule of thumb": (rb.make_policy(inp, "reset", curve_kind="rule"), ON, "reset-rule"),
    "Today's 6 a.m. levels": (rb.make_policy(inp, "reset", curve_kind="lyft"), ON, "reset-lyft"),
    "Real 3 a.m. inventory": (rb.make_policy(inp, "reset", curve_kind="actual"), ON, "reset-actual"),
    "Robust targets": (rb.make_policy(inp, "reset", curve_kind="robust"), ON, "reset-robust"),
    "Deterministic targets": (rb.make_policy(inp, "reset", curve_kind="deterministic"), ON, "reset-deterministic"),
    "Stochastic targets": (rb.make_policy(inp, "reset", curve_kind="stochastic"), ON, "reset-stochastic"),
    "Stochastic + 10 a.m. shift": (rb.make_policy(inp, "reset", curve_kind="stochastic", shifts=BOTH), BOTH,
                                   "reset-stochastic-plus-midday"),
}
RADII = [0, 300, 500]

out = {"radii_m": RADII, "policies": {}, "paired_vs_stochastic": {}}
daily = {}
for name, (pol, shifts, official) in POLICIES.items():
    out["policies"][name] = {}
    for r in RADII:
        df = simulate(pol, shifts, r)
        if r == 0 and official:
            ref = pd.read_csv(rb.RESULTS / f"{official}.csv")
            assert (df.failed_rentals.values == ref.failed_rentals.values).all(), name
            assert (df.failed_returns.values == ref.failed_returns.values).all(), name
        tot = df.failed_rentals + df.failed_returns
        daily[name, r] = tot.to_numpy()
        out["policies"][name][r] = dict(per_day=round(tot.mean(), 1), failed_rentals=round(df.failed_rentals.mean(), 1),
                                        failed_returns=round(df.failed_returns.mean(), 1), walks=round(df.walks.mean(), 1),
                                        weekday=round(tot[~weekend].mean(), 1), weekend=round(tot[weekend].mean(), 1))
    print(name, {r: out["policies"][name][r]["per_day"] for r in RADII}, flush=True)

for r in RADII:
    ranking = sorted(POLICIES, key=lambda n: out["policies"][n][r]["per_day"])
    out.setdefault("ranking", {})[r] = ranking
    for name in POLICIES:
        if name == "Stochastic targets":
            continue
        d = daily["Stochastic targets", r] - daily[name, r]
        out["paired_vs_stochastic"].setdefault(name, {})[r] = dict(
            stochastic_wins=int((d < 0).sum()), weekday_wins=int((d[~weekend] < 0).sum()),
            weekend_wins=int((d[weekend] < 0).sum()), mean_diff=round(d.mean(), 1))

for r in RADII:
    for key, other in (("paired_midday_vs_today", "Today's 6 a.m. levels"), ("paired_midday_vs_real_3am", "Real 3 a.m. inventory")):
        d = daily["Stochastic + 10 a.m. shift", r] - daily[other, r]
        out.setdefault(key, {})[r] = dict(midday_wins=int((d < 0).sum()), mean_diff=round(d.mean(), 1))

json.dump(out, open(Path(__file__).with_name("walk_check_archive.json"), "w"), indent=1)
print("rankings identical:", out["ranking"][0] == out["ranking"][300] == out["ranking"][500])
