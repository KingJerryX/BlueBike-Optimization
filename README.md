# Cambridge Bluebikes rebalancing

How many bikes each Cambridge Bluebikes station should start the day with (targets), and how trucks should move bikes to get there, judged by replaying real trips. The write-up is `Bluebikes_Rebalancing_Report.docx`, and the background brief is `bluebikes-project-context.md`. This file explains how every number was produced.

**Two runs exist.** `results/` is the current run (1 Dec), built on station snapshots from the same weeks as the trips. `results_nov25/` is the earlier run, built on our own November logs. The report and the audit notes were written from the earlier run, so their numbers differ slightly from `results/`; `notes/2026-12-01-fresh-look/compare_rebuild.json` lists both side by side.

## Files

| Path | What it is |
|---|---|
| `data/status_archive/` | Station snapshots for 11 Sep to 31 Oct 2026 from a public archive, about every 12 minutes. The model's source for station status; its README gives the source, gaps and checks |
| `gbfs_logger.py`, `.github/workflows/log-gbfs.yml` | Our own data collection: station snapshots every 5 minutes, from 17 Nov |
| `data/station_status/`, `data/station_information/` | The logged snapshots (one CSV per day), committed by the GitHub Action. The model takes station names and locations from `station_information`; `station_status` is only used in the November mode (see Reproduce) |
| `demand.py` | Downloads monthly trip files; writes `data/demand_rates.csv` (exploratory hourly rates, not used by the model) |
| `rebalance.py` | The model: demand, failure curves, target MIP, routing MIP, greedy benchmark, trip-replay simulator, all experiments |
| `export_targets_and_curves.py` | Writes `outputs/targets.csv` and `outputs/failure_curves.csv` from the model's inputs |
| `outputs/` | The targets and failure curves as CSV (see below) |
| `results/` | One CSV per experiment from the current run (1 Dec, Sep-Oct snapshot archive); `results_run.log` is that run's summary |
| `results_nov25/` | The earlier final run, built on the November logs through 25 Nov and training from 1 Sep. The report's numbers come from it |
| `results_nov20/`, `results_nov23/` | Earlier runs, kept for comparison |
| `check_rule_of_thumb.py` | Reruns the rule-of-thumb benchmark (`reset-rule`) and asserts about 720 failures a day |
| `notes/2026-11-29-overnight-audit/` | Audit of the report against the code and data, a debrief of suggested changes, the rule-of-thumb benchmark, and the check scripts used. Run against the results now in `results_nov25/` |
| `notes/2026-12-01-fresh-look/` | `archive_check.py` (is the snapshot archive usable?) and `compare_rebuild.py` (earlier run next to the current one), with their JSON results |

Not in git (too big, or regenerated): `data/trips/` (the Sep 2026 trip file alone is 133 MB), `data/model_inputs*.pkl`, and the archive's raw Parquet files (linked from `data/status_archive/README.md`).

## Process

### 1. Data collection

