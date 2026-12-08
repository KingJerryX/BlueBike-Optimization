"""Every number the report and the study guide quote, recomputed on the current run (results/, Sep-Oct snapshot
archive). Reads the official files only; runs no experiment. The earlier run (results_nov25/) is printed beside it.

Run: python notes/2026-12-02-doc-update/doc_numbers.py   (writes doc_numbers.json next to this file)
"""
import json, pickle, sys
from math import comb
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import rebalance as rb

assert rb.ARCHIVE, "run without BLUEBIKES_STATUS=november"
inp = pickle.load(open(rb.INPUTS, "rb"))
st = inp["stations"]; docks = st.docks.to_numpy(); B = inp["total_bikes"]; N = len(st)
OUT = {}


def load(name, folder="results"):
    path = ROOT / folder / f"{name}.csv"
    return pd.read_csv(path) if path.exists() else None


names = sorted(p.stem for p in (ROOT / "results").glob("*.csv") if not p.stem.endswith("-solver"))
days = pd.to_datetime(load("none").service_day); wkend = (days.dt.weekday >= 5).to_numpy()
daily = {n: (load(n).failed_rentals + load(n).failed_returns).to_numpy() for n in names}
base = daily["none"].mean()
res = {}
for n in names:
    d = load(n); tot = daily[n]; old = load(n, "results_nov25")
    res[n] = dict(per_day=round(tot.mean(), 1), total=int(tot.sum()), failed_rentals=round(d.failed_rentals.mean(), 1),
                  failed_returns=round(d.failed_returns.mean(), 1),
                  attempt_rate_pct=round(100 * tot.sum() / (d.rentals.sum() + d.returns.sum()), 2),
                  weekday=round(tot[~wkend].mean(), 1), weekend=round(tot[wkend].mean(), 1),
                  bikes_moved=round(d.bikes_moved.mean(), 1), vs_none_pct=round(100 * (tot.mean() / base - 1), 1),
                  old_per_day=None if old is None else round((old.failed_rentals + old.failed_returns).mean(), 1),
                  old_bikes_moved=None if old is None else round(old.bikes_moved.mean(), 1))
OUT["results"] = res
OUT["daily_range_all_reset_policies"] = [int(min(daily[n].min() for n in names if n.startswith(("reset", "none")))),
                                         int(max(daily[n].max() for n in names if n.startswith(("reset", "none"))))]


def paired(a, b):
    """b against a: negative mean_diff = b has fewer failures."""
    d = daily[b] - daily[a]; wins = int((d < 0).sum()); n = len(d)
    k = max(wins, int((d > 0).sum()))
    return dict(days_b_better=wins, days_a_better=int((d > 0).sum()), weekday_b_better=int((d[~wkend] < 0).sum()),
                weekend_b_better=int((d[wkend] < 0).sum()), mean_diff=round(d.mean(), 1),
                weekday_diff=round(d[~wkend].mean(), 1), weekend_diff=round(d[wkend].mean(), 1),
                paired_t=round(d.mean() / (d.std(ddof=1) / np.sqrt(n)), 2),
                sign_test_p=round(min(1, 2 * sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n), 4))


OUT["paired"] = {f"{a} -> {b}": paired(a, b) for a, b in [
    ("none", "reset-stochastic"), ("reset-rule", "reset-stochastic"), ("reset-deterministic", "reset-stochastic"),
    ("reset-lyft", "reset-stochastic"), ("reset-actual", "reset-stochastic"), ("reset-robust", "reset-stochastic"),
    ("reset-half", "reset-stochastic"), ("reset-half", "none"), ("reset-stochastic", "reset-stochastic-corrected"),
    ("reset-lyft", "reset-stochastic-plus-midday"), ("reset-actual", "reset-stochastic-plus-midday"),
    ("reset-actual", "mip-2-plus-midday"), ("reset-actual", "mip-1-plus-midday"), ("reset-actual", "mip-2"),
    ("reset-lyft", "mip-2-plus-midday"), ("reset-lyft", "reset-actual"), ("none", "reset-actual"),
    ("mip-4", "mip-1-plus-midday"), ("greedy-1", "mip-1"), ("greedy-2-plus-midday", "mip-2-plus-midday"),
    ("mip-2", "mip-2-plus-midday"), ("reset-stochastic", "reset-stochastic-plus-midday")]}

# ---------------------------------------------------------------- trucks
m = {n: daily[n].mean() for n in names}
hours = {"mip-1": 6, "mip-2": 12, "mip-3": 18, "mip-4": 24, "mip-1-plus-midday": 9, "mip-2-plus-midday": 18}
OUT["truck_table"] = {n: dict(truck_hours=h, bikes_moved=res[n]["bikes_moved"], per_day=res[n]["per_day"],
                              avoided_per_truck_hour=round((base - m[n]) / h, 1)) for n, h in hours.items()}
