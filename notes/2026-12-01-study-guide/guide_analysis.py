"""Numbers and chart data for the demand + simulation study guide. Reuses rebalance.py; asserts the official results."""
import json, pickle, sys
import numpy as np, pandas as pd
sys.path.insert(0, r"C:\Users\start\Desktop\Projects\BlueBike Opt")
import rebalance as rb

inp = pickle.load(open(rb.DATA / "model_inputs.pkl", "rb"))
st, docks = inp["stations"], inp["stations"].docks.to_numpy()
N, B = len(st), inp["total_bikes"]
OUT = {}


def sim_detail(policy, shifts=("overnight",)):
    """rebalance.simulate with extra tallies: failures by station and by service hour (same rules, same order)."""
    trips, days = inp["test_trips"], inp["test_days"]
    idx = {n: i for i, n in enumerate(st.short_name)}
    lat, lon = st.lat.to_numpy(), st.lon.to_numpy()
    nearest = np.argsort(rb.travel_minutes(lat[:, None], lon[:, None], lat[None, :], lon[None, :], 1), axis=1)
    ev = []
    for t, (o, d, s, e) in enumerate(zip(trips.start_station_id, trips.end_station_id, trips.start.values, trips.end.values)):
        ev.append((s, 0, t, idx.get(o, -1))); ev.append((e, 1, t, idx.get(d, -1)))
    ev.sort()
    sh = {"overnight": rb.OVERNIGHT, "midday": rb.MIDDAY}
    moments = sorted((np.datetime64(day + pd.Timedelta(hours=rb.DAY_START_HOUR + sh[n]["service_hour"])), day, n)
                     for day in days for n in sh)
    inv = inp["start_inventory"].copy(); cancelled = set(); k = 0; cur = None
    by_day = {d: [0, 0, 0, 0] for d in days}          # failed rentals, failed returns, rentals, returns
    by_station = np.zeros((2, N, 2))                   # [weekday/weekend, station, rental/return]
    by_hour = np.zeros((2, 24, 2))
    for t_ev, kind, tid, s in ev:
        while k < len(moments) and t_ev >= moments[k][0]:
            _, cur, name = moments[k]
            inv = np.array(policy(inv, cur, name)) if name in shifts else inv
            k += 1
        if cur is None or s < 0:
            continue
        w = int(rb.day_type(cur) == "weekend"); h = int((pd.Timestamp(t_ev).hour - rb.DAY_START_HOUR) % 24)
        if kind == 0:
            by_day[cur][2] += 1
            if inv[s] > 0: inv[s] -= 1
            else: by_day[cur][0] += 1; cancelled.add(tid); by_station[w, s, 0] += 1; by_hour[w, h, 0] += 1
        elif tid not in cancelled:
            by_day[cur][3] += 1
            if inv[s] < docks[s]: inv[s] += 1
            else:
                by_day[cur][1] += 1; by_station[w, s, 1] += 1; by_hour[w, h, 1] += 1
                for o in nearest[s]:
                    if inv[o] < docks[o]: inv[o] += 1; break
    df = pd.DataFrame.from_dict(by_day, orient="index", columns=["failed_rentals", "failed_returns", "rentals", "returns"])
    return df, by_station, by_hour


def half_feasible():
    lv = docks * B / docks.sum(); out = np.floor(lv).astype(int)
    for i in np.argsort(-(lv - out))[:B - out.sum()]: out[i] += 1
    return out


pol = {
    "none": (rb.make_policy(inp, "none"), ("overnight",)),
    "half": (rb.make_policy(inp, "reset", curve_kind="half"), ("overnight",)),
    "half_feasible": (lambda inv, d, s: half_feasible(), ("overnight",)),
    "rule": (rb.make_policy(inp, "reset", curve_kind="rule"), ("overnight",)),
    "current_6am": (rb.make_policy(inp, "reset", curve_kind="lyft"), ("overnight",)),
    "deterministic": (rb.make_policy(inp, "reset", curve_kind="deterministic"), ("overnight",)),
    "stochastic": (rb.make_policy(inp, "reset", curve_kind="stochastic"), ("overnight",)),
    "robust": (rb.make_policy(inp, "reset", curve_kind="robust"), ("overnight",)),
    "stochastic_corrected": (rb.make_policy(inp, "reset", curve_kind="stochastic-corrected"), ("overnight",)),
    "stochastic_midday": (rb.make_policy(inp, "reset", curve_kind="stochastic", shifts=("overnight", "midday")), ("overnight", "midday")),
}
official = {"none": "none", "half": "reset-half", "current_6am": "reset-lyft", "deterministic": "reset-deterministic",
            "stochastic": "reset-stochastic", "robust": "reset-robust", "stochastic_corrected": "reset-stochastic-corrected",
            "stochastic_midday": "reset-stochastic-plus-midday"}
