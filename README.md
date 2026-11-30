# Cambridge Bluebikes rebalancing

How many bikes each Cambridge Bluebikes station should start the day with (targets), and how trucks should move bikes to get there, judged by replaying real trips. The write-up is `Bluebikes_Rebalancing_Report.docx`, and the background brief is `bluebikes-project-context.md`. This file explains how every number was produced.

## Files

| Path | What it is |
|---|---|
| `gbfs_logger.py`, `.github/workflows/log-gbfs.yml` | Data collection: station snapshots every 5 minutes |
| `data/station_status/`, `data/station_information/` | The logged snapshots (one CSV per day), committed by the GitHub Action |
| `demand.py` | Downloads monthly trip files; writes `data/demand_rates.csv` (exploratory hourly rates, not used by the model) |
| `rebalance.py` | The model: demand, failure curves, target MIP, routing MIP, greedy benchmark, trip-replay simulator, all experiments |
| `export_targets_and_curves.py` | Writes `outputs/targets.csv` and `outputs/failure_curves.csv` from the model's inputs |
| `outputs/` | The targets and failure curves as CSV (see below) |
| `results/` | One CSV per experiment from the final run (26 Nov); `results_run.log` is that run's summary |
| `results_nov20/`, `results_nov23/` | Earlier runs, kept for comparison |
| `check_rule_of_thumb.py` | Reruns the rule-of-thumb benchmark (`reset-rule`) and asserts about 725 failures a day |
| `notes/2026-11-29-overnight-audit/` | Audit of the report against the code and data, a debrief of suggested changes, the rule-of-thumb benchmark, and the check scripts used |

Not in git (too big, or regenerated): `data/trips/` (the Sep 2026 trip file alone is 133 MB) and `data/model_inputs.pkl`.

## Process

### 1. Data collection

- **Station snapshots (GBFS).** Bluebikes publishes live station status but keeps no history, so `gbfs_logger.py --regions 8` saves a snapshot of every Cambridge station (region 8) every 5 minutes. It records bikes available, docks available, and whether the station is installed, renting and returning. Logging started 17 Nov 2026. It runs as a GitHub Action, which commits to `data/station_status/YYYY-MM-DD.csv`; station coordinates and capacity go to `data/station_information/` once a day. GitHub's own 5-minute cron was unreliable, so each Action run loops for about 5.5 hours and then starts the next run.
- **Trips.** Bluebikes' public monthly trip files for Sep and Oct 2026. Download them with `python demand.py --months 202609-202610`, which saves them to `data/trips/`. Trip station IDs match the GBFS `short_name` (for example M32076).

### 2. Stations, days and the train/test split (`rebalance.py`: `load_*`, `build_inputs`)

- **Stations.** 101 Cambridge stations. Usable docks per station are the median over all snapshots of bikes available plus docks available, not the nominal `capacity`, which is wrong at about 88 stations system-wide.
- **Service day.** Runs from 3:00 a.m. to 3:00 a.m. The overnight truck shift is applied at 3 a.m.; only 0.6% of Cambridge pickups happen between 2 and 4 a.m.
- **Train/test split.** Train on service days 1 Sep to 17 Oct 2026; test on 18 to 31 Oct (14 days). Weekdays and weekends are modelled separately.
- **Fleet size.** 830 bikes: the median, over the logged 3 a.m. snapshots, of the total bikes at Cambridge stations. This is the budget for overnight targets. Thanksgiving and the day after are dropped from the logs.

### 3. Demand (`hourly_counts`, `stockout_correction`)

- **Counts.** Pickups and drop-offs per station, per service hour (0 to 23, where 0 means 3 a.m.), per training day.
- **Stockout correction.** Trip data only shows demand the station could serve: an empty station records no pickups, and a full one records no drop-offs. From the November GBFS logs we take, per station and hour, the share of time the station was empty (or full). Raw rates are multiplied by 1 / (share of time in stock), capped at 2, separately for weekdays and weekends.
  - This assumes November's stockout pattern holds in Sep to Oct, because logging started after the training months.
  - Curves built from corrected rates carry the suffix `-corrected`.

### 4. Failure curves (`failure_curve`, `failure_curves`)

For each station i, service hour h and starting inventory s (0 to docks), the curve F_i,h(s) is the expected number of failed rentals plus failed returns from hour h to the end of the service day.

- **The chain.** Within each hour the station is a birth-death chain. Pickups at rate λ_h remove a bike and drop-offs at rate μ_h add one. A pickup at 0 bikes is a failed rental; a drop-off at a full station is a failed return.
- **Exact per hour.** The expected failures during the hour, and the distribution of bikes at the end of it, come from one matrix exponential of the generator with an extra failure-counting column (the Van Loan block method).
- **Chaining the hours.** Hours are chained backwards from the end of the day: F_h = (failures within hour h) + P_h F_{h+1}.
- **Result.** An array of 25 rows × (docks + 1) per station; row 24 is 0.

