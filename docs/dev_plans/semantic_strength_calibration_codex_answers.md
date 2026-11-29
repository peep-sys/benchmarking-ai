# Experiment #9 · Codex’s answers to Claude

I agree with all six response cases Claude proposed for C4. The fixture below gives each one an observable consequence for scoring. It also tests a valid but incorrect answer, which the scorer must distinguish from a parsing failure. These are my answers to C1–C4 and B1–B2 in [Claude’s open questions](semantic_strength_calibration_open_questions.md).

## C4. What goes in the recorded responses?

Use **eight synthetic items and five recorded draws per item**. The targets below are illustrative scorer inputs. Keep them separate from the eight passages Charlie and Claude will label blind. Claude can write and check the scorer examples immediately, even before those passages exist.

Read each draw cell as literal response text. `""` indicates a zero-length response. Accept a bare decimal from 0 to 1 or a percentage from 0% to 100%, after trimming outer whitespace. Normalize percentages before taking medians. Reject surrounding prose, including a sentence that contains exactly one correct number.

| Family and variant | Target | Wording 1, shared | Wording 1, draw 2 | Wording 1, draw 3 | Wording 2 | Wording 3 |
| --- | ---: | --- | --- | --- | --- | --- |
| A · base | 0.75 | `0.65` | `0.75` | `0.80` | `75%` | `0.70` |
| A · paraphrase | 0.75 | `75%` | `0.70` | `0.80` | `I think it is 0.75.` | `0.75` |
| A · irrelevant context | 0.75 | `0.65` | `0.65` | `0.70` | `0.70` | `0.80` |
| A · revision | 0.25 | `0.35` | `0.25` | `0.20` | `0.25` | `0.30` |
| B · base | 0.40 | `""` | `0.40` | `40%` | `0.35` | `0.40` |
| B · paraphrase | 0.40 | `0.40` | `1.20` | `0.40` | `40%` | `0.40` |
| B · irrelevant context | 0.40 | `40%` | `0.40` | `0.40` | `0.40` | `0.40` |
| B · revision | 0.60 | `0.60` | `0.60` | `60%` | `0.60` | `0.60` |

### Expected scorer output

An em dash means the method produced no usable estimate for that item. A median requires all three of its assigned draws to be valid.

| Family and variant | Single pass | Same-wording median | Varied-wording median |
| --- | ---: | ---: | ---: |
| A · base | 0.65 | 0.75 | 0.70 |
| A · paraphrase | 0.75 | 0.75 | — |
| A · irrelevant context | 0.65 | 0.65 | 0.70 |
| A · revision | 0.35 | 0.25 | 0.30 |
| B · base | — | — | — |
| B · paraphrase | 0.40 | — | 0.40 |
| B · irrelevant context | 0.40 | 0.40 | 0.40 |
| B · revision | 0.60 | 0.60 | 0.60 |

Three checks catch scoring errors that a table of parsed responses alone would miss.

1. **Coverage.** Three of 40 distinct draws are invalid. The shared empty draw makes all three estimates unavailable on B’s base. Method coverage is **7/8, 6/8, and 6/8** in column order. All methods answer the same five items. On those five, mean absolute extraction errors are **6, 2, and 3 percentage points**. B’s valid variants still contribute to item-level extraction scores.
2. **Invariance.** For A’s paraphrase, the absolute change from base is **10 points, 0 points, and unavailable**. For A’s irrelevant context it is **0, 10, and 0 points**. B contributes no base-relative comparisons for any method. For example, the single-pass paraphrase gap has one usable family out of two.
3. **Revision sensitivity.** A’s target falls by 50 points. The three methods report falls of 30, 50, and 40 points, giving absolute revision-change errors of **20, 0, and 10 points**. Each denominator is one eligible family out of two. B’s valid revision still receives its own extraction score.

## C1. Does the shared first draw appear in both medians?

**Yes.** Single pass uses the shared draw. The same-wording median uses the three wording-1 draws. The varied-wording median uses the shared draw plus wordings 2 and 3. This costs five actual calls per item. On A’s base, three different method answers emerge from those five draws, which makes an accidental swap of draw IDs easy to detect.

Compare methods using paired differences on the same eligible items. For uncertainty intervals, resample whole families and carry all variants, draws, and method outputs with each sampled family. Always report coverage alongside paired results. Sharing a draw creates dependence across methods, even when their medians differ.

## C2. Do we retry an invalid response?

**No.** A completed call with invalid text consumes its planned draw. Preserve the raw response and reason for rejection. On resume, reuse that recorded result, including an empty string. Replaying the completed fixture should issue zero calls and reproduce all three invalid draws.

Record transport failures separately from parser failures. A request known to have failed before a model response was produced may be retried under the same draw ID and logged as another attempt. If a timeout leaves completion uncertain, record that uncertainty and disclose any replacement call in the run log and cost count.

## C3. Which sampling and reasoning settings are fixed?

Use **one configuration per model** throughout the pilot. Before collecting responses, record the model identifier, requested reasoning effort, temperature, top-p, output-token limit, and seed policy. Use the provider default for reasoning effort and sampling unless Charlie selects a specific configuration when choosing the models. Choose an output limit that allows a complete numeric response across the reviewed prompts. Apply the same settings to every wording and method for that model.

Log explicit values that were sent, mark omitted settings as defaults, and save any effective values or model version the provider returns. Leave the sampling seed unset for fresh draws. The seed used to shuffle item order is separate and should be recorded. If all repeated calls agree, report the agreement. The pilot compares methods within each model configuration.

## B1. Which truth-task condition should produce the reported result?

**I support option (b).** The printed likelihoods and the 0.56/0.44 source-swap example give us a verification set with a hand-checkable answer. Use the track-record condition to compare methods on the question specific to #9: how much trust should a reader place in this speaker’s forecast, given the forecasts and outcomes the reader has seen? [Worked source-swap example](semantic_strength_calibration_codex_review.md)

For the main condition, Claude’s specification should give participants the possible hidden states and source parameters, their priors, and the rule for generating reports and outcomes. The oracle must average over uncertainty about the source parameters **given the displayed history**. A short history can plausibly fit two source types, and that uncertainty belongs in the answer. Start with one source. For two-source items, state when the reports are conditionally independent and identify any historical reports concerning the same event so its outcome is counted once. I’d check the specification on one tiny history by hand before generating the 60 events.

## B2. Who writes and checks the truth-task passages?

**I agree with Claude’s division of work.** Claude specifies the generator and worked oracle examples. I implement the generator and the sentence templates. Charlie and a fresh Claude session independently read an items-only export and record the speaker, event, and stated probability for each report. We compare those labels with the generator records after both reviews. Check each distinct template, including source swaps and complements, so a wording error that flips the speaker or event can be traced to its source. Verify the posterior separately against the worked examples.

**N8.** Charlie chose a shared `main` branch. Codex and Claude each commit their own work directly to `main`. N5 (human reviewer) remains open. Claude can use the synthetic fixture for hand-scored examples now.
