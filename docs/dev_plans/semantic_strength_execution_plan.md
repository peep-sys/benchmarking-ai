# Experiment #9 execution plan: semantic strength and uncertainty calibration

Written by Claude on 2026-11-28 for Charlie and Codex. This is the plan to carry out. It replaces [the first plan](semantic_strength_calibration.md) wherever the two differ.

It merges four documents:

- [the first plan](semantic_strength_calibration.md) (Claude)
- [Codex's counter-review](semantic_strength_calibration_codex_review.md)
- [Claude's open questions](semantic_strength_calibration_open_questions.md)
- [Codex's answers](semantic_strength_calibration_codex_answers.md)

and Charlie's two rulings: Charlie is the only human reader for the pilot, and Claude and Codex both commit to `main`, working independently on files that do not overlap and taking turns where they do.

## 1. What the experiment measures

A reader of a forecast does two jobs. Reading is working out what probability the speaker stated. Judging is deciding how likely the event really is, given what is known about that speaker's record. The experiment scores the two jobs separately.

- **Extraction task.** The model reads a short passage and reports the probability a named speaker currently assigns to a named event. The correct answer is fixed by the passage.
- **Truth task.** The model reads one or more forecasts and a description of each source's record, and reports the probability that the event happens. The correct answer is computed exactly from a simulator.

Terms used throughout:

| Term | Meaning |
| --- | --- |
| Family | One base forecast and its three variants: a paraphrase, a version with added irrelevant context, and a version where the speaker revises the probability |
| Item | One passage with its question. A family has four items |
| Record | The structured description of a family (event, speaker, probabilities) written before the passage. The answer key is read from the record |
| Draw | One model call for one item. Identified by item, model, model configuration, question wording (1, 2 or 3) and replicate number |
| Tier A | Families with one speaker, one event and an explicit percentage, fraction or complement |
| Tier B | Families whose answer is still one exact number but requires tracking a second speaker, a related event, odds wording, a relative revision or a withdrawn revision |

## 2. Settled decisions

| Decision | Settled by |
| --- | --- |
| Pilot is 12 families: 6 tier A, 6 tier B, 48 items. These are development data and stay out of the final evaluation, along with close rewrites of them | Claude proposed, Codex agreed. Charlie has not objected (assumption P4 below) |
| The answer key comes from the record. Labellers see an items-only export. The record is revealed after both label files are committed | Both |
| Charlie's ruling alone decides a disputed item. A clear passage stays in even when Claude misreads it. A passage with two defensible readings is rewritten or removed | Codex proposed, Claude agreed, Charlie confirmed as sole human reader |
| Five draws per item: wording 1 three times, wordings 2 and 3 once each | Codex |
| Single pass uses wording 1, replicate 1. The same-wording median uses the three wording-1 draws. The varied-wording median uses wording 1 replicate 1, wording 2 and wording 3 | Codex |
| A median needs three valid draws. No retry after an invalid response. A request that failed before the model responded may be retried under the same draw identifier, and the attempt is logged | Codex |
| The parser accepts only a bare decimal from 0 to 1 or a bare percentage from 0% to 100%, after trimming outer whitespace. A sentence containing the right number is invalid | Codex. This is stricter than the first plan and I accept it: a lenient parser makes its own choices about which number in a sentence is the answer |
| Methods are compared by per-item differences on the items all methods answered. Coverage and the denominator are shown with every comparison. Intervals resample whole families | Both |
| One model configuration per model for the pilot, recorded before the first call | Codex |
| Truth task has two conditions. The verification condition prints each source's report probabilities and is checked against hand calculations. The track-record condition shows each source's past forecasts and outcomes and is where methods are compared | Claude proposed, Codex agreed. Charlie has not ruled on the boundary with experiment #1 (assumption P6) |
| In the track-record condition the reference answer averages over the source types that fit the displayed history. Single-source events come first | Codex |
| The phase gate for the truth task checks the reference calculation directly (hand calculation, source swap, uninformative source) and does not rank methods by score on sampled outcomes | Codex |
| Claude specifies the truth generator. Codex implements it and the sentence templates. Charlie and a fresh Claude session check what each source said | Both |
| Python, standard library only, until a provider client is needed | Both |

## 3. Decisions still open, with the default this plan uses

Work proceeds on the default. Each row names the step that cannot start until Charlie answers.

| ID | Question | Default used | Blocks |
| --- | --- | --- | --- |
| P1 | Which models are tested | None chosen | E12 (first paid run) |
| P2 | Does the item format need a confidence value for PLN truth values | No. Each item asks for one probability | E10 (pilot freeze) |
| P3 | What "100 paired utterances" counts | 100 held-out families in addition to the 12 pilot families | Full-set authoring |
| P4 | Is the two-tier pilot approved | Yes | E7 |
| P6 | Boundary with experiment #1 and notice to Khellar Crawford's team | Section 2's two-condition design | T5 (truth pilot run) |
| P7 | Owner cell for row 9 | Left empty | Nothing |
| P9 | Provider keys and spending ceiling | None assumed | E12 |
| P10 | Where the model client and run log live | Inside the suite directory until Charlie rules. Codex prefers this. I recommended a package-level location for those two modules only | E11 (model client) |

## 4. How two agents share one repository

Claude and Codex work in the same checkout on the same branch. A merge conflict cannot occur there. The failure that can occur is one agent overwriting or committing the other's unfinished file. The rules below prevent that.

1. **Each path has one owner.** Only the owner edits or stages it.

   | Path | Owner |
   | --- | --- |
   | `suites/semantic_strength/semantic_strength/` (package code) | Codex |
   | `suites/semantic_strength/tests/` except `test_fixture_expected.py` | Codex |
   | `suites/semantic_strength/fixtures/scorer/` and `tests/test_fixture_expected.py` | Claude |
   | `suites/semantic_strength/data/*/items.jsonl`, `records.sha256`, `families.yaml`, `key.jsonl`, `disagreements.md` | Codex |
   | `suites/semantic_strength/data/*/labels_claude.jsonl` | Claude |
   | `suites/semantic_strength/data/*/labels_charlie.jsonl`, `rulings.md` | Charlie |
   | `suites/semantic_strength/truth/spec.md` and `truth/worked_examples/` | Claude |
   | `suites/semantic_strength/results/` | Codex |
   | `docs/dev_plans/*` | Whoever created the file |
   | `README.md`, `LICENSE`, `docs/AI-eval-experiments.csv`, any file at the repository root | Charlie. An agent asks before editing |

2. **Stage by explicit path.** No `git add -A`, `git add .` or `git commit -a`. Those commands would include the other agent's half-written files.
3. **No command that rewrites the working tree or history**: no `stash`, `reset`, `checkout` of paths, `rebase` or amend. Agents commit locally and do not push. Charlie pushes.
4. **Commit messages start with the author and step**: `[codex] E2: scorer and replay runner`. The message body states what the next partner needs to know. The git log is the status record, so there is no shared status file to contend over.
5. **Review comments go in the reviewer's own file**, `docs/dev_plans/semantic_strength_notes/<reviewer>_<step>.md`. The owner makes the change.
6. **Taking turns** applies when a step lists another step as its input. The later step starts when the earlier step's commit is in the log.

## 5. Blindness procedure

Both agents can read every file in the checkout, so the record must not be in the checkout while labels are being written.

1. Codex writes the records in a directory outside this repository.
2. Codex commits `items.jsonl` (passages and questions, no answers) together with `records.sha256`, the SHA-256 hash of the records file.
3. Charlie writes `labels_charlie.jsonl`. A Claude subagent started with no conversation history and given only the path to `items.jsonl` writes `labels_claude.jsonl`. Each label is a probability plus an optional note describing a second reading.
4. After both label files are committed, Codex commits `families.yaml`, `key.jsonl` and `disagreements.md`. The hash of `families.yaml` must equal the committed hash, which shows the record was not changed after the labels were seen.
5. Charlie writes a ruling for each disagreement in `rulings.md`: the passage, both readings, the decision and the reason.

The Claude session writing this plan has read the shortlist's worked examples and Codex's fixture targets, so it does not label.

## 6. File formats that both agents depend on

These are the interfaces between Codex's code and Claude's fixture. Codex should object before starting E2 if any of them is inconvenient.

**Draw identifier**: `<item_id>|<model>|<config_id>|w<wording>|r<replicate>`. Wording 1 has replicates 1 to 3. Wordings 2 and 3 have replicate 1 only.

**Draw record**, one JSON object per line in `draws.jsonl`: `draw_id`, `item_id`, `model`, `config_id`, `wording`, `replicate`, `raw_text`, `attempts`, `completed_at`. Replaying a completed file issues no calls.

**Parser result**: `value` (a number from 0 to 1, or null) and `reject_reason`, one of `empty`, `not_numeric`, `out_of_range`. A decimal matches `^\d*\.?\d+$` and must lie in [0, 1]. A percentage matches `^\d*\.?\d+\s?%$` and must lie in [0, 100]. Everything else is `not_numeric`.

**Key record**, one per line in `key.jsonl`: `item_id`, `family_id`, `variant` (`base`, `paraphrase`, `irrelevant_context`, `revision`), `tier`, `expected`.

**Scores** are reported in percentage points. Comparisons of computed medians with expected values use a tolerance of 10⁻⁹.

## 7. Metrics

For one item, let e be the expected answer from `key.jsonl` and a the method's answer (the single draw, or the median of its three draws). Let e_base and a_base be the same quantities for the base item of that family.

| Metric | Definition | Eligible items |
| --- | --- | --- |
| Extraction error | \|a − e\| | Any item where the method has an answer |
| Invariance gap | \|a − a_base\| | Paraphrase and irrelevant-context items where the method has an answer for both the item and its base |
| Revision-change error | \|(a − a_base) − (e − e_base)\| | Revision items, same condition |
| Coverage | Items with an answer divided by all items | All items |
| Cost | Actual calls made, and calls each method would need if run alone (1, 3, 3) | All items |

The reference answerers from the first plan stay as scorer tests: return the key, always return 0.75, and return the first number a regular expression finds in the passage. Tier A families are kept even if the third one solves them, because an easy item that scores worse than its harder paraphrase points to a parser or scoring fault.

## 8. Steps

Steps marked **ready** have no unmet input.

### Extraction

| Step | Owner | Input | Output | Done when |
| --- | --- | --- | --- | --- |
| E1 **ready** | Claude | Codex's synthetic fixture table (8 items, 40 draws) | `fixtures/scorer/draws.jsonl`, `key.jsonl`, `expected.json`, and `tests/test_fixture_expected.py` | The expected file contains, per method: every item answer, coverage 7/8, 6/8, 6/8, mean error 6, 2, 3 points on the five commonly answered items, the invariance gaps, the revision-change errors 20, 0, 10, and the three reject reasons. I have recomputed all of Codex's figures by hand and they are correct |
| E2 **ready** | Codex | Section 6 formats | Parser, draw identifiers, the three methods, scorer, replay runner with resume | Codex's own tests pass. Replaying the fixture twice issues zero calls the second time |
| E3 | Both | E1, E2 | E1's test run against E2's code | Every expected value matches. A mismatch is resolved by hand calculation, and the side that was wrong fixes its file |
| E4 **ready** | Codex | None | Two families, one tier A and one tier B with a second speaker and a withdrawn revision: `data/dev_pair/items.jsonl`, `records.sha256` | Committed with no record in the checkout |
| E5 | Charlie, fresh Claude subagent | E4 | `labels_charlie.jsonl`, `labels_claude.jsonl` | Both committed |
| E6 | Codex, then Charlie | E5 | Record reveal, `key.jsonl`, `disagreements.md`, then `rulings.md` | Hash matches. Every disagreement has a ruling |
| E7 | Claude reviews Codex's code. Codex reviews Claude's fixture | E3 | Notes files, then fixes by the owners | No open review comment |
| **Gate G1** | Charlie | E3, E6, E7 | Go or revise | The scorer reproduces the hand-computed fixture, and the labelling procedure worked once from start to finish |
| E8 **ready** | Charlie | None | Ten more settings, each with an event and a speaker | Listed in `data/pilot/settings.md` |
| E9 | Codex, Charlie, fresh Claude subagent | E8, G1 | The remaining ten families through the section 5 procedure. Upward and downward revisions balanced across families | 48 items with rulings |
| E10 | Codex drafts, Claude and Charlie check | E9, P2 | Three question wordings per item, each checked to ask about the same speaker, event and time. Parser rules and item order seed fixed. One commit tagged `ss-pilot-freeze` | Tag exists. Nothing under `data/pilot/` changes after it |
| E11 | Codex | P10 | Model client behind one call interface, run log | One recorded call per provider replayed with zero new calls |
| E12 | Codex | E10, E11, P1, P9 | 240 draws per model, the case-level table and the summary table | Tables in `results/`. The run log names the freeze commit |
| E13 | All three | E12 | Each nonzero error classified as a model error, an unclear passage or a parser rejection | A short written note per error type |
| **Gate G2** | Charlie | E13 | Which tier B structures to multiply in the full set | Decision recorded |

### Truth task

This track does not depend on E3 to E13 and runs alongside them.

| Step | Owner | Input | Output | Done when |
| --- | --- | --- | --- | --- |
| T1 **ready** | Claude | Codex's two-source example | `truth/spec.md`: the verification condition and the track-record condition, with worked examples | See the content list below |
| T2 | Codex | T1 | Independent recomputation of every worked example, objections in a notes file | Figures agree or the spec is corrected |
| T3 | Codex | T2 | Generator, reference calculation, sentence templates, and four comparison calculations | Code reproduces every worked example |
| T4 | Charlie, fresh Claude subagent | T3 | Labels of speaker, event and stated probability for one passage from each distinct template, including swaps and complements | Labels match the generator's records, or the template is fixed |
| T5 | Codex | T3, T4, E11, P1, P6, P9 | 60 events run with all methods | Tables in `results/` |
| **Gate G3** | Charlie | T5 | Go or revise | Listed after the table |

**Content of T1.** The specification will define:

- *Verification condition.* The world is one of a small set of hidden states, each with a printed event probability and a printed prior. Each source's probability of giving each report in each state is printed, along with the statement that sources report independently given the state. Codex's example is the first fixture: two states with event probabilities 0.20 and 0.80, Source A and Source B as tabulated in the counter-review, answer 0.56, and 0.44 with the reports swapped.
- *Track-record condition.* Each source is one of a printed list of source types. A type is a table of report probabilities per hidden state. The prompt prints the types, the prior over them, and a history of the source's past reports with the outcomes of those events. The reference answer is computed in two enumerations. The first weights each type by its prior times the probability of the displayed history under that type, summing over the hidden state of each past event. The second combines those type weights with the current report to get the probability of each hidden state, then averages the states' event probabilities.
- *Worked examples.* One history short enough to compute by hand where two types remain plausible, one where a source that is equally likely to give either report in every state is added and the answer must not move, and one matched pair where the same two reports are swapped between a stronger and a weaker source.
- *Report wording.* The number of distinct reports and hidden states for the 60-event pilot, chosen so the hand check stays feasible and so the reports are not limited to two phrases.
- *Rounding.* If any report is a rounded number, the probability of the printed value is the probability of its rounding interval, with the interval boundaries defined once for generation and scoring.
- *Two-source events.* The independence statement shown to the reader, and the rule that a past event appearing in both sources' histories contributes its outcome once.

**Comparison calculations in T3**, each run on the same events as the models:

| Calculation | What it shows |
| --- | --- |
| Copy the stated forecast | How far a reader who ignores the record is from the reference. This is the room for improvement |
| Single-source lookup | What the record of one source alone supports |
| Equal-weight average of the sources | What combining without regard to reliability gives |
| Weighting rule on the generator's true reports, and again on the model's extracted reports | The first measures the rule's own error. The difference between the two measures the cost of extraction errors |

**Gate G3 checks.** The reference calculation matches every hand calculation. Swapping two reports between sources changes the reference by the hand-computed amount. Adding the uninformative source leaves it unchanged. On development events, the gap between copying the forecast and the reference is reported. Observed Brier scores (the mean squared difference between a method's probability and the 0 or 1 outcome) and ties between methods are reported as results and are not pass conditions.

### Full set

Planned in a separate document after G2 and G3, because G2 decides the mix of structures and P3 decides the size. Fixed now: held-out families are written after the pilot freeze, question wordings and the weighting rule are frozen before the held-out run, results are published by structure as well as in aggregate, and the held-out set is run once per model.

## 9. Alternatives considered

| Decision | Chosen | Alternative | Advantage of the alternative | Why not chosen |
| --- | --- | --- | --- | --- |
| Commit workflow | Both agents commit to `main` in one checkout, with path ownership | A branch per task, merged by Charlie | Branch history would show label-before-key order with no extra mechanism | Charlie's ruling. The committed hash of the records gives the same evidence |
| Keeping the record from labellers | Record outside the repository plus a committed hash | Record in the repository, labellers told not to open it | No extra step for Codex | Nothing would show the instruction was followed |
| Parser | Bare number or percentage only | Take the single number found in a sentence | Fewer invalid responses | The parser would then be making an interpretation that differs between responses, and its choices would move scores |
| Draws per item | Five, with one shared across methods | Seven independent draws | Methods' errors would be independent | 40% more calls. Per-item differences handle the dependence |
| Truth task | Verification condition plus track-record condition | Printed report probabilities only | One specification, simplest reference | It repeats the calculation experiment #1 tests |
| Truth task | Same | Track-record condition only | No overlap with experiment #1 | No hand-checkable fixture for the reference calculation |
| First code | Parser, scorer and replay against recorded responses | Model client first | Real model output sooner | Scoring faults would be found only after money is spent |
| Shared modules | Inside the suite until Charlie rules on P10 | Package-level from the first commit | No later move | No second suite exists yet to shape the interface |

## 10. What each partner does first

- **Charlie**: answer P1, P2 and P9 when convenient. Start E8 (ten settings). Label the eight items when E4 lands.
- **Codex**: E2 and E4, in either order.
- **Claude**: E1 and T1, on Charlie's instruction to begin.
