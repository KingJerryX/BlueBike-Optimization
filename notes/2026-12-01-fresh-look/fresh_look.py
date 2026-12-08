"""Fresh-look tests of the demand model and the evaluation, 2026-12-01.

Stage 1  sample-path failure curves: replay each training day's real pickup/drop-off sequence at one station
         from every start level (no Poisson model), average over days. Same shape as rebalance.failure_curve.
Stage 2  official split (train Sep 1-Oct 17, test Oct 18-31): targets from sample-path curves vs the official ones,
         and how well each curve set predicts the replayed failures.
Stage 3  4-fold blocked cross-validation over all 61 days, so every policy is judged on 61 held-out days, not 14.
Stage 4  when should the second shift run? (unlimited trucks, second reset at each service hour)

Run: python notes/2026-12-01-fresh-look/fresh_look.py     (writes fresh_look.json next to this file; ~10 min)
"""
import json, pickle, sys, time
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
import os; os.environ["BLUEBIKES_STATUS"] = "november"   # run on the November-log basis (results_nov25/)
import rebalance as rb

inp = pickle.load(open(rb.DATA / "model_inputs_nov25.pkl", "rb"))
st = inp["stations"]; docks = st.docks.to_numpy(); N = len(st)
trips = rb.load_trips(set(st.short_name))
days = sorted(trips.service_day.unique())
assert days[:47] == inp["train_days"] and days[47:] == inp["test_days"], "split changed"
weekend = np.array([rb.day_type(d) == "weekend" for d in days])
SHIFTS = {"overnight": rb.OVERNIGHT, "midday": rb.MIDDAY}
out = {}
log = lambda *a: print(*a, flush=True)


# ---------------------------------------------------------------- stage 1: sample-path curves
def sample_path_curves():
    cache = HERE / "sample_path_curves.pkl"
    if cache.exists():
        return pickle.load(open(cache, "rb"))
    idx = {n: i for i, n in enumerate(st.short_name)}
    ev = pd.concat([pd.DataFrame(dict(s=trips.start_station_id.map(idx), t=trips.start, k=0)),
                    pd.DataFrame(dict(s=trips.end_station_id.map(idx), t=trips.end, k=1))]).dropna(subset=["s"])
    ev["d"] = (ev.t - pd.Timedelta(hours=rb.DAY_START_HOUR)).dt.normalize().map({d: i for i, d in enumerate(days)})
    ev = ev.dropna(subset=["d"]).sort_values(["d", "s", "t", "k"])
    ev["h"] = (ev.t.dt.hour - rb.DAY_START_HOUR) % 24
    curves = [[np.zeros((25, c + 1)) for c in docks] for _ in days]
    for (d, s), g in ev.groupby(["d", "s"], sort=False):
        C = docks[int(s)]; F = curves[int(d)][int(s)]
        hours, kinds = g.h.to_numpy(), g.k.to_numpy()
        for h in reversed(range(24)):
            inv, fails = np.arange(C + 1), np.zeros(C + 1)
            for k in kinds[np.searchsorted(hours, h):np.searchsorted(hours, h + 1)]:
                if k == 0:
                    fails += inv == 0; inv = np.maximum(inv - 1, 0)
                else:
                    fails += inv == C; inv = np.minimum(inv + 1, C)
            F[h] = fails + F[h + 1][inv]
    pickle.dump(curves, open(cache, "wb"))
    return curves


def poisson_day_curves(P, D):
    cache = HERE / "poisson_day_curves.pkl"
    if cache.exists():
        return pickle.load(open(cache, "rb"))
    curves = [rb.failure_curves(st, P[d], D[d]) for d in range(len(days))]
    pickle.dump(curves, open(cache, "wb"))
    return curves


t0 = time.time()
SP = sample_path_curves(); log("sample-path curves", round(time.time() - t0), "s")
P, D = rb.hourly_counts(trips, st, days)
t0 = time.time()
PO = poisson_day_curves(P, D); log("poisson per-day curves", round(time.time() - t0), "s")
mean_curves = lambda per_day, mask: [np.mean([per_day[d][i] for d in np.flatnonzero(mask)], axis=0) for i in range(N)]


def fold_inputs(train):
    """inputs dict for make_policy, with every curve set fitted on the `train` day mask only."""
    fi = dict(inp); fi["curves"] = {}
    fi["pickups"], fi["dropoffs"], fi["train_days"] = P[train], D[train], [d for d, m in zip(days, train) if m]
    for kind, km in (("weekday", ~weekend), ("weekend", weekend)):
        fi["curves"][kind, "deterministic"] = rb.failure_curves(st, P[train & km].mean(0), D[train & km].mean(0))
        fi["curves"][kind, "stochastic"] = mean_curves(PO, train & km)
        fi["curves"][kind, "sample-path"] = mean_curves(SP, train & km)
    return fi


POLICIES = {   # name: make_policy kwargs
    "Do nothing": dict(method="none"),
    "Half full": dict(method="reset", curve_kind="half"),
    "Rule of thumb": dict(method="reset", curve_kind="rule"),
    "Today's 6 a.m. levels": dict(method="reset", curve_kind="lyft"),
    "Deterministic (mean-rate Poisson)": dict(method="reset", curve_kind="deterministic"),
    "Stochastic (per-day Poisson)": dict(method="reset", curve_kind="stochastic"),
    "Sample-path (no Poisson)": dict(method="reset", curve_kind="sample-path"),
    "Stochastic + 10 a.m.": dict(method="reset", curve_kind="stochastic", shifts=("overnight", "midday")),
    "Sample-path + 10 a.m.": dict(method="reset", curve_kind="sample-path", shifts=("overnight", "midday")),
}


