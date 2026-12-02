"""Cambridge Bluebikes rebalancing: demand, failure curves, target-inventory MIP, routing MIP,
greedy benchmark, and a trip-replay simulator.

    python rebalance.py            # every experiment, in parallel -> results/*.csv
    python rebalance.py --selftest

Inputs: data/trips/202609 + 202610 trip files (python demand.py --months 202609-202610 downloads them),
station status from the public Sep-Oct snapshot archive in data/status_archive (see its README), and station
locations from data/station_information.
Train = service days Sep 11 - Oct 17 2026 (Sep 11 is the archive's first day with steady coverage), test = Oct 18 - Oct 31.
With BLUEBIKES_STATUS=november in the environment, station status comes from our own November GBFS logs instead
(data/station_status) and train starts Sep 1: the basis of results_nov25/. That mode writes to
model_inputs_november.pkl and results_november/. A service day runs 3:00 a.m. to 3:00 a.m.;
the overnight shift's moves are applied at 3:00 a.m. (0.6% of Cambridge pickups happen 2-4 a.m.).
"""
import glob
import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.linalg import expm
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

DATA = Path(__file__).parent / "data"
ARCHIVE = os.environ.get("BLUEBIKES_STATUS") != "november"
RESULTS = Path(__file__).parent / ("results" if ARCHIVE else "results_november")
INPUTS = DATA / ("model_inputs.pkl" if ARCHIVE else "model_inputs_november.pkl")
FIRST_DAY = pd.Timestamp("2026-09-11" if ARCHIVE else "2026-09-01")
DAY_START_HOUR = 3
TEST_START = pd.Timestamp("2026-10-18")
DETOUR_FACTOR = 1.3           # straight line -> road distance
STOP_MINUTES = 4              # park and unlock, per station visit
MINUTES_PER_BIKE = 0.5        # load or unload one bike
ROBUST_SWING = 0.2            # demand within +/-20% of the mean
OVERNIGHT = dict(service_hour=0, minutes=360, speed_kmh=25)    # 3 a.m. (6-hour shift, empty streets)
MIDDAY = dict(service_hour=7, minutes=180, speed_kmh=15)       # 10 a.m. (3-hour shift, daytime traffic)
CANDIDATES_PER_TRUCK = 20     # stations with most to gain that each truck's MIP may visit
MIP_SECONDS = 30
HOLIDAYS = {"2026-11-26", "2026-11-27"}   # Thanksgiving and the day after: atypical demand, left out of the logs


# ---------------------------------------------------------------- data
def load_status_logs():
    if ARCHIVE:  # Cambridge rows of the archive, one snapshot about every 12 minutes
        logs = pd.read_csv(DATA / "status_archive" / "cambridge_snapshots.csv.gz", parse_dates=["t"]).rename(columns={"t": "local_time"})
        logs = logs[logs.local_time >= FIRST_DAY + pd.Timedelta(hours=DAY_START_HOUR)].copy()
    else:
        logs = pd.concat([pd.read_csv(p) for p in glob.glob(str(DATA / "station_status" / "*.csv"))], ignore_index=True)
        logs = logs[logs.region_id == 8].copy()
        logs["short_name"] = logs.short_name.str.strip()
        logs["local_time"] = pd.to_datetime(logs.snapshot_local.str[:19])
    service_date = (logs.local_time - pd.Timedelta(hours=DAY_START_HOUR)).dt.strftime("%Y-%m-%d")
    logs = logs[~service_date.isin(HOLIDAYS)].copy()
    logs["service_hour"] = (logs.local_time.dt.hour - DAY_START_HOUR) % 24
    in_service = (logs.is_installed == 1) & (logs.is_renting == 1) & (logs.is_returning == 1)
    logs["was_empty"] = in_service & (logs.num_bikes_available == 0)
    logs["was_full"] = in_service & (logs.num_docks_available == 0)
    return logs


def load_stations(logs):
    info = pd.read_csv(sorted(glob.glob(str(DATA / "station_information" / "*.csv")))[-1])
    stations = info[info.region_id == 8].copy()
    stations["short_name"] = stations.short_name.str.strip()
    usable = (logs.num_bikes_available + logs.num_docks_available).groupby(logs.short_name).median()
    stations["docks"] = stations.short_name.map(usable).fillna(stations.capacity).astype(int)
    return stations.sort_values("short_name").reset_index(drop=True)[["short_name", "name", "lat", "lon", "docks"]]


