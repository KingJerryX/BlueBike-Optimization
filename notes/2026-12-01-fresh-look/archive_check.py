"""Is the public snapshot archive (github.com/MaxHalford/bike-sharing-history, Boston/Bluebikes, Sep-Oct 2026)
usable for our 101 Cambridge stations? Checks coverage, gaps, and agreement with the trip files.

Files: data/status_archive/2026-Sep.parquet, 2026-Oct.parquet (downloaded 2026-12-01; needs pyarrow to read).
Run: python notes/2026-12-01-fresh-look/archive_check.py    (writes archive_check.json and
     data/status_archive/cambridge_snapshots.csv.gz, the Cambridge rows only, readable without pyarrow)
"""
import json, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
import os; os.environ["BLUEBIKES_STATUS"] = "november"   # run on the November-log basis (results_nov25/)
import rebalance as rb

inp = pickle.load(open(rb.DATA / "model_inputs_nov25.pkl", "rb"))
st = inp["stations"]; names = list(st.short_name)
cols = ["short_name", "capacity", "num_bikes_available", "num_bikes_disabled", "num_docks_available", "num_docks_disabled",
        "is_installed", "is_renting", "is_returning", "committed_at_utc"]
raw = pd.concat([pd.read_parquet(rb.DATA / "status_archive" / f"2026-{m}.parquet", columns=cols) for m in ("Sep", "Oct")])
raw["short_name"] = raw.short_name.str.strip()
raw["t"] = raw.committed_at_utc.dt.tz_convert("America/New_York").dt.tz_localize(None)
out = {}
log = lambda *a: print(*a, flush=True)

# ---------------------------------------------------------------- coverage
snaps = np.sort(raw.t.unique())
gaps = pd.Series(np.diff(snaps) / np.timedelta64(1, "m"), index=snaps[1:])
out["coverage"] = dict(first=str(snaps[0]), last=str(snaps[-1]), snapshots=len(snaps), stations_all_boston=int(raw.short_name.nunique()),
                       gap_minutes=dict(median=round(gaps.median(), 1), p90=round(gaps.quantile(.9), 1), p99=round(gaps.quantile(.99), 1),
                                        max=round(gaps.max(), 1)),
                       gaps_over_1h=[(str(t - pd.Timedelta(minutes=g))[:16], round(g / 60, 1)) for t, g in gaps[gaps > 60].items()],
                       rows_per_snapshot=dict(median=int(raw.groupby("t").size().median()), min=int(raw.groupby("t").size().min())))
log(json.dumps(out["coverage"], indent=1))

cam = raw[raw.short_name.isin(names)].sort_values(["short_name", "t"]).reset_index(drop=True)
per_station = cam.groupby("short_name").t.agg(["min", "max", "count"])
missing = sorted(set(names) - set(per_station.index))
cap = cam.groupby("short_name").capacity.median().reindex(names)
usable = (cam.num_bikes_available + cam.num_docks_available).groupby(cam.short_name).median().reindex(names)
out["cambridge"] = dict(stations_found=len(per_station), of=len(names), missing=missing,
                        rows=len(cam), rows_per_station_per_snapshot=round(len(cam) / len(per_station) / len(snaps), 3),
                        late_starters=per_station[per_station["min"] > snaps[0] + np.timedelta64(1, "D")]["min"].astype(str).to_dict(),
                        docks_differ_from_november=int((usable.round() != st.docks.values).sum()),
                        docks_sum=dict(archive_usable_median=int(usable.sum()), november_logs=int(st.docks.sum())))
log(json.dumps(out["cambridge"], indent=1))
# the kept copy starts at 3 a.m. on Sep 11, the first service day with steady coverage
cam[cam.t >= "2026-09-11 03:00:00"].drop(columns="committed_at_utc").to_csv(
    rb.DATA / "status_archive" / "cambridge_snapshots.csv.gz", index=False)
