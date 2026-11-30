Updated 29 Nov: headline kept at 28% per your decision; other baselines moved to the body.

# Bluebikes report audit (row 8)

Audited: Bluebikes_Rebalancing_Report.docx (read only, text pulled from word/document.xml), against the memory criteria, rebalance.py, demand.py, data/ and results/ (the Nov 26 run; results_run.log matches). Date of audit: 2026-11-29. Nothing was edited (docx, repo, Drive, git all untouched).

## Summary (5 lines)
1. The report meets every assessment criterion on structure: the complexity table, the "what each layer adds" table, four benchmarks, the reversal-style impact section, and 9 pages.
2. Most numbers check out against the results files (832, 600, 1,034, 560, 613 vs 615, 758 vs 658, all table rows, 101 stations, 1,959 docks, 830 bikes, 103,445 test trips, 13.3% / 5.9% empty / full).
3. Twelve numeric or wording mismatches (M1 to M12) need fixing, the worst being: section 5 quotes 596 / 646 failures for the 80% / 120% bike tests (results say 589 / 635), "every model did worse with the correction" (robust did better), and the midday solver statistics (pooled with overnight, real midday gap is far larger).
4. The one finding that changes the story: against today's 6 a.m. levels, optimized starting levels tie on weekdays (769 vs 761, better on 3 of 10 days) and win only on weekends (178 vs 315). The headline "28% fewer" is against "no rebalancing", the weakest baseline. Midday timing is the robust win (all 10 weekdays).
5. Missing: a simple rule-of-thumb benchmark that needs no solver. I ran one (starts morning destinations 25% full, origins 75% full): 724.8 failures a day, so the optimized targets (600) are 17.2% better than it. Paste-ready text and the reproducing script are below.

## 1. Number check: every figure in the report against results and code

Verified correct (examples; I checked all table cells):
- Section 5 target table, every row: failures, failed returns, % of attempts, % vs none. "Trips with a failure" is really failures divided by rentals plus returns (147,850 events), not by trips. See M11.
- Truck table: 174, 254, 305, 326, 220, 340 bikes moved; 28.9, 16.3, 12.1, 9.1, 24.1, 15.1 failures avoided per truck-hour; 3.7 for the second overnight truck, 14.5 for the midday add-on.
- Greedy vs MIP: 758 / 658, 651 / 636, 647 / 614, 620 / 613, midday 620 / 560. Capacity 631 / 636 / 634.
- Data: 5,500 rentals a day (5,482 training, 5,459 all days), 47 training days (34 weekday, 13 weekend), 14 test days, 103,445 test trips, 456,047 Cambridge trips, 2,456 snapshots, 2,060 binaries (1,959 + 101), 948 bikes for half full, 830 bikes at 3 a.m., 0.6% of pickups 2 to 4 a.m. (0.56%).
- Logs: 13.3% / 5.9% empty / full on weekdays, 10.5% / 3.8% on weekend, 15% empty 2 to 4 p.m. on the weekend, 81 stations ever empty, 83 ever full, 21.1% empty at 4 a.m. and 14.5% full at 10 a.m. (figure 1), overnight bike count 700 to 900.
- Targets vs today: about 140 bikes a night (138), 40 stations change by 3 or more, ten biggest net-arrival stations 0% vs 3% full (0.4% vs 2.7%), ten biggest net-departure stations 96% vs 75% full.
- Weekday pickup correction 16% (15.6%), weekend pickups 14% (13.7%), weekend drop-offs 7% (6.5%).
- Summary: 28% (27.9%), 33% (32.7%), 24% worse (24.3%), 42% (41.8%).

Mismatches (M1 to M12). Paste-ready fixes are in section 3 under the same tags.