def replay(fi, test, kwargs, shifts=SHIFTS):
    test_days = [d for d, m in zip(days, test) if m]
    r = rb.simulate(trips[trips.service_day.isin(test_days)], st, inp["start_inventory"], rb.make_policy(fi, **kwargs),
                    test_days, shifts)
    return (r.failed_rentals + r.failed_returns).to_numpy()


# ---------------------------------------------------------------- stage 2: official split
train = np.arange(len(days)) < 47; test = ~train
fi = fold_inputs(train)
official = {}
for name, kw in POLICIES.items():
    official[name] = replay(fi, test, kw)
    log("official split |", name, round(official[name].mean(), 1))
assert round(official["Stochastic (per-day Poisson)"].mean(), 1) == 599.9 and round(official["Do nothing"].mean(), 1) == 831.6
out["official_split"] = {n: dict(per_day=round(v.mean(), 1), weekday=round(v[~weekend[test]].mean(), 1),
                                 weekend=round(v[weekend[test]].mean(), 1)) for n, v in official.items()}

# calibration: failures each curve set predicts for a weekday at given 3 a.m. levels, vs the weekday replay
out["calibration_weekday"] = {}
first_test_weekday = days[int(np.flatnonzero(test & ~weekend)[0])]
for label in ("Today's 6 a.m. levels", "Stochastic (per-day Poisson)", "Sample-path (no Poisson)"):
    levels = rb.make_policy(fi, **POLICIES[label])(inp["start_inventory"], first_test_weekday, "overnight")
    pred = {k: round(float(sum(fi["curves"]["weekday", k][i][0][levels[i]] for i in range(N))), 1)
            for k in ("deterministic", "stochastic", "sample-path")}
    heldout = round(float(np.mean([sum(SP[d][i][0][levels[i]] for i in range(N)) for d in np.flatnonzero(test & ~weekend)])), 1)
    out["calibration_weekday"][label] = dict(predicted=pred, station_by_station_on_test_days=heldout,
                                             replay=out["official_split"][label]["weekday"])
log(json.dumps(out["calibration_weekday"], indent=1))

# ---------------------------------------------------------------- stage 3: blocked 4-fold cross-validation
cv = {n: np.zeros(len(days)) for n in POLICIES}
for block in np.array_split(np.arange(len(days)), 4):
    test = np.zeros(len(days), bool); test[block] = True
    fi_cv = fold_inputs(~test)
    for name, kw in POLICIES.items():
        cv[name][block] = replay(fi_cv, test, kw)
    log("fold", days[block[0]].date(), "-", days[block[-1]].date(), {n: round(cv[n][block].mean()) for n in POLICIES})
out["cross_validation"] = {n: dict(per_day=round(v.mean(), 1), weekday=round(v[~weekend].mean(), 1),
                                   weekend=round(v[weekend].mean(), 1), sem=round(v.std(ddof=1) / np.sqrt(len(v)), 1))
                           for n, v in cv.items()}
pairs = [("Sample-path (no Poisson)", "Stochastic (per-day Poisson)"), ("Sample-path (no Poisson)", "Today's 6 a.m. levels"),
         ("Stochastic (per-day Poisson)", "Today's 6 a.m. levels"), ("Stochastic (per-day Poisson)", "Deterministic (mean-rate Poisson)"),
         ("Sample-path (no Poisson)", "Rule of thumb"), ("Sample-path (no Poisson)", "Do nothing"),
         ("Sample-path + 10 a.m.", "Stochastic + 10 a.m."), ("Sample-path + 10 a.m.", "Today's 6 a.m. levels")]
out["cross_validation_paired"] = {}
for a, b in pairs:
    d = cv[a] - cv[b]
    half = 1.96 * d.std(ddof=1) / np.sqrt(len(d))
    out["cross_validation_paired"][f"{a} vs {b}"] = dict(
        a_wins=int((d < 0).sum()), b_wins=int((d > 0).sum()), mean_diff=round(d.mean(), 1),
        ci95=[round(d.mean() - half, 1), round(d.mean() + half, 1)],
        weekday_diff=round(d[~weekend].mean(), 1), weekend_diff=round(d[weekend].mean(), 1))
log(json.dumps(out["cross_validation"], indent=1)); log(json.dumps(out["cross_validation_paired"], indent=1))
pickle.dump(cv, open(HERE / "cv_daily.pkl", "wb"))

# ---------------------------------------------------------------- stage 4: timing of the second shift (official split)
train = np.arange(len(days)) < 47; test = ~train
out["second_shift_hour"] = {}
for hour in range(2, 17):
    rb.MIDDAY = dict(rb.MIDDAY, service_hour=hour)
    row = {}
    for kind in ("stochastic", "sample-path"):
        v = replay(fi, test, dict(method="reset", curve_kind=kind, shifts=("overnight", "midday")),
                   {"overnight": rb.OVERNIGHT, "midday": rb.MIDDAY})
        row[kind] = round(v.mean(), 1)
    out["second_shift_hour"][f"{(hour + 3) % 24}:00"] = row
    log("second shift at", (hour + 3) % 24, row)

json.dump(out, open(HERE / "fresh_look.json", "w"), indent=1)
