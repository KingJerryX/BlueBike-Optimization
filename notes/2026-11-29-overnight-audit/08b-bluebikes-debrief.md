Updated 29 Nov: headline kept at 28% per your decision; other baselines moved to the body.

# Bluebikes report debrief: what would change and why it is better

Your request: "prepare a full report in the morning debriefing on what changed and why it's better than before." Read this first: nothing has been changed yet. The docx, the repo, Drive and git are untouched. Every change below is a proposal with paste-ready text in 08-bluebikes-audit.md (tags E1 to E13, mismatches M1 to M12). The debrief describes the report as it would read once you paste them in.

## Summary (5 lines)
1. The report was already strong on structure; the changes fix twelve wrong or stale numbers.
2. The headline stays at "28% fewer failures than no rebalancing". The 17.2% vs a simple rule of thumb and 5% vs today's 6 a.m. levels (a tie on weekdays) move into the body of section 5.
3. A new, solver-free benchmark (rule of thumb: 724.8 failures a day) shows what the optimization adds over a smart planner.
4. The recommendations get more honest and sharper: midday timing is the proven weekday win, weekend levels are the proven targets win, and the nightly checklist claim is corrected.
5. Page count stays within 10 if the cuts in the audit are applied (about +0.7 page of additions).

## Change by change
Format: before, after, criterion served, why it is better. Criteria are the five graded ones (C1 to C5) plus the extras in memory (A1 impact framing, A2 pages, A3 ownership wording, A5 limits).

### E1. Summary paragraph (C2, A1)
- Before: led with "832 failures a day without rebalancing" and "28% fewer" for optimized targets; half full as the only other benchmark; midday result stated against no rebalancing only.
- After: the summary keeps the 28% headline (600 vs 832 with no rebalancing) and drops the rule-of-thumb and today's-levels figures from it. A new opening paragraph in section 5 (E1b) states all three comparisons: 28% vs none, 17.2% vs the rule of thumb (724.8), and 5% vs today's 6 a.m. levels (634), with the weekday tie (769 vs 761) and weekend win (178 vs 315). The two-truck midday plan's 12% vs today's levels is also stated there, noting that today's levels assume unlimited trucks.
- Why better: the summary stays a clean, readable headline, which is what you decided. The harder comparisons are still in the report, in the section where the weekday / weekend split is explained, so a reader who checks the summary against the results finds the full picture in one place. The midday finding still beats the realistic baseline on all 10 test weekdays, and that claim now sits in the body with its context.

### E2. Section 1 ownership sentence (A3)
- Before: "...they hire Lyft under contract to run it day to day; Lyft operates the system but does not own it."
- After: "Bluebikes is owned by 13 Boston-area municipalities, including the City of Cambridge. They contract an operator (currently Lyft) to run it day to day."
- Why better: you have corrected Lyft wording twice, and the second time the text was factually correct but still read as crediting Lyft. The old sentence names Lyft twice and spends a clause denying ownership, which puts Lyft in the subject position. The new one leads with the owners and names Lyft once, in the form your notes specify.

### E3. Two rows added to the complexity table (C1)
- Before: six simplifications; nothing on Bike Angels, the operator's own truck moves, or holidays.
- After: two more rows. One says Bike Angels and operator truck moves are not modeled and the status quo is a proxy. One says Labor Day and Oct 12 count as weekdays (true in the code).
- Why better: the criterion rewards translating real complexity into a model and being explicit about what was simplified. These are the two largest unmodeled pieces; stating them first is stronger than a reader finding them. Cost: two table lines.

### E4. Benchmarks list (C2)
- Before: no rebalancing; half full; greedy; current levels. No statement that half full needs 948 bikes where 830 exist (that appears only later, in a finding).
- After: each benchmark has a one-line purpose; half full gets a feasible twin (830 bikes spread at 42%, 929 failures a day, still worse than doing nothing); a rule of thumb is added (25% full at morning destinations, 75% at morning origins, scaled to 830).
- Why better: it removes the "half full is a strawman because it is impossible on the bike count" objection with data, and adds a baseline that is truly implementable without optimization, which is exactly what the criterion asks for. The rule of thumb is also the benchmark a planner would reach for after being told half full is wrong.