| Tag | Where | Report says | Results / code say |
|---|---|---|---|
| M1 | Sec 5, "Docks, not bikes" bullet | 80% = 667 bikes, 596 failures; 120% = 646 failures | 80% = int(830 x 0.8) = 664 bikes, 589 failures; 120% = 996 bikes, 635 failures. Section 6 already says 589 and 635, so the report contradicts itself. |
| M2 | Sec 5, "What the stockout correction did" | "Every model did worse with the stockout correction" | Four of five pairs are worse. Robust got better: 727 corrected vs 743 uncorrected. |
| M3 | Sec 3, correction paragraph | weekday drop-offs +13% | 11.1% (demand-weighted, weekday training days). Pickups 15.6% match. I could not reproduce 13% under any weighting I tried (all days 10.9%). |
| M4 | Sec 5, break-even sentence | "avoiding about 16 failures" per truck-hour | 14.5 (sec 5 bullet says 14.5, sec 6 says about 15). |
| M5 | Sec 6, rider terms | targets avoid "about 240" failed trips a day; two trucks with midday "about 290" | 832 - 600 = 232; 832 - 560 = 272. Use "about 230" and "about 270". |
| M6 | Sec 6, checklist bullet | today's 6 a.m. levels are "within 7% of our targets" | No source for 7%. Totals: 786 vs 830 bikes (5% fewer). Placement: 138 bikes move (17% of 830), 40 stations by 3 or more. The sentence also conflicts with sec 5 ("5% fewer failures" and "6% more"). |
| M7 | Sec 5, "routing MIP is fast enough" | overnight proven 86% to 100%, 4 to 10 s; midday about half proven (46% to 50%), median gap 0.9% to 2.6% | Overnight runs: 79% (mip-1) to 100% (capacity 30) proven, 3.2 to 9.4 s average. The 46% / 48% figures are the pooled overnight + midday files. Split by shift, midday: 0 of 14 (1 truck) and 1 of 28 (2 trucks) proven within 1%; median gap 10.7% and 5.6%; 30 s limit hit on almost every solve; 1 and 7 solves returned no plan, and in code a failed solve leaves the truck idle. |
| M8 | Fig 2 caption | 1 truck on both shifts "lands below" the 4-truck line | 615 vs 613. It matches, it does not land below. The chart title says "matches". |
| M9 | Sec 2, jumps | "172 jumps of 6 or more bikes in one 5-minute snapshot" | I count 170 (consecutive snapshots, absolute change 6 or more; 102 up, 68 down). Definition-dependent; cluster hours match (8 a.m., noon, 4 to 7 p.m.). Low priority. |
| M10 | Sec 3, Ames St | 1,058 more bikes in than out in October | 1,057 by calendar month of start / end time. Rounding, ignore or say "about 1,060". |
| M11 | Sec 5 table header | "Trips with a failure" | Column is failures per rental or return attempt. A trip has two attempts. Rename "Failures per rental or return attempt". |
| M12 | Sec 6, 80% bikes bullet | "Running the same plan with 20% fewer bikes cut failures further" | 589 vs 600 is 2%, inside day-to-day noise, and the mix changes: failed rentals 187 to 265, failed returns 413 to 324. Say "did not raise failures". |

Also noted, not errors: "stochastic beats deterministic by 2%" is 1.6% and holds on 11 of 14 days (paired t about 3.0). The heading byline "@jerry" is a handle, not a name; check what the course wants.

## 2. Verdict per criterion

Criteria from report-assessment-criteria.md (pasted by the user 2026-11-28), plus the assignment list in bluebikes-project-context.md and the limits in the memory files.

