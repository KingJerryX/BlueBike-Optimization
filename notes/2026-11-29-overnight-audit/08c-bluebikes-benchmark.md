# Row 8c: rule-of-thumb benchmark added to BlueBike Opt and rerun

Summary
1. Added the rule-of-thumb start-level benchmark to rebalance.py as experiment `reset-rule` (35 lines added across two files) on a new branch, in a worktree. Main is untouched.
2. Rerun of that one experiment: 10,147 failures over the 14 test days = 724.8 per day. The audit's 725 is confirmed; no correction needed.
3. An assert-based check (`check_rule_of_thumb.py`) reruns it and fails outside 715 to 735 per day, or if optimized (about 600) is not more than 15% better.
4. Committed as 6a06f0a on `overnight/2026-11-29-rule-of-thumb`. Nothing pushed, pulled, fetched or merged. Docx, Drive and the original folder were not edited.
5. Research only, not financial advice (not applicable here; this is a bike-share operations model).

## Findings
- Branch: `overnight/2026-11-29-rule-of-thumb`, worktree `C:/Users/start/Desktop/Projects/Overnight/2026-11-29/bluebike-wt`, cut from local main (which is ahead 2, behind 585 of origin; not synced, per instruction).
- Change in `rebalance.py` (smallest version): a `rule_levels(inputs)` function (weekday net dropoffs minus pickups over service hours 4 to 6; threshold 2 bikes; 0.25 / 0.5 / 0.75 full; scaled to total bikes with floor plus largest remainder), one `if curve_kind == "rule"` line in the `reset` branch of `make_policy`, and `"reset-rule"` in EXPERIMENTS. It reads `pickups`, `dropoffs` and `train_days` already stored in model_inputs.pkl, so `build_inputs` and the pickle did not need to change (simpler than the audit's section 5 suggestion of adding `rule_levels` in `build_inputs`).
- Rerun method: the pickle is gitignored, so the check points `rb.DATA` at the original `BlueBike Opt/data` folder (read only) and sends the CSV to a temp directory instead of the tracked `results/`. I did not run `main()`, which would have rewritten the original pickle.
- Result: reset-rule = 10,147 failures / 14 days = 724.8 a day. Matches the standalone script (725) and the audit table. Optimized stochastic (600) is 17.2% better than this: 1 - 600/724.8 = 17.2%.
- `python rebalance.py --selftest` still passes.
- Caveat: the 25 / 75 thresholds were fixed before seeing results; 10 / 90 and a 1-bike threshold were tried afterwards (see audit), so 25 / 75 remains the main row.
- Line endings: git warns LF will become CRLF on touch (repo setting); the diff is only the 35 added lines.

Sources (local, 2026-11-29): 08-bluebikes-audit.md, 08b-bluebikes-debrief.md, 08-support/new_baselines_rule_of_thumb.py, BlueBike Opt/rebalance.py.

## Next steps
1. Review the branch (`git -C bluebike-wt show 6a06f0a`) and merge or cherry-pick it into main yourself once main is synced with origin (585 commits behind, so expect conflicts in rebalance.py).
2. Run `python rebalance.py` for the full set only when you want `results/reset-rule.csv` saved; the check deliberately does not write there.
3. Cite 725 a day (17% fewer failures with optimized targets) in the report items E1, E4, E5 and E10 from the audit.
4. Rename `reset-lyft` / `lyft_morning` to `current` (audit next step 4).
5. Re-estimate after November trips arrive (about Dec 5).

## Verification
- Files: all five listed files exist and are non-empty.
- Git: branch overnight/2026-11-29-rule-of-thumb and commit 6a06f0a exist; worktree clean; the commit applies cleanly (git apply --check) to a scratch copy of its parent ea84be8. Remote is only a configured URL; no push evidence. The original BlueBike Opt folder has no changes.
- Reran: `python -E -P check_rule_of_thumb.py "C:/Users/start/Desktop/Projects/BlueBike Opt/data"` gives 10147 failures / 14 days = 724.8/day, ok. `rebalance.py --selftest` ok. No hardcoded keys.
- Correction: the check needs the data folder path as an argument. Run without it, the worktree has no gitignored data/model_inputs.pkl and it raises FileNotFoundError. (Findings above omitted this.)
- Not checked: no web sources were cited; the 725 audit figure was confirmed only by the rerun, not against the audit file itself.