def load_trips(station_names):
    columns = ["started_at", "ended_at", "start_station_id", "end_station_id"]
    trips = pd.concat([pd.read_csv(DATA / "trips" / "202609-bluebikes-tripdata.csv", usecols=columns),
                       pd.read_csv(DATA / "trips" / "202610-bluebikes-tripdata.zip", usecols=columns)], ignore_index=True)
    trips = trips[trips.start_station_id.isin(station_names) | trips.end_station_id.isin(station_names)].copy()
    trips["start"] = pd.to_datetime(trips.started_at, format="mixed")
    trips["end"] = pd.to_datetime(trips.ended_at, format="mixed")
    trips["service_day"] = (trips.start - pd.Timedelta(hours=DAY_START_HOUR)).dt.normalize()
    return trips[trips.service_day >= FIRST_DAY]


def day_type(day):
    return "weekend" if day.weekday() >= 5 else "weekday"


# ---------------------------------------------------------------- demand
def hourly_counts(trips, stations, days):
    """-> pickups, dropoffs arrays [day, station, service_hour] for the given service days."""
    index_of_station = {name: i for i, name in enumerate(stations.short_name)}
    index_of_day = {day: i for i, day in enumerate(days)}
    pickups = np.zeros((len(days), len(stations), 24))
    dropoffs = np.zeros_like(pickups)
    for flow, station_col, time_col in ((pickups, "start_station_id", "start"), (dropoffs, "end_station_id", "end")):
        rows = trips[trips[station_col].isin(index_of_station)]
        service_day = (rows[time_col] - pd.Timedelta(hours=DAY_START_HOUR)).dt.normalize()
        keep = service_day.isin(index_of_day)
        day_idx = service_day[keep].map(index_of_day).to_numpy()
        station_idx = rows.loc[keep, station_col].map(index_of_station).to_numpy()
        hour_idx = ((rows.loc[keep, time_col].dt.hour - DAY_START_HOUR) % 24).to_numpy()
        np.add.at(flow, (day_idx, station_idx, hour_idx), 1)
    return pickups, dropoffs


def stockout_correction(stations, logs, kind="weekday"):
    """Factor per station x service hour for weekdays or weekends: 1 / (share of time in stock), from our GBFS logs,
    capped at 2. Logged weeks are November; applying them to Sep-Oct assumes the same hourly stockout pattern."""
    service_weekday = (logs.local_time - pd.Timedelta(hours=DAY_START_HOUR)).dt.weekday
    kind_logs = logs[(service_weekday >= 5) == (kind == "weekend")]
    shares = kind_logs.groupby(["short_name", "service_hour"])[["was_empty", "was_full"]].mean()
    pickup_factor = np.ones((len(stations), 24))
    dropoff_factor = np.ones((len(stations), 24))
    for (name, hour), row in shares.iterrows():
        matches = np.flatnonzero(stations.short_name.to_numpy() == name)
        if len(matches):
            pickup_factor[matches[0], hour] = min(2.0, 1 / max(1e-9, 1 - row.was_empty))
            dropoff_factor[matches[0], hour] = min(2.0, 1 / max(1e-9, 1 - row.was_full))
    return pickup_factor, dropoff_factor


# ---------------------------------------------------------------- failure curves
def failure_curve(docks, pickup_rates, dropoff_rates):
    """Expected failed rentals + returns from service hour h to the end of the day, for every inventory 0..docks:
    row h of the returned (25, docks+1) array (row 24 = 0). Each hour the station is a birth-death chain (a pickup
    removes a bike, a drop-off adds one); a pickup at 0 bikes or a drop-off at 0 free docks is a failure.
    Exact per hour via the Van Loan block exponential."""
    states = docks + 1
    expected_failures = np.zeros((25, states))
    for hour in reversed(range(24)):
        pickup_rate, dropoff_rate = pickup_rates[hour], dropoff_rates[hour]
        block = np.zeros((states + 1, states + 1))
        for bikes in range(states):
            if bikes > 0:
                block[bikes, bikes - 1] = pickup_rate
            if bikes < docks:
                block[bikes, bikes + 1] = dropoff_rate
            block[bikes, bikes] = -block[bikes, :states].sum()
        block[0, states] += pickup_rate
        block[docks, states] += dropoff_rate
        exponential = expm(block)
        expected_failures[hour] = exponential[:states, states] + exponential[:states, :states] @ expected_failures[hour + 1]
    return expected_failures