days = pd.Index(inp["test_days"]); wkend = np.array([rb.day_type(d) == "weekend" for d in days])
res, stations_f, hours_f = {}, {}, {}
for name, (p, shifts) in pol.items():
    df, bs, bh = sim_detail(p, shifts)
    if name in official:
        ref = pd.read_csv(rb.RESULTS / f"{official[name]}.csv")
        assert (df.failed_rentals.values == ref.failed_rentals.values).all() and (df.failed_returns.values == ref.failed_returns.values).all(), name
    tot = df.failed_rentals + df.failed_returns
    res[name] = dict(per_day=round(tot.mean(), 1), failed_rentals=round(df.failed_rentals.mean(), 1),
                     failed_returns=round(df.failed_returns.mean(), 1),
                     attempt_rate=round(100 * tot.sum() / (df.rentals.sum() + df.returns.sum()), 2),
                     weekday=round(tot[~wkend].mean(), 1), weekend=round(tot[wkend].mean(), 1),
                     daily=tot.astype(int).tolist(), bikes=int(np.sum(p(inp["start_inventory"], days[1], "overnight"))) if name != "none" else None)
    stations_f[name], hours_f[name] = bs, bh
OUT["results"] = res
OUT["test_days"] = [str(d.date()) + (" (weekend)" if w else "") for d, w in zip(days, wkend)]


def paired(a, b):
    x, y = np.array(res[a]["daily"]), np.array(res[b]["daily"]); d = y - x
    t = d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))
    return dict(days_b_better=int((d < 0).sum()), mean_diff=round(d.mean(), 1), paired_t=round(t, 2),
                weekday_b_better=int((d[~wkend] < 0).sum()), weekend_b_better=int((d[wkend] < 0).sum()))


OUT["paired"] = {f"{a}->{b}": paired(a, b) for a, b in [("none", "stochastic"), ("current_6am", "stochastic"), ("rule", "stochastic"),
                 ("deterministic", "stochastic"), ("current_6am", "stochastic_midday"), ("half", "none"), ("half_feasible", "none")]}

# failures by service hour (weekday), for the hour chart
OUT["hourly_failures_weekday"] = {n: {"rentals": (hours_f[n][0, :, 0] / (~wkend).sum()).round(1).tolist(),
                                      "returns": (hours_f[n][0, :, 1] / (~wkend).sum()).round(1).tolist()}
                                  for n in ("none", "current_6am", "stochastic", "stochastic_midday")}
# concentration: share of failures at the top 10 stations (no rebalancing)
f = stations_f["none"].sum(axis=(0, 2)); top = np.argsort(-f)[:10]
OUT["top10_station_share_none"] = round(100 * f[top].sum() / f.sum(), 1)
OUT["top10_stations_none"] = [(st.name.iloc[i], int(f[i] / 14)) for i in top[:5]]

# ---------------------------------------------------------------- demand
wk = np.array([rb.day_type(d) == "weekday" for d in inp["train_days"]])
P, D = inp["pickups"], inp["dropoffs"]
OUT["train"] = dict(days=len(wk), weekdays=int(wk.sum()), weekend=int((~wk).sum()),
                    pickups_per_day=round(P.sum(axis=(1, 2)).mean()), weekday_pickups=round(P[wk].sum(axis=(1, 2)).mean()),
                    weekend_pickups=round(P[~wk].sum(axis=(1, 2)).mean()),
                    day_pickups_min_max=[int(P.sum(axis=(1, 2)).min()), int(P.sum(axis=(1, 2)).max())])