OUT["truck_marginals"] = dict(
    second_overnight_per_added_hour=round((m["mip-1"] - m["mip-2"]) / 6, 1),
    third_overnight_per_added_hour=round((m["mip-2"] - m["mip-3"]) / 6, 1),
    fourth_overnight_per_added_hour=round((m["mip-3"] - m["mip-4"]) / 6, 1),
    midday_added_to_one_truck_per_hour=round((m["mip-1"] - m["mip-1-plus-midday"]) / 3, 1),
    midday_added_to_two_trucks_per_hour=round((m["mip-2"] - m["mip-2-plus-midday"]) / 6, 1),
    mip_vs_greedy_pct={k: round(100 * (1 - m[a] / m[b]), 1) for k, a, b in [
        ("1", "mip-1", "greedy-1"), ("2", "mip-2", "greedy-2"), ("3", "mip-3", "greedy-3"), ("4", "mip-4", "greedy-4"),
        ("2+midday", "mip-2-plus-midday", "greedy-2-plus-midday")]})

solver = {}
for p in sorted((ROOT / "results").glob("*-solver.csv")):
    s = pd.read_csv(p); n = p.stem[:-7]
    k = int(n.split("-")[1]); both = "plus-midday" in n
    s["shift"] = np.where((np.arange(len(s)) % (2 * k) < k) | (not both), "overnight", "midday")   # per day: k overnight, then k midday
    solver[n] = {sh: dict(solves=len(g), proven_optimal=int(g.optimal.sum()), within_1pct=int((g.gap <= 0.0101).sum()),
                          no_plan=int(g.gap.isna().sum()), mean_seconds=round(g.seconds.mean(), 1),
                          median_gap_pct=round(100 * g.gap.median(), 1)) for sh, g in list(s.groupby("shift")) + [("all", s)]}
OUT["solver"] = solver

# ---------------------------------------------------------------- inputs
train = inp["train_days"]; wk = np.array([rb.day_type(d) == "weekday" for d in train])
P, D = inp["pickups"], inp["dropoffs"]
raw_cols = ["started_at", "ended_at", "start_station_id", "end_station_id"]
trips_all = pd.concat([pd.read_csv(rb.DATA / "trips" / "202609-bluebikes-tripdata.csv", usecols=raw_cols),
                       pd.read_csv(rb.DATA / "trips" / "202610-bluebikes-tripdata.zip", usecols=raw_cols)], ignore_index=True)