def failure_curves(stations, pickup_rates, dropoff_rates):
    return [failure_curve(int(docks), pickup_rates[i], dropoff_rates[i]) for i, docks in enumerate(stations.docks)]


def at_hour(curves, service_hour):
    return [curve[service_hour] for curve in curves]


# ---------------------------------------------------------------- target inventory MIP
def solve_targets(curves, total_bikes):
    """Pick one starting inventory per station (multiple-choice knapsack): min sum F_i(s), sum s <= total_bikes."""
    costs = np.concatenate(curves)
    levels = np.concatenate([np.arange(len(c)) for c in curves])
    owner = np.concatenate([np.full(len(c), i) for i, c in enumerate(curves)])
    one_level_each = coo_matrix((np.ones(len(costs)), (owner, np.arange(len(costs))))).tocsr()
    constraints = [LinearConstraint(one_level_each, 1, 1), LinearConstraint(levels[None, :], 0, total_bikes)]
    result = milp(costs, constraints=constraints, integrality=np.ones(len(costs)), bounds=Bounds(0, 1))
    chosen = result.x > 0.5
    return levels[chosen][np.argsort(owner[chosen])].astype(int), result.fun


# ---------------------------------------------------------------- travel
def travel_minutes(lat1, lon1, lat2, lon2, speed_kmh):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    km = 2 * 6371 * np.arcsin(np.sqrt(a))
    return km * DETOUR_FACTOR / speed_kmh * 60


def travel_matrix(stations, speed_kmh):
    """Minutes between the depot (index 0, the stations' centroid: an assumption) and every station."""
    lats = np.append(stations.lat.mean(), stations.lat.to_numpy())
    lons = np.append(stations.lon.mean(), stations.lon.to_numpy())
    return travel_minutes(lats[:, None], lons[:, None], lats[None, :], lons[None, :], speed_kmh)


# ---------------------------------------------------------------- routing MIP
class Model:
    """Tiny helper that turns variables and rows into scipy.optimize.milp (HiGHS) arrays."""

    def __init__(self):
        self.lower, self.upper, self.integer, self.cost = [], [], [], []
        self.rows, self.cols, self.vals, self.row_lower, self.row_upper = [], [], [], [], []

    def var(self, lower=0.0, upper=np.inf, integer=False, cost=0.0):
        self.lower.append(lower), self.upper.append(upper), self.integer.append(int(integer)), self.cost.append(cost)
        return len(self.lower) - 1

    def row(self, terms, lower=-np.inf, upper=np.inf):
        row_index = len(self.row_lower)
        for column, coefficient in terms:
            self.rows.append(row_index), self.cols.append(column), self.vals.append(coefficient)
        self.row_lower.append(lower), self.row_upper.append(upper)

    def solve(self, seconds):
        matrix = coo_matrix((self.vals, (self.rows, self.cols)), shape=(len(self.row_lower), len(self.lower))).tocsr()
        return milp(np.array(self.cost), constraints=LinearConstraint(matrix, self.row_lower, self.row_upper),
                    integrality=np.array(self.integer), bounds=Bounds(self.lower, self.upper),
                    options={"time_limit": seconds, "mip_rel_gap": 0.01})