| # | Criterion | Verdict |
|---|---|---|
| C1 | Translate real-world complexities into an optimization problem; simplified variants welcome | Meets. Two small additions suggested. |
| C2 | Benchmarks implementable without optimization; compare quantitatively and qualitatively | Meets on structure, thin on rigor. Four benchmarks exist, but the headline uses the weakest, half full is infeasible on bikes, there is no simple-rule benchmark, and the status-quo proxy ties on weekdays. |
| C3 | Complex methods show benefit over simpler ones | Meets for routing (MIP vs greedy) and for scenarios; thin for the target MIP itself (no comparison with a rule of thumb). |
| C4 | Recommendations that depart from the baseline decisions | Meets. Three reversals. One needs repair (the nightly checklist claim) and one is worth adding (weekend levels). |
| C5 | Creativity and new application areas | Meets, but under-claimed. |
| A1 | Impact section keeps the "reverse what a planner would do" framing | Meets. Numbers need M5, M6, M12. |
| A2 | Page limit 5 to 10 (9 on 2026-11-28 in Google Docs) | Meets today. The edits below add about 0.7 page; offsets listed in section 4. Recheck in Google Docs, Tools > Word count. |
| A3 | Ownership wording (13 municipalities own it; Lyft operates under contract) | Mostly meets. Section 1 names Lyft twice in one sentence and uses a "does not own it" clause, which is the pattern the user keeps reading as crediting Lyft. Section 6 is in the preferred form. Fix E2. |
| A4 | Assignment list (problem, methods, computational results, benchmarks, recommendations to a decision-maker) | Meets. |
| A5 | Limitations (Bike Angels, assumed fleet, correction needs logger time) | Thin. Bike Angels appears only as future work; no single limits paragraph. Fix E13. |

### C1. Complexity to optimization problem: meets
Evidence: section 4 table has six rows (demand shifts, non-convex failure curve, station interaction, joint routing, unrecorded demand, unpublished truck operations), each with "how we simplified" and "what it costs". Exact birth-death failure curves via matrix exponential, multiple-choice knapsack MIP, selective pickup-and-delivery MIP, trucks planned in sequence because the joint model stalls HiGHS (ponytail comment in code confirms). The simulator keeps detail the models drop (rerouted returns).
Thin spots: holidays count as weekdays (demand.py `day_type`, Sep 7 and Oct 12 are in training), Bike Angels and the operator's own trucks are not modeled, and start levels come from November. Add rows E3 (below).

