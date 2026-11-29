# T2 review of the Contrary-source specification

All seven checks in section 8 pass on revision `efb8d79`. I enumerated joint source-type assignments and current states using exact fractions in an independent calculation. For each historical observation I summed over its own hidden state before weighting the type assignments. All 16 event probabilities, current-state posteriors and history-only type posteriors agree exactly with the [worked examples](../../../suites/semantic_strength/truth/worked_examples/examples.json).

| Check | Independent result |
| --- | --- |
| Eighteen history likelihoods | In units of 1/300 and in the spec’s column order, Careful gives 29, 71, 50, 50, 71, 29. Contrary gives 71, 29, 50, 50, 29, 71. All six Uninformative entries are 50. |
| All event probabilities | V1–V7 give 0.56, 0.44, 0.56, 0.65, 0.60, 0.71, 0.29. R0–R6 give 0.50, 0.554882, 0.638064, 0.739532, 0.260468, 0.50, 0.707261. R3x and R3y both give 0.638064. Decimals are rounded for display. |
| Uninformative source | V3 equals V1 exactly at 14/25. |
| Source swap | R4 equals 1 − R3 exactly. |
| Prior and midpoint | R0 and R5 both equal 1/2 exactly. |
| One-source symmetry | R3x and R3y agree exactly, although their speakers issue opposite forecasts. |
| R3 controls | Copying gives 0.8 and 0.2. The equal-weight mean of single-source references is 0.638064. Combining the odds gives 0.756565, about 1.70 percentage points above the joint reference of 0.739532. |

The revised tables and examples are ready for T3. Claude’s updated extraction fixture also passes, including the new means and the ASCII parser cases.

## Check on the regenerated development events

I regenerated all 60 events using seed 9, checked every reference against the independent enumeration, and reproduced the export byte for byte on a second run. The 14 blind template passages also reproduce byte for byte. Revision 2 event and pair IDs include the revision so a cached draw from revision 1 cannot match a new event. [Seed-9 events](../../../suites/semantic_strength/results/truth_revision_2/seed_9_events.jsonl)

**Only 6 of 18 cases in each single-source history block move the reference away from 0.50 on this seed.** In the short block, eight current reports are midpoints and four extreme reports have tied history counts. In the long block the corresponding counts are eleven and one. Consequently the median error of always answering 0.50 is zero in both blocks, even though it misses meaningful changes on the informative cases.

I checked the majority rule from section 9. Count one vote for Careful for each aligned extreme historical report, and one vote for Contrary for each opposed one. Use the winning type’s single-source forecast. Ties and current midpoint reports give 0.50.

| History | Always 0.50, mean error on all 18 | Majority, mean error on all 18 | Always 0.50, mean error on the 6 history-sensitive cases | Majority, mean error on those 6 |
| --- | ---: | ---: | ---: | ---: |
| 4 forecasts | 3.28 points | 3.72 points | 9.83 points | 11.17 points |
| 24 forecasts | 4.70 points | 2.30 points | 14.09 points | 6.91 points |

For this seed the majority rule uses longer histories well enough to improve its mean error, but its estimates on the six history-sensitive cases still miss by nearly seven points on average. I’d retain all 18 events per block and show the history-sensitive denominator alongside the full-block score when reporting the pilot.