def route_one_truck(inventory, docks, curves, travel, truck_capacity, total_bikes, shift_minutes):
    """Selective pickup-and-delivery MIP for one truck. It leaves the depot (which can hand out or take back up
    to one truckload), visits candidate stations at most once each, and is back within the shift.
    Objective: expected failures for the rest of the day, sum_i F_i(final inventory_i)."""
    best_level = [int(np.argmin(c)) for c in curves]
    gain = np.array([c[inv] - c.min() for c, inv in zip(curves, inventory)])
    order = np.argsort(-gain)
    needs_bikes = [i for i in order if best_level[i] > inventory[i] and gain[i] > 1e-6]
    has_extra = [i for i in order if best_level[i] < inventory[i] and gain[i] > 1e-6]
    half = CANDIDATES_PER_TRUCK // 2
    chosen = needs_bikes[:half] + has_extra[:half]
    if not chosen:
        return np.array(inventory), {"gap": 0.0, "seconds": 0.0, "moved": 0, "optimal": True}
    node_station = [None] + chosen  # node 0 = depot
    nodes = range(len(node_station))
    travel_index = [0] + [s + 1 for s in chosen]
    model = Model()
    big_time = shift_minutes + STOP_MINUTES + MINUTES_PER_BIKE * 2 * truck_capacity + travel.max()
    big_load = 2 * truck_capacity

    start_load = model.var(0, truck_capacity)
    arc = {(a, b): model.var(0, 1, True, cost=1e-4 * travel[travel_index[a], travel_index[b]])
           for a in nodes for b in nodes if a != b}
    visit, pick, drop, load, clock = {}, {}, {}, {}, {}
    for a in nodes[1:]:
        visit[a] = model.var(0, 1, True)
        pick[a] = model.var(0, min(truck_capacity, inventory[node_station[a]]), True)
        drop[a] = model.var(0, truck_capacity, True)
        load[a] = model.var(0, truck_capacity)
        clock[a] = model.var(0, shift_minutes)

    model.row([(arc[0, b], 1) for b in nodes[1:]], 0, 1)
    model.row([(arc[0, b], 1) for b in nodes[1:]] + [(arc[a, 0], -1) for a in nodes[1:]], 0, 0)
    for a in nodes[1:]:
        model.row([(arc[a, b], 1) for b in nodes if b != a] + [(visit[a], -1)], 0, 0)
        model.row([(arc[b, a], 1) for b in nodes if b != a] + [(visit[a], -1)], 0, 0)
        model.row([(pick[a], 1), (visit[a], -truck_capacity)], upper=0)
        model.row([(drop[a], 1), (visit[a], -truck_capacity)], upper=0)
        service = [(visit[a], STOP_MINUTES), (pick[a], MINUTES_PER_BIKE), (drop[a], MINUTES_PER_BIKE)]
        # back at the depot before the shift ends
        model.row([(clock[a], 1)] + service + [(arc[a, 0], big_time)],
                  upper=shift_minutes + big_time - travel[travel_index[a], 0])
        # first leg from the depot
        model.row([(clock[a], 1), (arc[0, a], -travel[0, travel_index[a]])], lower=0)
        for sign in (1, -1):  # load[a] = start_load + pick[a] - drop[a] if the truck goes depot -> a
            model.row([(load[a], sign), (start_load, -sign), (pick[a], -sign), (drop[a], sign), (arc[0, a], big_load)],
                      upper=big_load)
        for b in nodes[1:]:
            if b == a:
                continue
            # clock[b] >= clock[a] + service[a] + travel(a, b) when the truck goes a -> b (also kills subtours)
            model.row([(clock[b], 1), (clock[a], -1)] + [(v, -c) for v, c in service] + [(arc[a, b], -big_time)],
                      lower=travel[travel_index[a], travel_index[b]] - big_time)
            for sign in (1, -1):  # load[b] = load[a] + pick[b] - drop[b] when the truck goes a -> b
                model.row([(load[b], sign), (load[a], -sign), (pick[b], -sign), (drop[b], sign), (arc[a, b], big_load)],
                          upper=big_load)

    level_choice = {}
    for a in nodes[1:]:
        station = node_station[a]
        choice = [model.var(0, 1, True, cost=curves[station][s]) for s in range(docks[station] + 1)]
        level_choice[station] = choice
        model.row([(v, 1) for v in choice], 1, 1)
        model.row([(v, s) for s, v in enumerate(choice)] + [(drop[a], -1), (pick[a], 1)],
                  inventory[station], inventory[station])
    untouched = sum(inventory[i] for i in range(len(inventory)) if i not in level_choice)
    model.row([(v, s) for choice in level_choice.values() for s, v in enumerate(choice)],
              upper=max(total_bikes, sum(inventory)) - untouched)

    started = time.time()
    result = model.solve(MIP_SECONDS)
    final = np.array(inventory).copy()
    if result.x is None:
        return final, {"gap": None, "seconds": time.time() - started, "moved": 0, "optimal": False}
    for station, choice in level_choice.items():
        final[station] = int(np.argmax([result.x[v] for v in choice]))
    return final, {"gap": getattr(result, "mip_gap", None), "seconds": time.time() - started,
                   "moved": int(np.abs(final - np.array(inventory)).sum()), "optimal": result.status == 0}


