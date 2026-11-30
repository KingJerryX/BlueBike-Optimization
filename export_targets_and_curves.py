"""Write the model's target inventories and failure curves to CSV, so they can be read without running the model.

    python rebalance.py               # builds data/model_inputs.pkl (needs the trip files and GBFS logs)
    python export_targets_and_curves.py

Reads data/model_inputs.pkl and writes:

    outputs/targets.csv         one row per Cambridge station: docks, the observed 3 a.m. and 6 a.m. medians,
                                the half-full benchmark, and the optimal 3 a.m. target for each day type x curve kind
                                (rebalance.solve_targets with the fleet's median overnight bike count as the budget)
    outputs/failure_curves.csv  one row per station x day type x curve kind x shift hour x bike count:
                                expected failed rentals + returns from that hour to the end of the service day
                                (rebalance.failure_curve). Only the two shift hours the model uses: 3 a.m. and 10 a.m.
"""
import pickle
from pathlib import Path

import pandas as pd

from rebalance import DAY_START_HOUR, MIDDAY, OVERNIGHT, at_hour, solve_targets

OUT = Path(__file__).parent / "outputs"
CURVE_KINDS = ("deterministic", "stochastic", "robust",
               "deterministic-corrected", "stochastic-corrected", "robust-corrected")
SHIFT_HOURS = {"overnight": OVERNIGHT["service_hour"], "midday": MIDDAY["service_hour"]}


def main():
    with open(Path(__file__).parent / "data" / "model_inputs.pkl", "rb") as f:
        inputs = pickle.load(f)
    stations, curves, total_bikes = inputs["stations"], inputs["curves"], inputs["total_bikes"]
    OUT.mkdir(exist_ok=True)

    targets = stations[["short_name", "name", "docks"]].copy()
    targets["observed_3am_median"] = inputs["start_inventory"]
    targets["observed_6am_weekday_median"] = inputs["lyft_morning"]
    targets["half_full"] = stations.docks.to_numpy() // 2
    for kind in ("weekday", "weekend"):
        for curve_kind in CURVE_KINDS:
            levels, expected = solve_targets(at_hour(curves[kind, curve_kind], SHIFT_HOURS["overnight"]), total_bikes)
            targets[f"target_{kind}_{curve_kind}"] = levels
            print(f"{kind:8} {curve_kind:24} {levels.sum():4} bikes placed, {expected:7.1f} expected failures/day")
    targets.to_csv(OUT / "targets.csv", index=False)

    rows = []
    for (kind, curve_kind), per_station in curves.items():
        for station, curve in zip(stations.itertuples(), per_station):
            for shift, hour in SHIFT_HOURS.items():
                for bikes, value in enumerate(curve[hour]):
                    rows.append((station.short_name, kind, curve_kind, shift,
                                 f"{(hour + DAY_START_HOUR) % 24:02d}:00", bikes, round(float(value), 4)))
    pd.DataFrame(rows, columns=["short_name", "day_type", "curve_kind", "shift", "clock_time", "bikes",
                                "expected_failures_rest_of_day"]).to_csv(OUT / "failure_curves.csv", index=False)
    print(f"total bikes budget {total_bikes}; wrote {len(targets)} stations and {len(rows)} curve points to {OUT}")


if __name__ == "__main__":
    main()
