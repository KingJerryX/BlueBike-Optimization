"""Why does the network replay count more failures than the same trips counted station by station?
Replays the test days at the official stochastic targets with the two network rules switched on and off:
reroute = a bike turned away at a full station takes a dock at the nearest station with room;
cancel  = a failed rental removes that trip's later return.
Run: python notes/2026-12-01-fresh-look/network_effects.py"""
import pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import os; os.environ["BLUEBIKES_STATUS"] = "november"   # run on the November-log basis (results_nov25/)
import rebalance as rb

inp = pickle.load(open(rb.DATA / "model_inputs_nov25.pkl", "rb"))
st = inp["stations"]; docks = st.docks.to_numpy(); days = inp["test_days"]; trips = inp["test_trips"]
lat, lon = st.lat.to_numpy(), st.lon.to_numpy()
near = np.argsort(rb.travel_minutes(lat[:, None], lon[:, None], lat[None, :], lon[None, :], 1), axis=1)
idx = {n: i for i, n in enumerate(st.short_name)}
events = sorted([(s, 0, t, idx.get(o, -1)) for t, (o, s) in enumerate(zip(trips.start_station_id, trips.start.values))]
                + [(e, 1, t, idx.get(d, -1)) for t, (d, e) in enumerate(zip(trips.end_station_id, trips.end.values))])
policy = rb.make_policy(inp, "reset")
weekday = np.array([rb.day_type(d) != "weekend" for d in days])


def run(reroute, cancel):
    moments = [np.datetime64(d + pd.Timedelta(hours=rb.DAY_START_HOUR)) for d in days]
    inv = np.array(inp["start_inventory"]).copy(); gone = set(); k = 0; cur = None
    tally = np.zeros((len(days), 3))                    # failed rentals, failed returns at own station, at a neighbour
    for t, kind, tid, s in events:
        while k < len(moments) and t >= moments[k]:
            cur = k; inv = np.array(policy(inv, days[k], "overnight")); k += 1; pushed = set()
        if cur is None or s < 0:
            continue
        if kind == 0:
            if inv[s] > 0: inv[s] -= 1
            else:
                tally[cur, 0] += 1
                if cancel: gone.add(tid)
        elif tid not in gone:
            if inv[s] < docks[s]: inv[s] += 1
            else:
                tally[cur, 1] += 1
                if reroute:
                    for o in near[s]:
                        if inv[o] < docks[o]:
                            inv[o] += 1; break
    return tally[weekday].mean(0)


for reroute, cancel in ((True, True), (False, True), (True, False), (False, False)):
    r = run(reroute, cancel)
    print(f"reroute={reroute!s:5} cancel={cancel!s:5} weekday failures {r[:2].sum():6.1f}  (rentals {r[0]:5.1f}, returns {r[1]:5.1f})")