### E5. Target table rows, weekday / weekend table, and column rename (C2, C4)
- Before: one table, all 14 days pooled; column called "Trips with a failure" (it is failures per rental or return attempt).
- After: two new rows (feasible half full 929, rule of thumb 724.8); a second small table splitting weekdays (10 days) from weekends (4 days); a paragraph explaining that optimized levels tie today's on weekdays (769 vs 761) and win on weekends (178 vs 315), while the 10 a.m. reset wins on every test weekday (605) and two trucks win on 8 of 10 (710).
- Why better: the pooled number hid that the target gain over the status quo is a weekend effect (partly because the benchmark reuses weekday levels all week). Readers who discover that later lose trust in the rest. The split makes the report the one to say it, and it reframes the strongest finding correctly: timing, not placement. The renamed column is accurate (the denominator is 147,850 attempts, not trips).

### E6. "Today's levels are close in total but differ in shape" bullet (C2)
- Before: said the 6 a.m. levels caused 6% more failures, with details on ten stations, and no mention that weekdays tie.
- After: adds the weekday split of failure types (557 returns / 212 rentals for ours, 455 / 306 for today's; totals 769 and 761).
- Why better: it gives the qualitative comparison its mechanism (ours swaps failed rentals for failed returns on weekdays) instead of implying ours is simply better.

### E7. "Docks, not bikes" bullet (M1, M12)
- Before: 80% bikes = 667 bikes, 596 failures; 120% = 646. Section 6 later said 589 and 635.
- After: 664 bikes and 589 failures; 120% = 996 bikes, 635; adds that failed rentals rise (187 to 265) while failed returns fall (413 to 324). "cut failures further" becomes "did not raise failures".
- Why better: the section 5 numbers were stale and contradicted section 6. The new figures match the results files. The claim is also weaker and more defensible: 589 vs 600 is a 2% gap inside day-to-day noise, so "no worse" is the supportable statement.

### E8. Stockout correction paragraph and weekday drop-off figure (M2, M3)
- Before: "Every model did worse with the stockout correction"; weekday drop-offs raised 13%.
- After: "Four of five models did worse"; robust targets improved (727 vs 743) but still lost to uncorrected stochastic (600); weekday drop-offs raised 11%.
- Why better: "every" is false (one pair goes the other way) and a single counterexample in the results files would undercut a section that is otherwise careful. The conclusion (use uncorrected demand) does not change. The 11% is what the code produces.

### E9. Routing solver paragraph and break-even sentence (M4, M7)
- Before: overnight "86% to 100%" proven in "4 to 10 seconds"; midday "about half (46% to 50%)" proven, median gap 0.9% to 2.6%; break-even at "about 16 failures".
- After: overnight 79% to 100% in 3 to 9 seconds; midday: 0 of 14 one-truck solves and 1 of 28 two-truck solves proven within 1%, median gap 11% and 6%, and 8 of 42 solves returned no plan; break-even about 15.
- Why better: the old midday statistics pooled overnight and midday solves, which made the hard problem look half solved. The real position is that the midday plans are good but unproven, and some trucks sat idle when the solver found nothing. That is the kind of result a careful reader of the code would find; stating it makes the 560-a-day result more credible, since it is then a lower bound on what a better solver could do. The 15 matches section 6.

### E10. "What each layer of modeling adds" table (C3)
- Before: eight rows; no comparison of the target MIP against a simple rule; the today's-levels row said "Modest: 5% fewer failures" for all days.
- After: a ninth row (rule of thumb 724.8 to optimized 600, 17.2% fewer); the today's-levels row says "none on weekdays, 43% fewer on weekends"; the scenario-curve row says better on 11 of 14 days; the greedy-vs-MIP row says better on 14 of 14 days.
- Why better: this table is what C3 grades ("show the benefit of complex methods over simpler ones"). The new row is the missing comparison for the target model itself. The day counts add the spread that 14-day averages lack.

### E11. Section 6 recommendations and rider-terms paragraph (C4, A1, A5)
- Before: nightly checklist is "low-cost" because today's levels are "within 7% of our targets" (no source); 80% bikes "cut failures further"; rider counts of "about 240" and "about 290"; limits mentioned only as simulator caveats.
- After: checklist recommended with separate weekday and weekend levels; text says weekday gain is not in the checklist but in the midday pass; rider counts 230 and 270 against no rebalancing, 70 against today's levels; limits sentence lists Bike Angels, operator truck moves, weather, November-to-October carry-over, and unproven midday plans.
- Why better: the old checklist claim is not supported by the results (the targets tie weekday levels), and a grader checking recommendations against the data would catch it. The new version still departs from the baseline (weekend levels, midday pass, no half full, docks before bikes), which is what C4 requires, and every figure has a source. "About 70 a day against today's levels" is the number a decision-maker should hold, and it was missing.

### E12. One sentence on what is new (C5)
- Before: nothing stated what is novel.
- After: one sentence in section 4 naming two features: an inventory history built by the team because trip files cannot show station stock, and exact failure curves instead of a balance target.
- Why better: creativity is a graded criterion, and the report has real novelty (the logger, the censored-demand correction, the exact birth-death curves) that a reader skims past without a pointer. One sentence, about two lines of space.

### E13. Figure 2 caption (M8)
- Before: one truck on both shifts "lands below" the four-truck line.
- After: "lands on the same line (615 vs 613) with 15 fewer truck-hours."
- Why better: 615 is not below 613. The figure title already says "matches", so the caption now agrees with both the chart and the table.

## Not in the E-list but worth knowing
- M5 (240 and 290 to 230 and 270) and M6 (the unsourced "7%") are inside E11. M9 (172 vs 170 jumps), M10 (1,058 vs 1,057) are rounding or definition and can be left.
- The byline "@jerry" looks like a handle; check what the course wants.
- Code rename (reset-lyft to reset-current) is suggested for the same reason as E2 and has not been done.

## Overall before and after

| Criterion | Before | After |
|---|---|---|
| C1 Complexity to model | Meets | Meets, with the two largest unmodeled pieces stated |
| C2 Benchmarks, quantitative and qualitative | Meets on paper; headline used the weakest baseline; half full infeasible on bikes; no rule benchmark; status quo ties on weekdays unsaid | Meets with rigor: four implementable benchmarks plus a feasible half full; headline kept at 28% vs no rebalancing, with the three-baseline comparison in the body; weekday / weekend split; day counts |
| C3 Complex over simple | Meets for routing and scenarios; thin for the target MIP | Meets; the target MIP is compared with a rule of thumb (17.2% fewer), and the midday MIP is flagged as unproven |
| C4 Recommendations differ from baseline | Meets; checklist claim unsupported | Meets; checklist claim corrected, weekend levels added, midday timing emphasized |
| C5 Creativity | Meets, unstated | Meets, stated in one sentence |
| A1 Impact framing | Meets; numbers off by 10 to 20 | Meets; numbers match; adds the 70-a-day figure vs today's levels |
| A2 Pages | 9 | Expected 9 to 10 with the audit's cuts; recount in Google Docs |
| A3 Ownership wording | Section 1 risky, section 6 fine | Both in the preferred form |
| A5 Limits | Thin | One paragraph, five named limits |
| Number accuracy | 12 mismatches | 0 known |

Net assessment. Before: a well-structured, honest report whose headline and a few figures leaned on the weakest baseline and on stale numbers, with one recommendation the data did not support. After: the same structure and findings, with a summary headline (28% against no rebalancing) that is kept, with the rule-of-thumb and today's-levels comparisons stated in the body, a solver-free benchmark that shows what the optimization adds, an accurate account of where the gain lives (midday timing everywhere; placement mainly on weekends), and numbers that match the results files. The risk that remains is sample size: 14 test days, 10 of them weekdays, and a status-quo proxy from November. The report should keep saying that, and it is the first thing to fix when November trips arrive around Dec 5.

## What I ran to check (all read-only against your project)
Scripts are in 08-support (copies of scratch scripts; they import rebalance.py and load data/model_inputs.pkl but write nothing into the project): result and marginal checks, input and target checks, logger statistics, day-type and solver splits, paired-day comparisons, and the rule-of-thumb benchmark. The new benchmark figures (724.8, 669, 929) come from running the repo's own simulator on the rule levels; the three repo benchmarks it also reran matched the results files to the failure (633.6, 1,034.2, 599.9).

## Round 2 (row 8c): rule-of-thumb benchmark confirmed
- The rule-of-thumb benchmark (25% / 75% by morning net flow, 830 bikes) is now in rebalance.py as experiment `reset-rule`, on branch `overnight/2026-11-29-rule-of-thumb` (worktree `bluebike-wt`, commit 6a06f0a). Main was not touched.
- Rerun through the repo's own `run_experiment`: 10,147 failures in 14 days = **724.8 a day, confirmed**. The audit now uses 724.8 and "17.2% fewer than the rule of thumb" (600 vs 724.8).
- An assert check (`check_rule_of_thumb.py`) fails if the figure leaves 715 to 735. Details in 08c-bluebikes-benchmark.md.