def band(x): return dict(mean=x.mean(0).round(1).tolist(), p10=np.percentile(x, 10, 0).round(1).tolist(), p90=np.percentile(x, 90, 0).round(1).tolist())
OUT["hourly_demand"] = {k: {"pickups": band(P[m].sum(1)), "dropoffs": band(D[m].sum(1))} for k, m in (("weekday", wk), ("weekend", ~wk))}
net_am = (D[wk].mean(0) - P[wk].mean(0))[:, 4:7].sum(1)
dest, orig = int(np.argmax(net_am)), int(np.argmin(net_am))
OUT["example_stations"] = {}
curves = inp["curves"]
targets = {k: rb.solve_targets(rb.at_hour(curves["weekday", k], 0), B)[0] for k in ("deterministic", "stochastic", "robust")}
for label, i in (("morning_destination", dest), ("morning_origin", orig)):
    OUT["example_stations"][label] = dict(
        name=st.name.iloc[i], short=st.short_name.iloc[i], docks=int(docks[i]), net_7_10am=round(net_am[i], 1),
        net_by_hour=(D[wk].mean(0)[i] - P[wk].mean(0)[i]).round(2).tolist(),
        curve_3am={k: np.round(curves["weekday", k][i][0], 2).tolist() for k in ("deterministic", "stochastic", "robust")},
        target={k: int(targets[k][i]) for k in targets}, half=int(docks[i] // 2), current_6am=int(inp["lyft_morning"][i]),
        rule=int(rb.rule_levels(inp)[i]))

# Poisson check: variance of daily net flow vs Poisson-implied variance (weekday training days)
net_day = (D[wk] - P[wk]).sum(2); tot_day = (D[wk] + P[wk]).sum(2)
ratio = net_day.var(0, ddof=1) / tot_day.mean(0)
OUT["net_flow_dispersion"] = dict(median_ratio=round(float(np.median(ratio)), 2), share_below_1=round(float((ratio < 1).mean()), 2),
                                  pooled=round(float(net_day.var(0, ddof=1).sum() / tot_day.mean(0).sum()), 2))
hourly_disp = P[wk].var(0, ddof=1).sum() / P[wk].mean(0).sum()
OUT["hourly_pickup_dispersion"] = round(float(hourly_disp), 2)

# curve prediction vs replay, per station (weekday, stochastic targets)
pred = np.array([curves["weekday", "stochastic"][i][0][targets["stochastic"][i]] for i in range(N)])
rep = stations_f["stochastic"][0].sum(1) / (~wkend).sum()
OUT["curve_vs_replay"] = dict(pred_total=round(pred.sum(), 1), replay_total=round(rep.sum(), 1),
                              spearman=round(float(pd.Series(pred).corr(pd.Series(rep), method="spearman")), 2),
                              points=[[round(a, 2), round(b, 2)] for a, b in zip(pred, rep)])
# stockout correction size
pf, dfac = inp["pickup_factor"], inp["dropoff_factor"]
w_p = P[wk].mean(0); w_d = D[wk].mean(0)
OUT["correction"] = dict(weekday_pickup_pct=round(100 * ((pf * w_p).sum() / w_p.sum() - 1), 1),
                         weekday_dropoff_pct=round(100 * ((dfac * w_d).sum() / w_d.sum() - 1), 1),
                         capped_cells_pickup=int((pf >= 2).sum()), capped_cells_dropoff=int((dfac >= 2).sum()),
                         cells=int(pf.size))
# test set composition
tt = inp["test_trips"]; names = set(st.short_name)
both = tt.start_station_id.isin(names) & tt.end_station_id.isin(names)
OUT["test"] = dict(trips=len(tt), both_ends_cambridge_pct=round(100 * both.mean(), 1),
                   weekday_days=int((~wkend).sum()), weekend_days=int(wkend.sum()), start_inventory_total=int(inp["start_inventory"].sum()))
OUT["bikes"] = dict(B=B, docks=int(docks.sum()), half=int((docks // 2).sum()), current_6am=int(inp["lyft_morning"].sum()))
json.dump(OUT, open(sys.argv[1], "w"), indent=1, default=float)
print("ok", {k: v["per_day"] for k, v in res.items()})
