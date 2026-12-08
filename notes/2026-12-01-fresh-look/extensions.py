"""Two formulation changes, tested on the official split (fit Sep 1-Oct 17, replay Oct 18-31), unlimited trucks.

B  Overflow weight w: a failed return costs w >= 1 in the curves, because in the replay the turned-away bike
   takes a dock at a neighbour and can cause further failed returns there. Curves stay station-by-station.
C  Coordinated shifts: when a 10 a.m. shift follows, overnight targets minimise
   failures(3-10 a.m.) + alpha * failures(10 a.m. on), alpha in [0, 1]. alpha = 1 is the current model.

Each setting is scored on the training days too, so a setting can be chosen without looking at the test days.
Run: python notes/2026-12-01-fresh-look/extensions.py    (writes extensions.json; ~8 min)
"""
import json, pickle, sys
from pathlib import Path
import numpy as np
from scipy.linalg import expm

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import os; os.environ["BLUEBIKES_STATUS"] = "november"   # run on the November-log basis (results_nov25/)
import rebalance as rb

inp = pickle.load(open(rb.DATA / "model_inputs_nov25.pkl", "rb"))
st = inp["stations"]; docks = st.docks.to_numpy(); N = len(st)
trips = rb.load_trips(set(st.short_name))
train_days, test_days = inp["train_days"], inp["test_days"]
P, D = inp["pickups"], inp["dropoffs"]
weekend = np.array([rb.day_type(d) == "weekend" for d in train_days])
SHIFTS = {"overnight": rb.OVERNIGHT, "midday": rb.MIDDAY}
H = rb.MIDDAY["service_hour"]
log = lambda *a: print(*a, flush=True)


def curve(C, p, d, w=1.0, horizon=24):
    """rebalance.failure_curve with a weight w on failed returns and failures after `horizon` left out."""
    n = C + 1; F = np.zeros((25, n))
    for hour in reversed(range(horizon)):
        B = np.zeros((n + 1, n + 1)); i = np.arange(n)
        B[i[1:], i[1:] - 1] = p[hour]; B[i[:-1], i[:-1] + 1] = d[hour]
        B[i, i] = -B[:n, :n].sum(1)
        B[0, n] = p[hour]; B[C, n] += w * d[hour]
        E = expm(B); F[hour] = E[:n, n] + E[:n, :n] @ F[hour + 1]
    return F


def fitted(w=1.0, horizon=24):
    """{day type: stochastic curves}: one curve per training day, averaged."""
    per_day = [[curve(docks[i], P[d, i], D[d, i], w, horizon) for i in range(N)] for d in range(len(train_days))]
    return {kind: [np.mean([per_day[d][i] for d in np.flatnonzero(mask)], axis=0) for i in range(N)]
            for kind, mask in (("weekday", ~weekend), ("weekend", weekend))}


fi = dict(inp); fi["curves"] = dict(inp["curves"])
def register(name, by_kind):
    for kind, c in by_kind.items():
        fi["curves"][kind, name] = c


def score(policy):
    res = {}
    for label, dd in (("train", train_days), ("test", test_days)):
        r = rb.simulate(trips[trips.service_day.isin(dd)], st, inp["start_inventory"], policy, dd, SHIFTS)
        res[label] = round(float((r.failed_rentals + r.failed_returns).mean()), 1)
        res[label + "_returns"] = round(float(r.failed_returns.mean()), 1)
    return res


out = {"overflow_weight": {}, "coordinated": {}}
full = {1.0: fitted()}
assert np.allclose(full[1.0]["weekday"][5], inp["curves"]["weekday", "stochastic"][5]), "curve copy differs from rebalance.py"
for w in (1.0, 1.5, 2.0, 3.0):
    full.setdefault(w, fitted(w)); register(f"w{w}", full[w])
    pol = rb.make_policy(fi, "reset", curve_kind=f"w{w}")
    bikes = int(pol(inp["start_inventory"], test_days[1], "overnight").sum())
    out["overflow_weight"][w] = dict(score(pol), weekday_bikes_placed=bikes)
    log("overflow weight", w, out["overflow_weight"][w])
assert out["overflow_weight"][1.0]["test"] == 599.9

for w in (1.0, 2.0):
    window = fitted(w, horizon=H)
    for alpha in (0.0, 0.5, 1.0):
        name = f"w{w}-a{alpha}"
        register(name, {k: [(1 - alpha) * a + alpha * b for a, b in zip(window[k], full[w][k])] for k in window})
        first = rb.make_policy(fi, "reset", curve_kind=name, shifts=("overnight",))
        second = rb.make_policy(fi, "reset", curve_kind=f"w{w}", shifts=("midday",))
        pol = lambda inv, day, shift, a=first, b=second: a(inv, day, shift) if shift == "overnight" else b(inv, day, shift)
        out["coordinated"][name] = score(pol)
        log("coordinated", name, out["coordinated"][name])
assert out["coordinated"]["w1.0-a1.0"]["test"] == 484.5

pickle.dump({k: v for k, v in fi["curves"].items() if k[1].startswith("w")}, open(HERE / "extension_curves.pkl", "wb"))
json.dump(out, open(HERE / "extensions.json", "w"), indent=1)
