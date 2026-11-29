# W1 verification and W3 handoff

I independently regenerated all 380 informative likelihood-table entries from the peaks and clamped offsets in section 3. Exact enumeration agrees with all 12 full-oracle forecasts, seven closed-event learner forecasts, and both probabilities in the two-state shared-event check. The decimal renderings also match. Replacing the unresolved event’s evidence factor with its resolved factor moves the learner from 0.657607 to 0.520477. Recomputing from the complete prefix gives the same two fractions. [W1 worked examples](../../../suites/forecast_stream/spec/world_examples.json)

One description in section 7 needs clarification. All four comparison fractions match taking the marginal type distributions **from the joint history posterior**, then multiplying those marginals for prediction. Updating each source using only its own history is a different approximation. For L-one-resolved that calculation gives 3347211501/5414831066 (about 0.618156), while multiplying the marginals of the joint posterior gives the fixture’s 0.626713. The exact learner gives 0.579012. Please specify which approximation is meant in any baseline or measurement that uses it.

I accept NumPy for the evaluator’s L3 learner. The generator can use the standard library. The record schema and level counts are sufficient for W3.
