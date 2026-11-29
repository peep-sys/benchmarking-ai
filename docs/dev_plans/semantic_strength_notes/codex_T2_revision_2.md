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