- **Station snapshots for Sep and Oct (public archive).** The [bike-sharing-history](https://github.com/MaxHalford/bike-sharing-history) project records the Bluebikes feed about every 12 minutes. `data/status_archive/cambridge_snapshots.csv.gz` holds its rows for the 101 Cambridge stations from 11 Sep to 31 Oct 2026, the same weeks as the trips. Between snapshots, station counts match the trip files within one bike in 96% of active intervals. The archive has no data before 9 Sep and gaps of hours on 30 Sep and 21 Oct.
- **Our own station snapshots (GBFS logger).** Bluebikes publishes live station status but keeps no history, so `gbfs_logger.py --regions 8` saves a snapshot of every Cambridge station (region 8) every 5 minutes. It records bikes available, docks available, and whether the station is installed, renting and returning. Logging started 17 Nov 2026, after the trip months, so the model no longer relies on it for station status. It runs as a GitHub Action, which commits to `data/station_status/YYYY-MM-DD.csv`; station coordinates and capacity go to `data/station_information/` once a day. GitHub's own 5-minute cron was unreliable, so each Action run loops for about 5.5 hours and then starts the next run.
- **Trips.** Bluebikes' public monthly trip files for Sep and Oct 2026. Download them with `python demand.py --months 202609-202610`, which saves them to `data/trips/`. Trip station IDs match the GBFS `short_name` (for example M32076).

### 2. Stations, days and the train/test split (`rebalance.py`: `load_*`, `build_inputs`)

- **Stations.** 101 Cambridge stations. Usable docks per station are the median over the training-period snapshots of bikes available plus docks available, not the nominal `capacity`, which is wrong at about 88 stations system-wide.
- **Service day.** Runs from 3:00 a.m. to 3:00 a.m. The overnight truck shift is applied at 3 a.m.; only 0.6% of Cambridge pickups happen between 2 and 4 a.m.
- **Train/test split.** Train on service days 11 Sep to 17 Oct 2026 (37 days: 26 weekdays, 11 weekend days); test on 18 to 31 Oct (14 days). Training starts on 11 Sep because that is the archive's first day with steady coverage. Weekdays and weekends are modelled separately.
- **No look-ahead.** Everything fitted from the snapshots (docks, fleet size, typical levels, stockout correction) uses only snapshots before 18 Oct.
- **Fleet size.** 830 bikes: the median, over the training-period 3 a.m. snapshots, of the total bikes available at Cambridge stations. This is the budget for overnight targets.
- **Real 3 a.m. inventory.** For each test day, the first snapshot between 3 and 4 a.m. gives the bikes actually at each station. It is the starting point for doing nothing and the `reset-actual` benchmark.

### 3. Demand (`hourly_counts`, `stockout_correction`)

- **Counts.** Pickups and drop-offs per station, per service hour (0 to 23, where 0 means 3 a.m.), per training day.
- **Stockout correction.** Trip data only shows demand the station could serve: an empty station records no pickups, and a full one records no drop-offs. From the training-period snapshots we take, per station and hour, the share of time the station was empty (or full). Raw rates are multiplied by 1 / (share of time in stock), capped at 2, separately for weekdays and weekends.
  - The shares come from the same weeks as the trips. On weekdays the correction raises pickups by 14% and drop-offs by 9%.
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
- `observed_3am_median` and `observed_6am_weekday_median`: what the stations actually held over the training period. The 6 a.m. figure is the "lyft" benchmark: the typical morning levels under the operator, Lyft.
- `half_full`: the naive benchmark.
- `target_<weekday|weekend>_<curve kind>`: the optimal 3 a.m. target, for all 12 combinations.

**`outputs/failure_curves.csv`**: one row per station, day type, curve kind, shift and bike count.
- The value is `expected_failures_rest_of_day` = F_i,h(bikes).
- Only the two shift hours the model uses are included: 3 a.m. (overnight) and 10 a.m. (midday).
- Summing a curve at the exported targets reproduces the MIP objective. For weekday `stochastic`, that is 1170.3 expected failures a day.

### 6. Moving the bikes

- **`reset`.** Unlimited trucks: inventory jumps to the targets at 3 a.m. This is the ceiling for a given set of targets. The benchmarks use the same jump to other levels: half full (`reset-half`), the rule of thumb (`reset-rule`), the typical 6 a.m. levels (`reset-lyft`) and each day's real 3 a.m. inventory (`reset-actual`).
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
| Doing nothing | 11,673 (833.8 a day) |
| Rule-of-thumb start levels (`reset-rule`) | 10,062 (718.7 a day) |
| Typical 6 a.m. levels (`reset-lyft`) | 9,077 (648.4 a day) |
| Stochastic targets (`reset-stochastic`) | 8,453 (603.8 a day), about 28% fewer than doing nothing |
| Real 3 a.m. inventory each day (`reset-actual`) | 8,329 (594.9 a day) |
| Two trucks, overnight and 10 a.m. (`mip-2-plus-midday`) | 7,693 (549.5 a day), 34% fewer than doing nothing |
| Stochastic targets at 3 a.m. and 10 a.m., unlimited trucks (`reset-stochastic-plus-midday`) | 6,852 (489.4 a day) |

Read `reset-actual` with care. The replayed trips are the ones that succeeded under the real inventory, so the replay favours it: a station that was really empty at 3 a.m. recorded no morning pickups and cannot fail. Our overnight targets tie it (better on 6 of 14 days); plans with a 10 a.m. shift beat it.

The curves predict more failures than the replay shows: 1,170 a day expected under weekday `stochastic`, against 774 a weekday replayed. Treat the curves as a ranking of inventory levels, not as a forecast.

## Reproduce

```bash
pip install numpy pandas scipy tzdata
python demand.py --months 202609-202610      # downloads the trip files into data/trips/
python rebalance.py --rerun                  # builds data/model_inputs.pkl, runs every experiment -> results/
python export_targets_and_curves.py          # -> outputs/targets.csv, outputs/failure_curves.csv
python rebalance.py --selftest
python check_rule_of_thumb.py
```

Notes:
- The snapshot file is fixed, so the inputs and every unlimited-truck experiment rerun to identical numbers. The truck-routing experiments (`mip-*`) stop each solve after 30 seconds, so their results can move slightly with machine speed.
- To rebuild on the November logs instead (the basis of `results_nov25/`), set `BLUEBIKES_STATUS=november`. That mode trains from 1 Sep and writes to `results_november/` and `data/model_inputs_november.pkl`. The logs keep growing, so it will not match `results_nov25/` exactly.
- Reading the archive's raw Parquet files (only `archive_check.py` does) also needs `pyarrow`.
