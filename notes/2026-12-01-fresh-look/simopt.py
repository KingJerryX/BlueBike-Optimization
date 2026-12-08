"""Network-aware start levels by simulation optimisation (sample-average approximation on real days).

Choose 3 a.m. levels s (one vector for weekdays, one for weekends) to minimise the failures the NETWORK replay
counts on the training days, where a bike turned away at a full station takes a dock at a neighbour.
The station-by-station curves cannot see that rule. Search: start from the official stochastic targets, try
+1 / -1 bike at every station (sum of levels <= fleet), keep the improving moves, repeat.

Run: python notes/2026-12-01-fresh-look/simopt.py [official|cv]   (writes simopt_<mode>.json)
"""
import json, pickle, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import os; os.environ["BLUEBIKES_STATUS"] = "november"   # run on the November-log basis (results_nov25/)
import rebalance as rb

MIN_GAIN = 0.25      # failures per training day a move must save to be kept (guards against fitting noise)
ROUNDS = 25
G = {}               # per-process data


def load():
    if G:
        return G
    inp = pickle.load(open(rb.DATA / "model_inputs_nov25.pkl", "rb"))
    st = inp["stations"]; lat, lon = st.lat.to_numpy(), st.lon.to_numpy()
    cache = HERE / "events_by_day.pkl"
    if not cache.exists():
        trips = rb.load_trips(set(st.short_name)).reset_index(drop=True)
        days = sorted(trips.service_day.unique()); idx = {n: i for i, n in enumerate(st.short_name)}
        ev = pd.concat([pd.DataFrame(dict(s=trips.start_station_id.map(idx), t=trips.start, k=0, tid=trips.index)),
                        pd.DataFrame(dict(s=trips.end_station_id.map(idx), t=trips.end, k=1, tid=trips.index))]).dropna(subset=["s"])
        ev["d"] = (ev.t - pd.Timedelta(hours=rb.DAY_START_HOUR)).dt.normalize().map({d: i for i, d in enumerate(days)})
        ev = ev.dropna(subset=["d"]).sort_values(["d", "t", "k", "tid"])
        by_day = []
        for _, g in ev.groupby("d", sort=True):
            local = pd.factorize(g.tid)[0]
            by_day.append((g.k.tolist(), g.s.astype(int).tolist(), local.tolist(), int(local.max()) + 1))
        pickle.dump((days, by_day), open(cache, "wb"))
    days, by_day = pickle.load(open(cache, "rb"))
    near = np.argsort(rb.travel_minutes(lat[:, None], lon[:, None], lat[None, :], lon[None, :], 1), axis=1)
    G.update(inp=inp, st=st, docks=st.docks.tolist(), near=[row[1:].tolist() for row in near], days=days, by_day=by_day)
    return G


def failures(levels, day_ids):
    """Network replay of whole days, each started at `levels`. Same rules as rebalance.simulate."""
    g = load(); docks, near = g["docks"], g["near"]; total = 0
    for d in day_ids:
        K, S, T, n = g["by_day"][d]
        inv = list(levels); gone = bytearray(n)
        for k, s, t in zip(K, S, T):
            if k == 0:
                if inv[s] > 0: inv[s] -= 1
                else: total += 1; gone[t] = 1
            elif not gone[t]:
                if inv[s] < docks[s]: inv[s] += 1
                else:
                    total += 1
                    for o in near[s]:
                        if inv[o] < docks[o]:
                            inv[o] += 1; break
    return total


def try_move(args):
    levels, i, step, day_ids = args
    moved = list(levels); moved[i] += step
    return failures(moved, day_ids), i, step