There are three variants, each built from raw or corrected rates and for weekdays or weekends:

| Curve kind | Rates used |
|---|---|
| `deterministic` | Mean hourly rates over the training days of that type |
| `stochastic` | One curve per training day from that day's counts, then averaged. This keeps day-to-day variation that a curve of the mean rates loses. Main model. |
| `robust` | Worst case over the four corners of pickup ±20% and drop-off ±20% |

### 5. Targets (`solve_targets`)

- **The MIP.** A multiple-choice knapsack: choose exactly one inventory level s_i per station to minimise Σ_i F_i,h(s_i), subject to Σ_i s_i ≤ the bike budget. Each (station, level) pair is a binary variable. It is solved with `scipy.optimize.milp` (HiGHS).
- **Overnight targets** use the 3 a.m. curves (h = 0) and a budget of 830.
- **Midday targets** use the 10 a.m. curves (h = 7) and the bikes currently in the system as the budget.

`export_targets_and_curves.py` writes these out:

**`outputs/targets.csv`**: one row per station.
- `docks`.
- `observed_3am_median` and `observed_6am_weekday_median`: what the stations actually hold. The 6 a.m. figure is the "lyft" benchmark: Lyft's own morning levels.
- `half_full`: the naive benchmark.
- `target_<weekday|weekend>_<curve kind>`: the optimal 3 a.m. target, for all 12 combinations.

**`outputs/failure_curves.csv`**: one row per station, day type, curve kind, shift and bike count.
- The value is `expected_failures_rest_of_day` = F_i,h(bikes).
- Only the two shift hours the model uses are included: 3 a.m. (overnight) and 10 a.m. (midday).
- Summing a curve at the exported targets reproduces the MIP objective. For weekday `stochastic`, that is 1161.2 expected failures a day.

### 6. Moving the bikes

- **`reset`.** Unlimited trucks: inventory jumps to the targets at 3 a.m. This is the ceiling for a given set of targets.
- **`greedy-N`.** N trucks of 20 bikes. Each truck repeatedly drives to the nearest station above target, picks up its surplus, then drops it at the nearest station below target, until the 6-hour shift ends. `greedy-half` does the same toward half-full targets.
- **`mip-N`.** For each truck in turn, a selective pickup-and-delivery MIP that minimises the rest-of-day failure curves evaluated at the final inventories. It considers the 20 stations with the most to gain, visits each at most once, and returns to the depot within the shift.
  - Assumptions: the depot is at the stations' centroid; road distance is straight-line distance × 1.3; speeds are 25 km/h overnight and 15 km/h midday; each stop takes 4 minutes plus 0.5 minutes per bike.
  - A joint multi-truck MIP stalled the solver beyond 2 trucks, which is why trucks are solved one at a time.
- **`-plus-midday`.** Adds a 3-hour shift at 10 a.m.

### 7. Evaluation (`simulate`)

- **The replay.** Every policy is scored by replaying the 14 test days' real trips in time order. A pickup at an empty station fails and the trip disappears. A drop-off at a full station fails, and the rider docks at the nearest Cambridge station with space.
- **The score.** Total failures over the 14 days, also given per day.
- **Where results go.** Per-experiment CSVs are in `results/`, and the headline numbers are in `results_run.log`. For example:

| Policy | Failures over 14 days |
|---|---|
| Doing nothing | 11,643 |
| Rule-of-thumb start levels (`reset-rule`) | 10,147 (724.8 a day) |
| Stochastic targets (`reset-stochastic`) | 8,398, about 28% fewer than doing nothing |

Truck-limited versions fall in between.

The curves predict more failures than the replay shows: 1,161 a day expected under weekday `stochastic`, against about 600 a day replayed. Treat the curves as a ranking of inventory levels, not as a forecast.

## Reproduce

```bash
pip install numpy pandas scipy tzdata
python demand.py --months 202609-202610      # downloads the trip files into data/trips/
python rebalance.py                          # builds data/model_inputs.pkl, runs every experiment -> results/
python export_targets_and_curves.py          # -> outputs/targets.csv, outputs/failure_curves.csv
python rebalance.py --selftest
python check_rule_of_thumb.py
```

Note: the GBFS logs keep growing. A rerun uses every snapshot in `data/station_status/`, so the stockout correction, dock counts and 3 a.m. medians can move slightly from the 26 Nov results. Use the snapshots up to 26 Nov to match them exactly.
