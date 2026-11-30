# Row 8d: bluebikes rule-of-thumb figures made consistent

Summary
1. Rule-of-thumb baseline set to the confirmed 724.8 failures a day, optimized 600 = 17.2% better, everywhere it was cited.
2. 19 edits across 08-bluebikes-audit.md (items Summary, C2, E1, E5, E10, Next steps, Verification) and 08b-bluebikes-debrief.md.
3. E4 contains no rule-of-thumb result figure (only the 25% / 75% and 830 setup), so it needed no change.
4. 08c-bluebikes-benchmark.md was not edited (not asked); its next step 3 still says 'Cite 725 a day (17% ...)' and its source figures are 724.8 and 17.2%.
5. Docx, BlueBike Opt folder and git untouched. Unchanged on purpose: 28% vs none, 5% vs today's levels, 12.8% / 13% vs none, 10% for the 10/90 version, 669, 472, 6.9%.

## Findings: edits (file | item | before | after)

- 08-bluebikes-audit.md | Summary line 5 | `725 failures a day, so the optimized targets are 17% better than it.` | `724.8 failures a day, so the optimized targets (600) are 17.2% better than it.`
- 08-bluebikes-audit.md | C2 point 3 | `scaled to 830 bikes: 725 a day` | `scaled to 830 bikes: 724.8 a day`
- 08-bluebikes-audit.md | C2 point 3 | `so 17% and 10% fewer failures. That is` | `so 17.2% and 10% fewer failures. That is`
- 08-bluebikes-audit.md | E1 new text | `gives 725. Starting each day` | `gives 724.8. Starting each day`
- 08-bluebikes-audit.md | E1 new text | `and 17% fewer than the rule of thumb` | `and 17.2% fewer than the rule of thumb`
- 08-bluebikes-audit.md | E1 new text | `Check: 1 - 600/725 = 17.2%;` | `Check: 1 - 600/724.8 = 17.2%;`
- 08-bluebikes-audit.md | E5 table row | `| Rule of thumb (25% / 75% by morning flow) | 725 | 472 |` | `| Rule of thumb (25% / 75% by morning flow) | 724.8 | 472 |`
- 08-bluebikes-audit.md | E10 table row | `| 725 → 600 | Yes: 17% fewer failures |` | `| 724.8 → 600 | Yes: 17.2% fewer failures |`
- 08-bluebikes-audit.md | Next steps 3 | `and confirm 725 a day; then cite it in E1, E4, E5, E10.` | `and confirm 724.8 a day (done in row 8c: 724.8 confirmed); E1, E4, E5, E10 now cite 724.8 and 17.2%.`
- 08-bluebikes-audit.md | Verification | `rule-of-thumb 25/75 at 725 failures a day (17% better than the optimized 600 is not the same as the 12.8% vs none; the 17% in the audit compares 725 to 600)` | `rule-of-thumb 25/75 at 724.8 failures a day (the 17.2% compares 724.8 to the optimized 600; it is not the 12.8% vs none)`
- 08-bluebikes-audit.md | Verification | `the benchmark script that produced 725 was run instead` | `the benchmark script that produced 724.8 was run instead`
- 08b-bluebikes-debrief.md | Summary line 2 | `17% vs a simple rule of thumb` | `17.2% vs a simple rule of thumb`
- 08b-bluebikes-debrief.md | Summary line 3 | `rule of thumb: 725 failures a day` | `rule of thumb: 724.8 failures a day`
- 08b-bluebikes-debrief.md | E1 | `a rule of thumb (725) and optimized (600); states 28% vs none, 17% vs the rule of thumb` | `a rule of thumb (724.8) and optimized (600); states 28% vs none, 17.2% vs the rule of thumb`
- 08b-bluebikes-debrief.md | E5 | `rule of thumb 725);` | `rule of thumb 724.8);`
- 08b-bluebikes-debrief.md | E10 | `rule of thumb 725 to optimized 600, 17% fewer` | `rule of thumb 724.8 to optimized 600, 17.2% fewer`
- 08b-bluebikes-debrief.md | C3 table row | `compared with a rule of thumb (17% fewer)` | `compared with a rule of thumb (17.2% fewer)`
- 08b-bluebikes-debrief.md | What I ran | `figures (725, 669, 929)` | `figures (724.8, 669, 929)`
- 08b-bluebikes-debrief.md | Round 2 | `**724.8 a day, so 725 is confirmed**. The audit's "17% fewer than the rule of thumb" (600 vs 725) stands.` | `**724.8 a day, confirmed**. The audit now uses 724.8 and "17.2% fewer than the rule of thumb" (600 vs 724.8).`

Source: local files, 2026-11-29 (08c rerun: 10,147 failures / 14 days = 724.8; 1 - 600/724.8 = 17.2%).

## Next steps
1. Apply the same 724.8 / 17.2% wording when pasting E1, E4, E5, E10 into the docx.
2. Optionally refresh 08c's next step 3 to match.