json.dump(out, open(HERE / "archive_check.json", "w"), indent=1)

# ---------------------------------------------------------------- agreement with the trip files
trips = rb.load_trips(set(names))
bikes = cam.pivot_table(index="t", columns="short_name", values="num_bikes_available").reindex(columns=names)
total = (cam.assign(b=cam.num_bikes_available + cam.num_bikes_disabled)
         .pivot_table(index="t", columns="short_name", values="b").reindex(columns=names))
T = bikes.index.values
ok = np.diff(T) <= np.timedelta64(20, "m")                    # consecutive snapshots only


def net_flow(lag_minutes):
    """drop-offs minus pickups per station between consecutive snapshots, trips shifted by the commit lag."""
    cut = T - np.timedelta64(int(lag_minutes * 60), "s")
    net = np.zeros((len(T) - 1, len(names)))
    for j, n in enumerate(names):
        ends = np.sort(trips.end.values[trips.end_station_id.values == n])
        starts = np.sort(trips.start.values[trips.start_station_id.values == n])
        net[:, j] = np.diff(np.searchsorted(ends, cut)) - np.diff(np.searchsorted(starts, cut))
    return net


best = None
for lag in (0, 1, 2, 3, 4, 6):
    net = net_flow(lag)
    for label, frame in (("available", bikes), ("available+disabled", total)):
        d = np.diff(frame.to_numpy(), axis=0)[ok]; n = net[ok]
        m = ~np.isnan(d) & ((d != 0) | (n != 0))
        res = (d - n)[m]
        row = dict(lag=lag, series=label, exact=round(float((res == 0).mean()), 3), within1=round(float((np.abs(res) <= 1).mean()), 3),
                   corr=round(float(np.corrcoef(d[m], n[m])[0, 1]), 3))
        log(row)
        if best is None or row["exact"] > best["exact"]:
            best = row
out["trip_agreement"] = dict(best, note="intervals between consecutive snapshots where the station count or the trips changed")

# what the trips do not explain: likely truck moves (5+ bikes in one 12-minute interval)
net = net_flow(best["lag"]); frame = bikes if best["series"] == "available" else total
res = pd.DataFrame(np.where(ok[:, None], np.diff(frame.to_numpy(), axis=0) - net, np.nan), index=bikes.index[1:], columns=names)
big = res.abs() >= 5
n_days = pd.Series(bikes.index.normalize()).nunique()
hours = np.repeat(res.index.hour.values[:, None], len(names), 1)[big.values]
out["unexplained_moves_5plus"] = dict(per_day=round(float(big.sum().sum() / n_days), 1), bikes_per_day=round(float(res.abs()[big].sum().sum() / n_days)),
                                      added=int((res[big] > 0).sum().sum()), removed=int((res[big] < 0).sum().sum()),
                                      share_10pm_to_6am=round(float(np.mean((hours >= 22) | (hours < 6))), 2),
                                      by_clock_hour={int(h): int(c) for h, c in zip(*np.unique(hours, return_counts=True))})
log(json.dumps(out["unexplained_moves_5plus"]))

# stockouts and fleet in Sep-Oct, to set beside the November logs (12.4% empty, 5.9% full on weekdays; 830 bikes at 3 a.m.)
live = cam[cam.is_installed & cam.is_renting & cam.is_returning]
service_day = (live.t - pd.Timedelta(hours=rb.DAY_START_HOUR)).dt.normalize(); wk = service_day.dt.weekday < 5
out["stockouts_weekday"] = dict(empty=round(float((live.num_bikes_available[wk] == 0).mean()), 3),
                                full=round(float((live.num_docks_available[wk] == 0).mean()), 3))
night = bikes[bikes.index.hour == rb.DAY_START_HOUR].sum(axis=1, min_count=95)
by_day = night.groupby(night.index.normalize()).median()
out["bikes_at_3am"] = dict(median=int(by_day.median()), min=int(by_day.min()), max=int(by_day.max()), days=int(by_day.notna().sum()),
                           disabled_median=int((total - bikes)[bikes.index.hour == rb.DAY_START_HOUR].sum(axis=1).median()))
