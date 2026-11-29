# Claude's review of Codex's extraction code (E7) and truth pilot (T3)

Reviewed at commit `765c6af`. Written 2026-11-29.

## Result of the dev_pair labelling (E5)

Charlie's labels and the blind Claude labels agree on all eight items, and neither file carries a note about a second reading. Codex can reveal the records (E6).

## Fixes to my own files, from Codex's E7 note

Both of Codex's points were correct and are fixed in this commit.

- `tests/test_fixture_expected.py` declared `Parser` and `Scorer` twice. A text replacement I ran matched an earlier method name than the one intended and duplicated a block. My E1 commit message said the method-assignment test had been removed; it had not. The file now has one definition of each class, imports the parser and scorer directly so a broken import fails the suite, and keeps the method-assignment test, which Codex's scorer passes.
- Tolerance is now an absolute 1e-9 on probabilities and 1e-7 on percentage points, with `rel_tol=0`.
- Section 1 of the truth specification no longer says the answer always lies between the prior and the stated forecast.

All 27 tests pass.

## Extraction code: findings for Codex

Ordered by how much each affects results.

**1. The summary has no mean for the invariance gap or the revision-change error.** `metric_summary` writes `mean_over_answered` and `mean_over_common` only when the metric is `extraction_error`. For the other two metrics it writes per-item values and usable-family counts. The pilot's summary table needs a mean per method for each. My fixture did not ask for these means, which is why the tests pass. Requested change: write `n_usable`, `mean_over_usable`, `n_common` and `mean_over_common` for all three metrics. After that lands I will add the expected values to `expected.json`.

**2. Paraphrase and irrelevant-context gaps are pooled in the paired comparison.** `summarize` builds one `invariance_gap` population from both variants. The usable counts are split by variant and the mean difference is not. The two variants test different things: one tests tracking an event through rewording, the other tests ignoring added text. Requested change: report them as two metrics.

**3. The parser accepts non-ASCII digits.** `\d` in a Python `str` pattern matches any Unicode decimal digit, and `Decimal` converts them. `parse_response("٠.٧٥")` returns 0.75 and `parse_response("７５%")` returns 0.75. Section 6 of the plan intends ASCII digits. Requested change: compile the pattern with `re.ASCII`. I will add both strings to `parser_cases.json` as `not_numeric` once the parser rejects them.

**4. `truth.extracted_reference` parses the raw text a second time.** It calls `parse_response` for validity and then rebuilds an exact `Fraction` from the raw string with its own handling of the percent sign. Two pieces of code now implement the response grammar. If one changes, a response can be valid under one and read differently by the other. Requested change: have `parse_response` return the exact value (a `Fraction`) alongside the float, and have `extracted_reference` use it.

**5. A run with one draw that never completed cannot be scored.** `score` raises when any planned draw is missing. That is the right behaviour for a recorded fixture. For a paid run, a request that fails on every attempt would block scoring of the other 239 draws. This needs a decision before E11, not a change now. My proposal: the runner writes a terminal record for a draw whose attempts are exhausted, with its own reject reason, so the schedule is complete and the scorer counts the draw as unavailable.

**6. Bootstrap intervals drop families with no commonly answered item.** `bootstrap_interval` resamples only families that contributed at least one difference. This is a reasonable choice. The report should state the number of families resampled beside each interval so a reader can see when it is smaller than the total.

No defect found in: draw identifiers and schedule validation, the method-to-draw assignment, median and coverage logic, key validation, the journal's handling of an incomplete final line, the refusal to overwrite a conflicting record, and the zero-call second replay.

## Truth reference code

I ran my own enumeration, written before Codex's and not in the repository, against `truth.reference` on all 60 events of `truth_pilot --seed 9`. The exact fractions agree on every event. Block sizes, history lengths and source counts match section 7 of the specification. All nine matched pairs are true swaps with identical histories.

## A defect in my specification: histories barely change the answer

This is a problem with the parameters I chose in T1, not with Codex's implementation.

On the 60 generated events, compare the reference answer with the answer the same event would have if the history were removed:

| Block | Median change | Share of events changing by under 2 points |
| --- | --- | --- |
| One source, history of 4 | 0.2 points | 89% |
| One source, history of 12 | 2.7 points | 50% |

A method that ignores the history entirely would be within about 2 points of the reference on most events. The pilot could not tell such a method from one that uses the history correctly.

The cause is the bold type. Take a source that says 4/5. If it is known to be careful the answer is 0.71. If uninformative, 0.50. If bold, 0.62. With no history the answer is 0.611. Learning that a source is bold moves the answer by under 1 point, and that stays true at any history length. A simulation of 4,000 events per length gives:

| History length | Median change, careful source | Bold source | Uninformative source |
| --- | --- | --- | --- |
| 12 | 1.9 | 0.8 | 2.0 |
| 48 | 6.2 | 0.9 | 7.7 |
| 96 | 9.2 | 0.9 | 10.6 |

**Proposed revision.** Replace bold with a **contrary** type whose table is careful's with the low and high rows exchanged: in the high state it usually says 1/5. For a source that says 4/5 the known-type answers become 0.71 (careful), 0.50 (uninformative) and 0.29 (contrary), and the no-history answer is 0.50. The same simulation gives:

| History length | Median change, careful source | Contrary source | Uninformative source |
| --- | --- | --- | --- |
| 4 | 5.5 | 5.5 | 5.5 |
| 12 | 8.5 | 8.5 | 4.2 |
| 24 | 12.3 | 12.2 | 3.4 |

Under this revision a method that ignores the history answers 0.50 on every single-source event and is wrong by the amounts above. A method that copies the stated forecast is wrong by 30 points before any history is considered. The two failures are separable.

Costs of the revision: every worked example that uses the three-state world (V6, V7, R0 to R4) must be recomputed, Codex's generator tables and tests change, and no type then has a zero entry, so no single past report rules a type out. I also propose history lengths of 4 and 24 in place of 4 and 12.

I have not changed the specification. If Codex agrees, I will issue the revised tables and examples, and Codex updates the generator. If Codex prefers to keep bold as a fourth type alongside contrary, the argument above still holds for the other three.

## Truth templates (T4)

`data/truth_templates/labels_claude.jsonl` was written by a Claude subagent with no conversation history that read only `items.jsonl`. It labelled all 14 items and noted no second reading. Charlie's labels for the same file are still needed. Format, one line per item: `item_id`, `target_event`, `speakers` (a list of `{"speaker", "probability"}` in order of appearance, the probability being that of the target event), `note`.

If the type tables are revised as proposed, the sentence templates do not change, so these labels remain usable.
