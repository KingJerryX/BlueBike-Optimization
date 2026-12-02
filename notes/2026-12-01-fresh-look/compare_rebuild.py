"""Old results (results_nov25/: November logs, train Sep 1-Oct 17) next to the rebuild (results/: Sep-Oct archive,
train Sep 11-Oct 17). Needs data/model_inputs_nov25.pkl, the pre-rebuild inputs, which is not in git.
Both replay the same 14 test days (Oct 18-31). Run: python notes/2026-12-01-fresh-look/compare_rebuild.py"""
import json, pickle
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[2]
old_in = pickle.load(open(ROOT / "data/model_inputs_nov25.pkl", "rb")); new_in = pickle.load(open(ROOT / "data/model_inputs.pkl", "rb"))
fails = lambda folder, name: (lambda r: (r.failed_rentals + r.failed_returns).to_numpy())(pd.read_csv(ROOT / folder / f"{name}.csv"))
weekend = np.array([d.weekday() >= 5 for d in new_in["test_days"]])
out = {"inputs": {}, "failures_per_day": {}, "paired_rebuild": {}}
for label, inp in (("old", old_in), ("rebuild", new_in)):
    wk = np.array([d.weekday() < 5 for d in inp["train_days"]])
    out["inputs"][label] = dict(train_days=len(inp["train_days"]), train_weekdays=int(wk.sum()), train_weekend_days=int((~wk).sum()),
                                bikes=inp["total_bikes"], docks=int(inp["stations"].docks.sum()),
                                start_inventory_sum=int(np.sum(inp["start_inventory"])), six_am_levels_sum=int(inp["lyft_morning"].sum()),
                                weekday_pickup_correction=round(float((inp["pickups"][wk].mean(0) * inp["pickup_factor"]).sum() / inp["pickups"][wk].mean(0).sum() - 1), 3),
                                weekday_dropoff_correction=round(float((inp["dropoffs"][wk].mean(0) * inp["dropoff_factor"]).sum() / inp["dropoffs"][wk].mean(0).sum() - 1), 3))
names = sorted(p.stem for p in (ROOT / "results").glob("*.csv") if not p.stem.endswith("-solver"))
for n in names:
    new = fails("results", n); old = fails("results_nov25", n) if (ROOT / "results_nov25" / f"{n}.csv").exists() else None
    out["failures_per_day"][n] = dict(rebuild=round(new.mean(), 1), weekday=round(new[~weekend].mean(), 1), weekend=round(new[weekend].mean(), 1),
                                      old=None if old is None else round(old.mean(), 1))
for a, b in (("reset-stochastic", "reset-actual"), ("reset-stochastic", "reset-lyft"), ("reset-stochastic", "none"),
             ("reset-stochastic", "reset-rule"), ("reset-stochastic", "reset-deterministic"), ("reset-stochastic-corrected", "reset-stochastic"),
             ("reset-stochastic-plus-midday", "reset-actual"), ("mip-2-plus-midday", "reset-actual"), ("mip-2", "reset-actual")):
    if a in names and b in names:
        d = fails("results", a) - fails("results", b)
        out["paired_rebuild"][f"{a} vs {b}"] = dict(a_better_days=int((d < 0).sum()), b_better_days=int((d > 0).sum()), mean_diff=round(d.mean(), 1),
                                                    weekday_diff=round(d[~weekend].mean(), 1), weekend_diff=round(d[weekend].mean(), 1))
t_old = old_in["curves"]["weekday", "stochastic"]; t_new = new_in["curves"]["weekday", "stochastic"]
out["missing_experiments"] = sorted(set(p.stem for p in (ROOT / "results_nov25").glob("*.csv") if not p.stem.endswith("-solver")) - set(names))
json.dump(out, open(Path(__file__).with_name("compare_rebuild.json"), "w"), indent=1)
print(json.dumps(out["inputs"], indent=1))
for n, v in sorted(out["failures_per_day"].items(), key=lambda kv: kv[1]["rebuild"]):
    print(f"{n:42s} rebuild {v['rebuild']:7.1f}  (weekday {v['weekday']:7.1f}, weekend {v['weekend']:6.1f})   old {v['old']}")
for k, v in out["paired_rebuild"].items(): print(k, v)
print("not finished yet:", out["missing_experiments"])