def route_trucks(inventory, docks, curves, travel, trucks, truck_capacity, total_bikes, shift_minutes, log=None):
    # ponytail: one MIP per truck, each over the stations still most out of balance; a joint multi-truck MIP
    # over 20 x trucks stations stalls HiGHS past 2 trucks. Upgrade path: column generation or Gurobi.
    final = np.array(inventory)
    for _ in range(trucks):
        final, info = route_one_truck(final, docks, curves, travel, truck_capacity, total_bikes, shift_minutes)
        if log is not None:
            log.append(info)
    return final


# ---------------------------------------------------------------- greedy benchmark
def greedy_routes(inventory, targets, travel, trucks, truck_capacity, shift_minutes):
    """Each truck repeatedly drives to the nearest station above target, picks up its surplus, drives to the
    nearest station below target and drops off, until the shift ends. Uses all stations."""
    final = np.array(inventory).copy()
    depot_bikes = max(0, (targets - final).clip(0).sum() - (final - targets).clip(0).sum())
    for _ in range(trucks):
        position, minutes = 0, 0.0
        load = min(truck_capacity, depot_bikes)  # the depot covers a system-wide shortfall
        depot_bikes -= load
        while True:
            wanted = final > targets if load == 0 else final < targets
            options = np.flatnonzero(wanted)
            if not len(options):
                break
            nearest = options[np.argmin(travel[position, options + 1])]
            gap = abs(int(final[nearest]) - int(targets[nearest]))
            amount = min(gap, truck_capacity) if load == 0 else min(load, gap)
            step = travel[position, nearest + 1] + STOP_MINUTES + MINUTES_PER_BIKE * amount
            if minutes + step + travel[nearest + 1, 0] > shift_minutes:
                break
            minutes += step
            position = nearest + 1
            if load == 0:
                final[nearest] -= amount
                load = amount
            else:
                final[nearest] += amount
                load -= amount
        # any bikes still on the truck go back to the depot
    return final


# ---------------------------------------------------------------- simulator
def simulate(test_trips, stations, start_inventory, policy, days, shifts):
    """Replay real trips in time order. A pickup at an empty station fails (the trip disappears); a drop-off at a
    full station fails and the rider rides to the nearest Cambridge station with a free dock.
    policy(inventory, day, shift) runs at each shift's start hour and returns the new inventory."""
    index_of_station = {name: i for i, name in enumerate(stations.short_name)}
    docks = stations.docks.to_numpy()
    lat, lon = stations.lat.to_numpy(), stations.lon.to_numpy()
    nearest_first = np.argsort(travel_minutes(lat[:, None], lon[:, None], lat[None, :], lon[None, :], 1), axis=1)
    events = []
    for trip_id, (origin, destination, start, end) in enumerate(
            zip(test_trips.start_station_id, test_trips.end_station_id, test_trips.start.values, test_trips.end.values)):
        events.append((start, 0, trip_id, index_of_station.get(origin, -1)))
        events.append((end, 1, trip_id, index_of_station.get(destination, -1)))
    events.sort()
    moments = sorted((np.datetime64(day + pd.Timedelta(hours=DAY_START_HOUR + shift["service_hour"])), day, name)
                     for day in days for name, shift in shifts.items())
    inventory = np.array(start_inventory).copy()
    cancelled = set()
    tally = {day: {"failed_rentals": 0, "failed_returns": 0, "rentals": 0, "returns": 0, "bikes_moved": 0} for day in days}
    next_moment, current_day = 0, None
    for event_time, kind, trip_id, station in events:
        while next_moment < len(moments) and event_time >= moments[next_moment][0]:
            _, current_day, shift_name = moments[next_moment]
            new_inventory = np.array(policy(inventory, current_day, shift_name))
            tally[current_day]["bikes_moved"] += int(np.abs(new_inventory - inventory).sum())
            inventory = new_inventory
            next_moment += 1
        if current_day is None or station < 0:
            continue
        day_tally = tally[current_day]
        if kind == 0:
            day_tally["rentals"] += 1
            if inventory[station] > 0:
                inventory[station] -= 1
            else:
                day_tally["failed_rentals"] += 1
                cancelled.add(trip_id)
        elif trip_id not in cancelled:
            day_tally["returns"] += 1
            if inventory[station] < docks[station]:
                inventory[station] += 1
            else:
                day_tally["failed_returns"] += 1
                for other in nearest_first[station]:
                    if inventory[other] < docks[other]:
                        inventory[other] += 1
                        break
    result = pd.DataFrame.from_dict(tally, orient="index")
    result.index.name = "service_day"
    return result