def search(start, day_ids, fleet, pool, label):
    g = load(); docks = g["docks"]; levels = list(map(int, start))
    best = failures(levels, day_ids); first = best; need = MIN_GAIN * len(day_ids)
    for rnd in range(ROUNDS):
        room = fleet - sum(levels)
        moves = [(levels, i, step, day_ids) for i in range(len(levels)) for step in (-1, 1)
                 if 0 <= levels[i] + step <= docks[i] and (step < 0 or room > 0)]
        scored = sorted(pool.map(try_move, moves, chunksize=8))
        trial, used = list(levels), set()
        for value, i, step in scored:           # take every clearly improving move on stations that are not neighbours
            if best - value < need:
                break
            if i in used or (step > 0 and fleet - sum(trial) <= 0):
                continue
            trial[i] += step; used.update([i] + g["near"][i][:4])
        if trial == levels:
            break
        value = failures(trial, day_ids)
        if value >= best:                       # combined step did not help: take only the single best move
            value, i, step = scored[0]; trial = list(levels); trial[i] += step
        levels, best = trial, value
        print(f"{label} round {rnd + 1}: {best / len(day_ids):.1f} failures/day on the fitting days, {sum(levels)} bikes", flush=True)
    return levels, first / len(day_ids), best / len(day_ids)


def fit_and_score(train_ids, test_ids, pool, label):
    g = load(); inp, days = g["inp"], g["days"]; P, D = g["counts"]
    weekend = np.array([rb.day_type(d) == "weekend" for d in days]); N = len(g["docks"])
    PO = pickle.load(open(HERE / "poisson_day_curves.pkl", "rb"))
    levels, info = {}, {}
    for kind, mask in (("weekday", ~weekend), ("weekend", weekend)):
        ids = [d for d in train_ids if mask[d]]
        curves = [np.mean([PO[d][i][0] for d in ids], axis=0) for i in range(N)]
        start = rb.solve_targets(curves, inp["total_bikes"])[0]
        levels[kind], before, after = search(start, ids, inp["total_bikes"], pool, f"{label} {kind}")
        info[kind] = dict(fit_before=round(before, 1), fit_after=round(after, 1), bikes_before=int(start.sum()),
                          bikes_after=int(sum(levels[kind])), stations_changed=int((np.array(levels[kind]) != start).sum()))
        levels[kind + "-start"] = start
    test_days = [days[d] for d in test_ids]
    trips = g["trips"][g["trips"].service_day.isin(test_days)]
    shifts = {"overnight": rb.OVERNIGHT}
    score = lambda suffix: (lambda r: (r.failed_rentals + r.failed_returns).to_numpy())(rb.simulate(
        trips, g["st"], inp["start_inventory"], lambda inv, day, shift: np.array(levels[rb.day_type(day) + suffix]), test_days, shifts))
    return score("-start"), score(""), info, {k: list(map(int, v)) for k, v in levels.items()}


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "official"
    g = load()
    g["trips"] = rb.load_trips(set(g["st"].short_name)); g["counts"] = rb.hourly_counts(g["trips"], g["st"], g["days"])
    n = len(g["days"]); out = {}
    with ProcessPoolExecutor(12, initializer=load) as pool:
        folds = [(list(range(47)), list(range(47, n)))] if mode == "official" else \
                [([d for d in range(n) if d not in set(b)], list(b)) for b in np.array_split(np.arange(n), 4)]
        base, tuned = np.zeros(n), np.zeros(n)
        for f, (train_ids, test_ids) in enumerate(folds):
            b, t, info, levels = fit_and_score(train_ids, test_ids, pool, f"fold {f + 1}")
            base[test_ids], tuned[test_ids] = b, t
            out[f"fold {f + 1}"] = dict(info, test_curves=round(b.mean(), 1), test_network_aware=round(t.mean(), 1), levels=levels)
            print(f"fold {f + 1}: held-out failures/day {b.mean():.1f} (curves) -> {t.mean():.1f} (network-aware)", flush=True)
    held = np.concatenate([ids for _, ids in folds]); d = tuned[held] - base[held]
    half = 1.96 * d.std(ddof=1) / np.sqrt(len(d))
    out["summary"] = dict(days=len(held), curves=round(base[held].mean(), 1), network_aware=round(tuned[held].mean(), 1),
                          days_better=int((d < 0).sum()), days_worse=int((d > 0).sum()), mean_diff=round(d.mean(), 1),
                          ci95=[round(d.mean() - half, 1), round(d.mean() + half, 1)])
    print(json.dumps(out["summary"]))
    json.dump(out, open(HERE / f"simopt_{mode}.json", "w"), indent=1)