### C2. Benchmarks: meets, but fragile
Evidence for: no rebalancing (832), half full (1,034, with unlimited and greedy trucks), greedy nearest-surplus (758 to 620), current 6 a.m. levels (634). The qualitative comparison exists (the ten stations, where today's levels differ in shape).
Weaknesses, all verified:
1. The summary leads with "28% fewer" against no rebalancing. The operator does rebalance by day (the report says so in section 2). Against the realistic baseline, today's 6 a.m. levels, the overnight targets are 5.3% better, 7 of 14 days, paired t = 1.56, not significant. On the 10 weekdays 769 vs 761 (better on 3 of 10); on the 4 weekend days 178 vs 315 (better on 4 of 4). The weekend gap is partly an artifact: `reset-lyft` applies the weekday 6 a.m. median to every day (code: `inputs["lyft_morning"]` has no day-type switch).
2. Half full needs 948 bikes of 830, so it is partly a bike-supply artifact. A feasible version (830 bikes spread at 42% of docks each) gives 929 a day, still worse than no rebalancing, so the conclusion holds. Say so; it closes the "strawman" objection.
3. No simple rule benchmark. A planner without a solver would not fill to half; they would put bikes where the morning flow starts. I ran it (script in 08-support): stations with net morning arrivals (7 to 10 a.m., more than 2 bikes) start 25% full, net departures 75% full, others half, scaled to 830 bikes: 724.8 a day (12.8% better than none, 6.9% of attempts fail). A stronger 10% / 90% version: 669 a day. Optimized stochastic targets: 600, so 17.2% and 10% fewer failures. That is the comparison C3 asks for.
4. Statistical weight: 14 days, no day-level spread shown. Add paired-day counts (done in E5).
5. Today's levels are the November 6 a.m. median, applied to October trips. It is a proxy (the report says so in section 7). Keep that caveat next to the number.
Fixes: E1, E3, E4, E5.

### C3. Complex over simple: meets for routing, thin for targets
Evidence for: "What each layer adds" table compares eight pairs including negative results (robust, correction), so it is honest. MIP vs greedy: 14 of 14 days better with one truck (mean 100 a day), 12 of 14 with two midday trucks (mean 60 a day). Stochastic vs deterministic: 11 of 14 days.
Thin: the table has "half full vs optimized" (a weak simple choice) and "today's levels vs optimized" but no "rule of thumb vs optimized". Also the midday MIP is not proven optimal (M7); the report's claim that the MIP "earns its place" in the 3-hour shift is still true on outcome (560 vs 620, 12 of 14 days) but should say the plans are feasible, not proven optimal, and that 8 of 42 midday solves produced no plan. Fixes: E6, E9.

### C4. Recommendations that depart from the baseline: meets
Evidence: section 6 gives three explicit reversals (aim half full, add overnight trucks, buy bikes) plus shift hours to midday and a nightly checklist.
Repair: the checklist bullet says low cost and "within 7%", but on weekdays the targets tie today's levels. The honest version: weekday overnight targets add little; midday timing and weekend levels carry the gain. Add weekend levels as a recommendation (hedged: we logged one weekend). Fix: E10, E11.

### C5. Creativity: meets, under-claimed
Evidence: building the logger because no archive exists, exact failure curves feeding a knapsack, the finding that one truck on two shifts matches four on one, the reported negative results. The text never says what is new. One sentence in section 4 fixes it: E12.

## 3. Paste-ready edits

Each edit lists section, old text, new text. Replace only the quoted span. Numbers are verified unless marked.

### E1. Summary (C2, A1)
Old:
> Without rebalancing, riders hit 832 failures a day. Starting each day at our optimized targets cuts that to 600 (28% fewer), while filling every station half full makes things worse (1,034). The biggest operational lever is timing: one truck that works a 6-hour night shift plus a 3-hour midday shift does as well as four overnight-only trucks, and two such trucks reach 560 failures a day (33% fewer than no rebalancing). Most of the gain comes from the right objective and timing; the heavier extensions we tried (robust targets, a stockout correction) did not help.

New:
> Without rebalancing, riders hit 832 failures a day. Filling every station half full makes things worse (1,034). Starting each day at our optimized targets cuts that to 600, 28% fewer failures than no rebalancing. The biggest operational lever is timing: one truck that works a 6-hour night shift plus a 3-hour midday shift does as well as four overnight-only trucks, and two such trucks reach 560 failures a day, 33% fewer than no rebalancing. Most of the gain comes from the right objective and timing; the heavier extensions we tried (robust targets, a stockout correction) did not help.

Check: 1 - 600/724.8 = 17.2%; 1 - 600/634 = 5.3%; 1 - 560/634 = 11.6%.
Page cost: about 3 lines.

### E1b. Section 5, opening paragraph: three-baseline comparison (moved out of the summary, E1)
Add as the first paragraph of section 5, before the target table:
> Against three baselines, the optimized targets (600 failures a day) are 28% fewer than no rebalancing (832), 17.2% fewer than the rule of thumb (724.8), and 5% fewer than today's 6 a.m. levels (634). The 5% is not spread evenly: on the 10 weekdays the two tie (769 vs 761), and the gain comes from the 4 weekend days (178 vs 315). The two-truck midday plan (560 a day) is 33% fewer than no rebalancing and 12% fewer than today's levels, even though today's levels assume unlimited trucks.
Check: same figures as E1 above; no new numbers.

### E2. Section 1 ownership sentence (A3)
Old:
> Bluebikes is owned by 13 Boston-area municipalities, including the City of Cambridge, and they hire Lyft under contract to run it day to day; Lyft operates the system but does not own it. We help Cambridge and its operator decide
New:
> Bluebikes is owned by 13 Boston-area municipalities, including the City of Cambridge. They contract an operator (currently Lyft) to run it day to day. We help Cambridge and its operator decide
Also, optional, in the repo: `reset-lyft` / `lyft_morning` in rebalance.py and results/reset-lyft.csv would read better as `reset-current` / `current_morning`. Not changed (repo is out of scope tonight).

### E3. Section 4 complexity table: two added rows (C1)
Add after the "Truck operations are not published" row:
> | Bike Angels and the operator's own truck moves | Not modeled; the status quo is a proxy built from our logged 6 a.m. levels | Real benchmark needs November trips (section 7) |
> | Holidays and special days | Weekday or weekend only; Labor Day (Sep 7) and Oct 12 count as weekdays | Slightly blurs weekday demand |

### E4. Section 4 Benchmarks list (C2)
Old:
> No rebalancing.
> Half full: every station starts at half its docks, as the proposal planned. We test it with unlimited trucks and with greedy trucks.
New:
> No rebalancing. Inventories start from our logged 3 a.m. levels and drift. This is a floor: the operator does move bikes by day.
> Half full: every station starts at half its docks, as the proposal planned. It needs 948 bikes, more than the 830 in Cambridge, so we also test a feasible version that spreads the 830 bikes evenly (42% of docks at every station). We test both with unlimited trucks, and half full also with greedy trucks.
> Rule of thumb: a planner with a spreadsheet and no solver. Stations that gain at least 2 more bikes than they lose from 7 to 10 a.m. on weekdays (morning destinations such as Kendall and MIT) start 25% full, stations that lose at least 2 start 75% full, the rest start half full, all scaled to 830 bikes. (A harsher 10% / 90% version is in the table.)
Implementation: needs a new experiment in rebalance.py so it reproduces from the repo. Snippet in section 5 below.

### E5. Section 5, target table and a weekday / weekend table (C2, C4)
Add two rows to the target table, after "Half full (proposal benchmark)":
> | Half full, feasible (830 bikes, 42% at every station) | 929 | 606 | 8.9% | 12% worse |
> | Rule of thumb (25% / 75% by morning flow) | 724.8 | 472 | 6.9% | 13% better |
Also add one row "Rule of thumb, harsher (10% / 90%) | 669 | 425 | 6.3% | 20% better" if space allows. Rename the column "Trips with a failure" to "Failures per rental or return attempt" (M11).

Add after the table intro sentence, a short table and paragraph:
> | Starting levels | Weekdays (10 test days) | Weekends (4 test days) |
> |---|---|---|
> | No rebalancing | 1,034 | 326 |
> | Current 6 a.m. levels | 761 | 315 |
> | Optimized, stochastic | 769 | 178 |
> | Optimized, stochastic, reset again at 10 a.m. | 605 | 184 |
> | Two trucks, overnight + midday (routing MIP) | 710 | 187 |
>
> Weekdays and weekends tell different stories. On the 10 test weekdays, optimized starting levels did no better than today's 6 a.m. levels (769 vs 761); the 5% overall gain comes from the 4 weekend days (178 vs 315), where our weekend curves face a benchmark that reuses the weekday levels. Timing is what beats today's levels on weekdays: a second reset at 10 a.m. wins on all 10 weekdays (605), and two trucks working overnight and midday win on 8 of 10 (710), even though today's levels assume unlimited trucks.

Verified from results: all cells above, plus 8 of 10, 10 of 10 and 4 of 4 from paired days (check_paired_days.py).

### E6. Section 5, "Today's levels are close in total but differ in shape" bullet (C2, C4)
Old (last sentence):
> Moving from today's levels to our targets takes about 140 bikes a night, with 40 stations changing by 3 bikes or more.
New:
> Moving from today's levels to our targets takes about 140 bikes a night, with 40 stations changing by 3 bikes or more. On weekdays the trade is even: our levels have more failed returns (557 a day against 455) and fewer failed rentals (212 against 306), and the totals are 769 and 761.
Verified from results (10 test weekdays): today's levels 455 failed returns and 306 failed rentals; stochastic targets 557 and 212.

### E7. Section 5, "Docks, not bikes" bullet (M1, M12)
Old:
> Cutting the overnight bike total to 80% (667 bikes) lowered failures to 596 a day, and raising it to 120% raised them to 646.
New:
> Cutting the overnight bike total to 80% (664 bikes) left failures at 589 a day (failed rentals rise from 187 to 265, failed returns fall from 413 to 324), and raising it to 120% (996 bikes) raised them to 635.

### E8. Section 5, stockout correction paragraph (M2); section 3 (M3)
Old: "Every model did worse with the stockout correction than without it: 629 vs 600 failures a day for stochastic targets, 652 vs 636 for two routed trucks, and 702 vs 485 with a midday reset. This holds now that weekends are corrected too."
New: "Four of five models did worse with the stockout correction than without it: 629 vs 600 failures a day for stochastic targets, 637 vs 610 for deterministic targets, 652 vs 636 for two routed trucks, and 702 vs 485 with a midday reset. Robust targets improved (727 vs 743) but stayed behind uncorrected stochastic targets (600). This holds now that weekends are corrected too."
Section 3 old: "raises weekday pickups by 16% and drop-offs by 13%" New: "raises weekday pickups by 16% and drop-offs by 11%".

### E9. Section 5, solver paragraph and break-even sentence (M4, M7)
Old:
> The routing MIP is fast enough to run nightly. Overnight solves reached a proven 1% gap in 86% to 100% of cases, in 4 to 10 seconds on average. Midday solves are harder: about half (46% to 50%) were proven within 1%, with a median gap of 0.9% to 2.6%.
New:
> The overnight routing MIP is fast enough to run nightly. Overnight solves reached a proven 1% gap in 79% to 100% of cases, in 3 to 9 seconds on average. Midday solves are much harder. Within the 30-second limit, none of the 14 one-truck solves and 1 of the 28 two-truck solves were proven within 1%; the median gap was 11% and 6%, and 8 of the 42 midday solves returned no plan, so that truck stayed put. The midday gains (560 a day with two trucks) are therefore from good but unproven plans, and a stronger solver could only improve them.
Old: "A midday shift pays off if avoiding about 16 failures is worth more than one truck-hour of driver and vehicle cost."
New: "A midday shift pays off if avoiding about 15 failures is worth more than one truck-hour of driver and vehicle cost."
Also in "What each layer of modeling adds" closing paragraph, after "(560 vs 620 a day with two trucks)" add ", although those midday plans are not proven optimal".

### E10. Section 5 "What each layer adds" table (C3)
Add rows and amend one:
> | Rule of thumb (25% / 75% by morning flow) | Optimized targets, scenario curves | 724.8 → 600 | Yes: 17.2% fewer failures |
Amend the existing row "Today's 6 a.m. levels | Optimized targets, scenario curves | 634 → 600 | Modest: 5% fewer failures" to: "Modest overall (5%): none on weekdays, 43% fewer on weekends".
Amend "Average-day curves | Scenario curves": "Small but free: same MIP, same solve time" to "Small but steady: better on 11 of 14 days, same solve time".
Amend "Greedy routes, 1 truck | Routing MIP": "Yes, when trucks are scarce" to "Yes, when trucks are scarce: better on 14 of 14 days".

### E11. Section 6, recommendations (C4, A1, M5, M6, M12)
Old (bullet 3 tail):
> Running the same plan with 20% fewer bikes cut failures further (589 a day versus 600), while 20% more bikes raised them (635).
New:
> Running the same plan with 20% fewer bikes did not raise failures (589 a day versus 600), while 20% more bikes raised them (635).
Old (bullet 4):
> Use our targets as a nightly checklist. They need only a station list, capacities and a few weeks of trip history, and our solver produces them in seconds. Today's 6 a.m. levels are already within 7% of our targets, so this is a low-cost change to existing routines, not a new program.
New:
> Use our targets as a nightly checklist, with separate weekday and weekend levels. They need only a station list, capacities and a few weeks of trip history, and our solver produces them in seconds. Today's 6 a.m. levels hold 786 bikes against our 830, and 40 stations would change by 3 bikes or more. On weekdays this ties today's levels (769 vs 761 failures a day), so the checklist is not where the weekday gain is; it matters at weekends (178 vs 315 on our four test weekend days, though we logged only one weekend and cannot tell what the operator does on weekends today). The weekday gain comes from the midday pass above.
Old (closing paragraph):
> In rider terms, the overnight targets alone avoid about 240 failed trips a day across Cambridge, and two trucks with a midday shift avoid about 290. Each one is a rider who walks to another station, waits, or gives up on the bike. These numbers come from a simulator, 14 autumn days and assumed truck parameters, so they should be read as directions and rough magnitudes. A short pilot on a handful of Kendall stations would show whether they hold on the street.
New:
> In rider terms, against no rebalancing the overnight targets alone avoid about 230 failed trips a day across Cambridge, and two trucks with a midday shift avoid about 270. Against today's 6 a.m. levels the two-truck plan avoids about 70 a day. Each one is a rider who walks to another station, waits, or gives up on the bike. These numbers come from a simulator, 14 autumn days (10 weekdays, 4 weekend days) and assumed truck parameters, so they should be read as directions and rough magnitudes. The model covers trucks only: Bike Angels, the operator's own truck moves, weather and November-to-October carry-over are not modeled, and the midday routing plans are not proven optimal. A short pilot on a handful of Kendall stations would show whether the numbers hold on the street.
Check: 633.6 - 560.3 = 73.3 failures a day.

### E12. Section 4 intro, one creativity sentence (C5)
After "We split it into parts a solver can handle and let the simulator, which keeps more real detail, judge every plan." add:
> Two choices set this apart from a standard rebalancing model: we built our own inventory history, because trip files cannot show how many bikes a station held, and we price every starting level with an exact failure curve instead of a balance target such as half full.

### E13. Figure 2 caption (M8)
Old: "One truck on both shifts (9 truck-hours) lands below it."
New: "One truck on both shifts (9 truck-hours) lands on the same line (615 vs 613) with 15 fewer truck-hours."

## 4. Page budget (A2)
The edits add roughly 0.7 page (two small tables, about 25 lines of text). To stay at 9 to 10 pages, cut about the same:
- Section 7: merge "Add weather scenarios" and "Model riders who move on" into one bullet; drop the Bike Angels bullet detail to one line (it is now in the limits paragraph).
- Section 5: drop the "Truck size barely matters" bullet to one sentence.
- Section 3: shorten "Why we had to build the logger" by the Ames St example (keep the 1,057 figure only if space).
Recount in Google Docs (Tools > Word count). Do not use the Claude Doc PDF export, which runs 13 pages.

## 5. Code snippet for the rule-of-thumb benchmark (for the user to add to rebalance.py later)
Not applied tonight. The result in this audit comes from `08-support/new_baselines_rule_of_thumb.py`, which imports rebalance.py read-only and reproduces `reset-lyft` (633.6), `reset-half` (1034.2) and `reset-stochastic` (599.9) before computing the new rows. To make it part of the repo: in `build_inputs` add `rule_levels` computed as in that script (weekday net of dropoffs minus pickups over service hours 4 to 6, thresholds 2, fractions 0.25 / 0.5 / 0.75, scaled to `total_bikes` with floor plus largest-remainder), then in `make_policy` add one line to the `reset` branch: `if curve_kind == "rule": return inputs["rule_levels"]`, and one entry in EXPERIMENTS: `"reset-rule": dict(method="reset", curve_kind="rule")`. The rule thresholds (2 bikes, 25 / 75) were fixed before seeing results; I also ran 10 / 90 and 1-bike threshold after, so report 25 / 75 as the main row.

## Next steps
1. Fix the numeric mismatches M1 to M12 in the docx (E7, E8, E9, E11, E13): about 15 minutes, no new analysis needed.
2. Rewrite the summary and the weekday / weekend table (E1, E5) so the headline is against today's levels, and keep the 28% as the "no rebalancing" figure.
3. Add the rule-of-thumb experiment to rebalance.py (section 5 snippet), rerun with `--rerun` limited to that one experiment, and confirm 724.8 a day (done in row 8c: 724.8 confirmed); E1, E4, E5, E10 now cite 724.8 and 17.2%.
4. Rename `reset-lyft` and `lyft_morning` to `current` in the repo, and apply E2 so no sentence reads as crediting Lyft.
5. After November trips arrive (about Dec 5), re-estimate today's levels by weekday and weekend, which removes the weekend artifact and may change the weekend recommendation.
6. Recount pages in Google Docs after the edits and apply the section 4 cuts if over 10.

## Verification
Checked by an independent verifier on 2026-11-29 (no web sources in this row; all claims are against local files).
- Files: audit (27,667 B), debrief (13,672 B), six scripts in 08-support, HELD.md all exist and are non-empty.
- Re-ran all six support scripts (python -E -P, read-only, exit 0). They reproduce the headline numbers: none 832, stochastic 600, lyft 634, mip-2-plus-midday 560; weekday 769 vs 761, weekend 178 vs 315; rule-of-thumb 25/75 at 724.8 failures a day (the 17.2% compares 724.8 to the optimized 600; it is not the 12.8% vs none); paired-day counts (3/10 weekday wins, 4/4 weekend, 14/14 midday); midday solver stats (0.0% and 3.6% proven, median gap 10.7% and 5.6%); inputs (101 stations, 1,959 docks, 830 bikes, 103,445 test trips, 138 bikes moved, 40 stations by 3 or more); pickup correction 15.6% and 13.7%.
- Confirmed M1 directly from the results CSVs (80% bikes 589, 120% bikes 635), M2 (robust 743 uncorrected vs 727 corrected), M3 (drop-off 11.1%), M10 (Ames St net 1,057).
- No file under BlueBike Opt was modified since the run (checked by modification time); scripts only read model_inputs.pkl and import rebalance.py. No pip installs, no network, no pushes. No git work in this row, so no branch.
- Changed: nothing in the worker's files except this section.
- Unverified: the docx itself (not re-opened, so the "Report says" column and the page count are taken from the worker); the 172 vs 170 jump count (M9) and the 5% / 6% wording in M6 were not re-run; the rule-of-thumb snippet in section 5 was not added to rebalance.py or executed as pasted (the benchmark script that produced 724.8 was run instead).

## Verification (row 08d, figures fix)
- Files exist and are non-empty: audit 29,399 B, debrief 14,292 B, 08d change log 4,013 B.
- Arithmetic rechecked: 10,147 / 14 = 724.79 (724.8 a day); 1 - 600/724.8 = 17.2%. Both match.
- Scan of audit and debrief: every rule-of-thumb mention now reads 724.8 and 17.2% (audit lines 10, 69, 94, 96, 124, 169, 210, 218, 222; debrief lines 7, 8, 17, 37, 62, 91, 103, 107). No stray "725" or "17%" tied to the rule of thumb remains. The remaining "17%" (audit line 33) is placement (138 of 830 bikes), unrelated.
- Cross-check: 08c's rerun independently gives 724.8. 08c itself still says "725" and "17%" in places (its own next step 3); not edited here.
- Not checked: the docx (not opened), no web sources involved. Nothing pushed, no installs, no keys.