cam = set(st.short_name)
trips_all = trips_all[trips_all.start_station_id.isin(cam) | trips_all.end_station_id.isin(cam)]
trips = rb.load_trips(cam)                               # the model's trips: service day >= Sep 11
tt = inp["test_trips"]
hr = P.sum((0, 1))
OUT["inputs"] = dict(
    stations=N, docks=int(docks.sum()), binaries=int(docks.sum() + N), bikes=B, bikes_80pct=int(B * 0.8), bikes_120pct=int(B * 1.2),
    half_full_bikes=int((docks // 2).sum()), six_am_levels_sum=int(inp["lyft_morning"].sum()),
    start_inventory_oct18=int(inp["start_inventory"].sum()), night_median_sum=int(inp["night_median"].sum()),
    actual_3am_totals=[int(v.sum()) for v in inp["actual_3am"].values()],
    train_days=len(train), train_weekdays=int(wk.sum()), train_weekend=int((~wk).sum()), first_train=str(train[0].date()),
    last_train=str(train[-1].date()), test_days=len(inp["test_days"]), test_weekdays=int((~wkend).sum()), test_weekend=int(wkend.sum()),
    cambridge_trips_sep1_oct31=len(trips_all), cambridge_trips_model=len(trips), train_trips=len(trips) - len(tt), test_trips=len(tt),
    rentals_per_day_train=round(P.sum((1, 2)).mean()), weekday_rentals=round(P[wk].sum((1, 2)).mean()),
    weekend_rentals=round(P[~wk].sum((1, 2)).mean()),
    rentals_per_day_all_model_days=round(trips.start_station_id.isin(cam).sum() / trips.service_day.nunique()),
    day_pickups_min_max=[int(P.sum((1, 2)).min()), int(P.sum((1, 2)).max())],
    share_pickups_2_to_4am_pct=round(100 * (hr[23] + hr[0]) / hr.sum(), 2))

pf, df_ = inp["pickup_factor"], inp["dropoff_factor"]; wpf, wdf = inp["weekend_factors"]
pct = lambda f, x: round(100 * ((f * x).sum() / x.sum() - 1), 1)
OUT["correction"] = dict(weekday_pickup_pct=pct(pf, P[wk].mean(0)), weekday_dropoff_pct=pct(df_, D[wk].mean(0)),
                         weekend_pickup_pct=pct(wpf, P[~wk].mean(0)), weekend_dropoff_pct=pct(wdf, D[~wk].mean(0)),
                         capped_pickup_cells=int((pf >= 2).sum()), capped_dropoff_cells=int((df_ >= 2).sum()), cells=int(pf.size))

tg = {k: rb.solve_targets(rb.at_hour(inp["curves"]["weekday", k], 0), B)[0] for k in ("deterministic", "stochastic", "robust")}
tgt = tg["stochastic"]; ly = inp["lyft_morning"]
net = (D[wk].mean(0) - P[wk].mean(0))[:, 4:7].sum(1)
arr, dep = np.argsort(-net)[:10], np.argsort(net)[:10]
fill = lambda lv, idx: round(100 * float((lv[idx] / docks[idx]).mean()))
act = np.array(list(inp["actual_3am"].values())); act_wk = act[~wkend]
OUT["targets"] = dict(
    sum=int(tgt.sum()), bikes_to_move_from_6am_levels=int(np.clip(tgt - ly, 0, None).sum()),
    bikes_removed_from_6am_levels=int(np.clip(ly - tgt, 0, None).sum()), stations_differ_3plus=int((np.abs(tgt - ly) >= 3).sum()),
    top10_arrivals_fill_pct=dict(targets=fill(tgt, arr), six_am=fill(ly, arr), real_3am_weekdays=fill(act_wk.mean(0), arr)),
    top10_departures_fill_pct=dict(targets=fill(tgt, dep), six_am=fill(ly, dep), real_3am_weekdays=fill(act_wk.mean(0), dep)),
    mean_bikes_differ_from_real_3am_weekdays=round(float(np.abs(tgt[None, :] - act_wk).sum(1).mean() / 2)),
    weekday_curve_objective={k: round(float(sum(inp["curves"]["weekday", k][i][0][tg[k][i]] for i in range(N))), 1) for k in tg})
i_ames = int(np.flatnonzero(st.short_name.to_numpy() == "M32037")[0])
t0 = pd.to_datetime(trips_all.started_at, format="mixed"); t1 = pd.to_datetime(trips_all.ended_at, format="mixed")
OUT["ames"] = dict(name=st.name.iloc[i_ames], docks=int(docks[i_ames]), net_7_10am_weekday=round(float(net[i_ames]), 1),
                   october_net_in=int(((t1.dt.month == 10) & (trips_all.end_station_id == "M32037")).sum()
                                      - ((t0.dt.month == 10) & (trips_all.start_station_id == "M32037")).sum()),
                   target=int(tgt[i_ames]), half=int(docks[i_ames] // 2))

# ---------------------------------------------------------------- snapshots (training period only, as the model uses them)
logs = rb.load_status_logs(); logs = logs[logs.local_time < rb.TEST_START + pd.Timedelta(hours=rb.DAY_START_HOUR)].copy()
logs["svc"] = (logs.local_time - pd.Timedelta(hours=rb.DAY_START_HOUR)).dt.normalize()
logs["weekend"] = logs.svc.dt.weekday >= 5; logs["hour"] = logs.local_time.dt.hour
share = lambda g: {k: round(100 * float(v), 1) for k, v in g[["was_empty", "was_full"]].mean().items()}
wkl, wel = logs[~logs.weekend], logs[logs.weekend]
by_hour = wkl.groupby("hour")[["was_empty", "was_full"]].mean().mul(100).round(1)
piv = logs.pivot_table(index="local_time", columns="short_name", values="num_bikes_available")
night = piv[piv.index.hour == rb.DAY_START_HOUR].sum(axis=1, min_count=95)
night_by_day = night.groupby(night.index.normalize()).median()
OUT["snapshots_train"] = dict(
    first=str(logs.local_time.min()), last=str(logs.local_time.max()), snapshots=int(logs.local_time.nunique()), rows=len(logs),
    service_days=int(logs.svc.nunique()), weekdays=int(wkl.svc.nunique()), weekend_days=int(wel.svc.nunique()),
    weekday_pct=share(wkl), weekend_pct=share(wel),
    weekday_empty_by_clock_hour=by_hour.was_empty.tolist(), weekday_full_by_clock_hour=by_hour.was_full.tolist(),
    weekend_empty_by_clock_hour=wel.groupby("hour").was_empty.mean().mul(100).round(1).tolist(),
    weekend_full_by_clock_hour=wel.groupby("hour").was_full.mean().mul(100).round(1).tolist(),
    stations_ever_empty=int(logs.groupby("short_name").was_empty.any().sum()),
    stations_ever_full=int(logs.groupby("short_name").was_full.any().sum()),
    bikes_at_3am=dict(median=int(night_by_day.median()), min=int(night_by_day.min()), max=int(night_by_day.max()),
                      nights=int(night_by_day.notna().sum()), model_budget=B))
all_logs = rb.load_status_logs()
OUT["snapshots_all"] = dict(snapshots=int(all_logs.local_time.nunique()), rows=len(all_logs),
                            first=str(all_logs.local_time.min()), last=str(all_logs.local_time.max()))

json.dump(OUT, open(Path(__file__).with_name("doc_numbers.json"), "w"), indent=1, default=float)
print("ok", {n: res[n]["per_day"] for n in ("none", "reset-stochastic", "reset-actual", "mip-2-plus-midday")})