# ---------------------------------------------------------------- inputs
def build_inputs():
    all_logs = load_status_logs()
    # the archive overlaps the test days, so fit only on snapshots before them; the November logs are all after
    logs = all_logs[all_logs.local_time < TEST_START + pd.Timedelta(hours=DAY_START_HOUR)] if ARCHIVE else all_logs
    stations = load_stations(logs)
    trips = load_trips(set(stations.short_name))
    train_days = sorted(d for d in trips.service_day.unique() if d < TEST_START)
    test_days = sorted(d for d in trips.service_day.unique() if d >= TEST_START)
    pickups, dropoffs = hourly_counts(trips, stations, train_days)
    factors = {kind: stockout_correction(stations, logs, kind) for kind in ("weekday", "weekend")}
    pickup_factor, dropoff_factor = factors["weekday"]
    weekend = np.array([day_type(d) == "weekend" for d in train_days])

    curves = {}
    for kind, mask in (("weekday", ~weekend), ("weekend", weekend)):
        for suffix, correct_p, correct_d in (("", 1.0, 1.0), ("-corrected", *factors[kind])):
            mean_p, mean_d = pickups[mask].mean(0) * correct_p, dropoffs[mask].mean(0) * correct_d
            curves[kind, "deterministic" + suffix] = failure_curves(stations, mean_p, mean_d)
            per_day = [failure_curves(stations, pickups[d] * correct_p, dropoffs[d] * correct_d) for d in np.flatnonzero(mask)]
            curves[kind, "stochastic" + suffix] = [np.mean([day[i] for day in per_day], axis=0) for i in range(len(stations))]
            corners = [failure_curves(stations, mean_p * a, mean_d * b)
                       for a in (1 - ROBUST_SWING, 1 + ROBUST_SWING) for b in (1 - ROBUST_SWING, 1 + ROBUST_SWING)]
            curves[kind, "robust" + suffix] = [np.max([corner[i] for corner in corners], axis=0) for i in range(len(stations))]

    bikes_by_snapshot = logs.pivot_table(index="local_time", columns="short_name", values="num_bikes_available")
    night = bikes_by_snapshot[bikes_by_snapshot.index.hour == DAY_START_HOUR]
    morning = bikes_by_snapshot[(bikes_by_snapshot.index.hour == 6) & (bikes_by_snapshot.index.weekday < 5)]
    as_levels = lambda frame: frame.median().reindex(stations.short_name).fillna(0).round().clip(0, stations.docks.values).astype(int).to_numpy()
    actual_3am = {}
    if ARCHIVE:  # the real inventory at 3 a.m. on each test day (first snapshot in that hour)
        snapshots = all_logs.pivot_table(index="local_time", columns="short_name", values="num_bikes_available")
        for day in test_days:
            hour = snapshots[(snapshots.index >= day + pd.Timedelta(hours=DAY_START_HOUR))
                             & (snapshots.index < day + pd.Timedelta(hours=DAY_START_HOUR + 1))]
            actual_3am[day] = as_levels(hour.iloc[:1])
    return dict(stations=stations, test_trips=trips[trips.service_day >= TEST_START], test_days=test_days,
                train_days=train_days, curves=curves, total_bikes=int(night.sum(axis=1).median()), actual_3am=actual_3am,
                night_median=as_levels(night),
                start_inventory=actual_3am[test_days[0]] if ARCHIVE else as_levels(night), lyft_morning=as_levels(morning),
                pickups=pickups, dropoffs=dropoffs, pickup_factor=pickup_factor, dropoff_factor=dropoff_factor,
                weekend_factors=factors["weekend"])


