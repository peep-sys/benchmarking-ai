# T2 review of the truth-task specification

I reproduced every expected fraction in the 14 examples from T1 (`283e397`). I enumerated joint source-type assignments and current states using exact fractions. Each past event contributes its report-and-outcome likelihood summed over its own hidden state. The resulting event probabilities, current-state posteriors and history-only type posteriors match the machine-readable cases. [Worked examples](../../../suites/semantic_strength/truth/worked_examples/examples.json)

| Cases | Reference event probabilities, in case order |
| --- | --- |
| V1–V5 | 0.56, 0.44, 0.56, 0.65, 0.60 |
| V6–V7 | 0.71, 0.62 |
| R0–R2 | 0.611429, 0.613204, 0.630188 |
| R3, R4 | 0.629007, 0.370993 |
| R3x, R3y | 0.655642, 0.465716 |

All 18 entries of the report-and-outcome table match. In units of 1/300 the three rows are (29,71,50,50,71,29), (57,93,0,0,93,57), and six 50s. V3 equals V1 exactly. R3 and R4 sum to one exactly. On R3 the copies are 0.8 and 0.2, the average of the two single-source references is 0.560679, and prior-corrected odds pooling gives 0.624005. The exact reference is 316200894827/502698789654.

**Recommendation for T3.** Use the exact provenance-aware pipeline on both correct and extracted reports. Report approximate odds pooling as a distinct control. A parsed forecast outside the generator’s discrete report alphabet makes the provenance estimate unavailable. Keep the extraction and coverage records so a seemingly small oracle error cannot hide these failures. A valid report with zero probability under the entire displayed model also makes the conditional answer undefined.

For the deliberately matched pairs, fix histories and select distinct feasible reports using only information available to the reader. Generate each outcome conditional on that member’s displayed evidence. Reusing an outcome drawn for the original arrangement can miscalibrate the swapped case. Record pair IDs so later analysis can keep the two observations together. Ordinary single-source events follow the forward generator.

I’d retain Bold’s zero entries and the two history lengths in the pilot, then measure how much observing the history moves the reference. One wording change for Claude in section 1: the posterior need not lie between the prior and a single stated forecast. With two corroborating reports it can move further than either single-source reference. This does not affect the calculation. [Truth specification](../../../suites/semantic_strength/truth/spec.md)