days61 = sorted(trips.service_day.unique())
have = {d for d in days61 if ((bikes.index >= d + pd.Timedelta(hours=3)) & (bikes.index < d + pd.Timedelta(hours=4))).any()}
out["service_days_with_a_3am_snapshot"] = dict(n=len(have), of=len(days61), missing=[str(d.date()) for d in days61 if d not in have])
log(json.dumps({k: out[k] for k in ("trip_agreement", "stockouts_weekday", "bikes_at_3am", "service_days_with_a_3am_snapshot")}, indent=1))
json.dump(out, open(HERE / "archive_check.json", "w"), indent=1)

# ---------------------------------------------------------------- firmer versions, and November stand-ins vs Sep-Oct
hourly = res.groupby([res.index.normalize(), res.index.hour]).sum(min_count=1)      # timing jitter cancels within the hour
bigh = hourly.abs() >= 6; hh = np.repeat(hourly.index.get_level_values(1).values[:, None], len(names), 1)[bigh.values]
out["unexplained_moves_hourly_6plus"] = dict(per_day=round(float(bigh.sum().sum() / n_days), 1),
                                             bikes_per_day=round(float(hourly.abs()[bigh].sum().sum() / n_days)),
                                             share_10pm_to_6am=round(float(np.mean((hh >= 22) | (hh < 6))), 2),
                                             share_7am_to_noon=round(float(np.mean((hh >= 7) & (hh < 12))), 2))
first_trip = {n: str(min(trips.start[trips.start_station_id == n].min(), trips.end[trips.end_station_id == n].min()))[:10]
              for n in out["cambridge"]["late_starters"]}
out["cambridge"]["late_starters_first_trip"] = first_trip
wkdays = bikes.index.weekday < 5
six = bikes[(bikes.index.hour == 6) & wkdays].median().round().to_numpy()
three = bikes[bikes.index.hour == rb.DAY_START_HOUR].median().round().to_numpy()
logs = rb.load_status_logs(); lw = (logs.local_time - pd.Timedelta(hours=3)).dt.weekday < 5
nov = logs[lw].groupby(["short_name", "service_hour"])[["was_empty", "was_full"]].mean()
live = live.assign(service_hour=(live.t.dt.hour - rb.DAY_START_HOUR) % 24, was_empty=live.num_bikes_available == 0,
                   was_full=live.num_docks_available == 0)
arc = live[wk.values].groupby(["short_name", "service_hour"])[["was_empty", "was_full"]].mean()
both = nov.join(arc, lsuffix="_nov", rsuffix="_sepoct", how="inner")
out["november_stand_ins"] = dict(
    six_am_levels=dict(corr=round(float(np.corrcoef(six, inp["lyft_morning"])[0, 1]), 2),
                       mean_abs_diff_bikes=round(float(np.abs(six - inp["lyft_morning"]).mean()), 1),
                       sum_sepoct=int(np.nansum(six)), sum_november=int(inp["lyft_morning"].sum())),
    three_am_levels=dict(corr=round(float(np.corrcoef(three, inp["start_inventory"])[0, 1]), 2),
                         mean_abs_diff_bikes=round(float(np.abs(three - inp["start_inventory"]).mean()), 1)),
    station_hour_empty_share_corr=round(float(both.was_empty_nov.corr(both.was_empty_sepoct)), 2),
    station_hour_full_share_corr=round(float(both.was_full_nov.corr(both.was_full_sepoct)), 2))
log(json.dumps({k: out[k] for k in ("unexplained_moves_hourly_6plus", "november_stand_ins")}, indent=1), first_trip)
json.dump(out, open(HERE / "archive_check.json", "w"), indent=1)