# ---------------------------------------------------------------- experiments
def rule_levels(inputs, threshold=2, low=0.25, high=0.75):
    """Rule-of-thumb start levels, no solver: stations that gain >= threshold bikes net over service hours 4-6
    (7-10 a.m., weekdays) start `low` full, those that lose >= threshold start `high` full, the rest half full;
    scaled to total_bikes (floor, then largest remainder)."""
    docks, B = inputs["stations"].docks.to_numpy(), inputs["total_bikes"]
    weekday = np.array([day_type(d) != "weekend" for d in inputs["train_days"]])
    net = (inputs["dropoffs"][weekday].mean(0) - inputs["pickups"][weekday].mean(0))[:, 4:7].sum(1)
    frac = np.where(net > threshold, low, np.where(net < -threshold, high, 0.5))
    levels = np.clip(np.round(frac * docks), 0, docks)
    levels = levels * min(1, B / levels.sum())
    out = np.floor(levels).astype(int)
    for i in np.argsort(-(levels - out))[:max(B - out.sum(), 0)]:
        out[i] = min(out[i] + 1, docks[i])
    return out


def make_policy(inputs, method, trucks=0, truck_capacity=20, curve_kind="stochastic", total_bikes=None,
                shifts=("overnight",), solver_log=None):
    """method: none | reset (unlimited trucks, jump to targets) | greedy-half | greedy | mip.
    The no-optimization benchmark targets are half full; optimized targets come from the target MIP."""
    stations = inputs["stations"]
    docks = stations.docks.to_numpy()
    total_bikes = total_bikes or inputs["total_bikes"]
    curves = inputs["curves"]
    shift_settings = {"overnight": OVERNIGHT, "midday": MIDDAY}
    travel = {name: travel_matrix(stations, s["speed_kmh"]) for name, s in shift_settings.items()}
    target_cache = {}

    def targets(kind, shift_name, current_total):
        key = (kind, shift_name, current_total if shift_name == "midday" else None)
        if key not in target_cache:
            hour = shift_settings[shift_name]["service_hour"]
            budget = total_bikes if shift_name == "overnight" else current_total
            target_cache[key] = solve_targets(at_hour(curves[kind, curve_kind], hour), budget)[0]
        return target_cache[key]

    def policy(inventory, day, shift_name):
        if shift_name not in shifts or method == "none":
            return inventory
        kind, shift = day_type(day), shift_settings[shift_name]
        if method == "reset":
            if curve_kind == "rule":
                return rule_levels(inputs)
            if curve_kind == "actual":
                return inputs["actual_3am"][day]
            return docks // 2 if curve_kind == "half" else (inputs["lyft_morning"] if curve_kind == "lyft" else targets(kind, shift_name, int(inventory.sum())))
        if method == "greedy-half":
            return greedy_routes(inventory, docks // 2, travel[shift_name], trucks, truck_capacity, shift["minutes"])
        if method == "greedy":
            return greedy_routes(inventory, targets(kind, shift_name, int(inventory.sum())), travel[shift_name], trucks,
                                 truck_capacity, shift["minutes"])
        rest_of_day = at_hour(curves[kind, curve_kind], shift["service_hour"])
        budget = total_bikes if shift_name == "overnight" else int(inventory.sum())
        return route_trucks(inventory, docks, rest_of_day, travel[shift_name], trucks, truck_capacity, budget,
                            shift["minutes"], solver_log)

    return policy


EXPERIMENTS = {
    # benchmarks and target-inventory models with unlimited trucks (inventory jumps to the target at 3 a.m.)
    "none": dict(method="none"),
    "reset-half": dict(method="reset", curve_kind="half"),
    "reset-lyft": dict(method="reset", curve_kind="lyft"),
    "reset-rule": dict(method="reset", curve_kind="rule"),
    **({"reset-actual": dict(method="reset", curve_kind="actual")} if ARCHIVE else {}),  # the real 3 a.m. inventory each day
    **{f"reset-{kind}": dict(method="reset", curve_kind=kind)
       for kind in ("deterministic", "stochastic", "robust", "deterministic-corrected", "stochastic-corrected", "robust-corrected")},
    "reset-stochastic-corrected-plus-midday": dict(method="reset", curve_kind="stochastic-corrected", shifts=("overnight", "midday")),
    "reset-stochastic-bikes-80pct": dict(method="reset", curve_kind="stochastic", total_bikes_scale=0.8),
    "reset-stochastic-bikes-120pct": dict(method="reset", curve_kind="stochastic", total_bikes_scale=1.2),
    "reset-stochastic-plus-midday": dict(method="reset", curve_kind="stochastic", shifts=("overnight", "midday")),
    **{f"greedy-half-{k}": dict(method="greedy-half", trucks=k) for k in (1, 2, 3, 4)},
    **{f"greedy-{k}": dict(method="greedy", trucks=k) for k in (1, 2, 3, 4)},
    **{f"mip-{k}": dict(method="mip", trucks=k) for k in (1, 2, 3, 4)},
    "mip-2-capacity-10": dict(method="mip", trucks=2, truck_capacity=10),
    "mip-2-capacity-30": dict(method="mip", trucks=2, truck_capacity=30),
    **{f"mip-{k}-plus-midday": dict(method="mip", trucks=k, shifts=("overnight", "midday")) for k in (1, 2)},
    "greedy-2-plus-midday": dict(method="greedy", trucks=2, shifts=("overnight", "midday")),
    "mip-2-corrected": dict(method="mip", trucks=2, curve_kind="stochastic-corrected"),
}


def run_experiment(name):
    with open(INPUTS, "rb") as f:
        inputs = pickle.load(f)
    settings = dict(EXPERIMENTS[name])
    scale = settings.pop("total_bikes_scale", 1.0)
    solver_log = []
    policy = make_policy(inputs, total_bikes=int(inputs["total_bikes"] * scale), solver_log=solver_log, **settings)
    started = time.time()
    result = simulate(inputs["test_trips"], inputs["stations"], inputs["start_inventory"], policy, inputs["test_days"],
                      {"overnight": OVERNIGHT, "midday": MIDDAY})
    result.to_csv(RESULTS / f"{name}.csv")
    if solver_log:
        pd.DataFrame(solver_log).to_csv(RESULTS / f"{name}-solver.csv", index=False)
    return name, round(time.time() - started), result.failed_rentals.sum() + result.failed_returns.sum()


def main():
    RESULTS.mkdir(exist_ok=True)
    inputs = build_inputs()
    with open(INPUTS, "wb") as f:
        pickle.dump(inputs, f)
    print(f"inputs ready: {len(inputs['stations'])} stations, {inputs['total_bikes']} bikes overnight", flush=True)
    pending = [name for name in EXPERIMENTS if "--rerun" in sys.argv or not (RESULTS / f"{name}.csv").exists()]
    with ProcessPoolExecutor(max_workers=16) as pool:
        for name, seconds, failures in pool.map(run_experiment, pending):
            print(f"{name}: {failures} failures in 14 days ({seconds}s)", flush=True)


def selftest():
    # an empty 1-dock station with only pickups at 2/h fails ~2/h for 24h
    curve = failure_curve(1, np.full(24, 2.0), np.zeros(24))
    assert abs(curve[0, 0] - 48) < 1e-6 and curve[0, 1] < 48 and curve[24].sum() == 0
    assert np.allclose(failure_curve(5, np.zeros(24), np.zeros(24)), 0)
    # target MIP: a 3-bike budget goes to the station that wants bikes
    targets, _ = solve_targets([np.array([10, 6, 3, 1]), np.zeros(4)], 3)
    assert targets[0] == 3
    # greedy: one surplus station next to one deficit station gets evened out
    travel = np.ones((3, 3))
    assert list(greedy_routes(np.array([6, 0]), np.array([3, 3]), travel, 1, 20, 60)) == [3, 3]
    print("selftest ok")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
