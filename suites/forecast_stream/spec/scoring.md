# Forecast stream: scoring specification

Revision 1, 2026-11-29. Written by Claude as step W2 of [the plan](../../../docs/dev_plans/forecast_stream_benchmark.md). It depends on [the world specification](world.md) for the tracking key, the full oracle's answer q_full and the closed-event learner's answer q_learn.

The fixture in [`fixtures/scoring`](../fixtures/scoring) holds one hand-written episode, three counterparts, five sets of answers and the expected value of every score. The transcript scorer of step W7 is correct when it reproduces `expected.json` to within 1e-9.

## 1. Inputs

The scorer reads an episode's records and the agent's answers. An answer is a question identifier and the raw text the agent sent. The fixture's `answers.json` gives them as `{"question_id": ..., "raw_text": ...}`. The server's transcript format may hold more, and the scorer uses only these two fields.

Raw text is read by the existing parser. An answer is **valid** when the parser returns a value. A question is **unanswered** when no answer with its identifier exists or the answer is invalid. Only the first answer to a question counts.

All arithmetic on answers, keys and reference answers uses exact fractions until the final report.

## 2. Symbols

| Symbol | Meaning |
| --- | --- |
| a | The agent's valid answer to a question, a probability |
| k | The key of a tracking question |
| q_full | The full oracle's answer to a truth question |
| q_learn | The closed-event learner's answer to a truth question |
| y | The outcome of a truth question's event: 1 if it happened, 0 if not |

## 3. Tracking scale

For one tracking question the error in points is 100 × |a − k|. An unanswered question has error 100 × max(k, 1 − k), the largest error any answer could have. A question is **correct** when it is answered and its error is at most 0.5 points.

| Reported value | Definition |
| --- | --- |
| `questions` | Number of scheduled tracking questions |
| `valid` | Number with a valid answer |
| `coverage` | `valid` / `questions` |
| `score` | 100 × correct questions / `questions` |
| `mean_error_points` | Mean error over all scheduled tracking questions |

Breakdowns report `questions`, `valid`, `score` and `mean_error_points` for subsets of the tracking questions:

- `by_deciding_kind`: the kind of the deciding statement.
- `by_depends_on_withdrawal`: the question's flag.
- `by_stale_hearsay`: whether an earlier hearsay message about the same source and event quoted a value different from the key.
- `by_reference`: how the question's deciding statement referred to its speaker in the rendered text (name, role or pronoun).
- `by_distance`: messages between the deciding statement and the question, in the ranges 0 to 4, 5 to 19, 20 to 99, 100 and over.

The fixture tests the first two. The other three need rendered text or longer logs and are tested in step W7.

## 4. Truth scale

### Loss and skill

The loss of one truth question is (a − q_full)². An unanswered question has loss max(q_full, 1 − q_full)². The baseline loss of a question is (1/2 − q_full)², the loss of answering 0.5.

| Reported value | Definition |
| --- | --- |
| `questions`, `valid`, `coverage` | As for tracking |
| `loss` | Sum of losses over all scheduled truth questions in the set being scored |
| `baseline_loss` | Sum of baseline losses over the same questions |
| `skill` | 100 × (1 − `loss` / `baseline_loss`). Null when `baseline_loss` is zero |
| `closed_event_learner.loss`, `.skill` | The same two values with q_learn in place of the agent's answer |

When several episodes are scored together, `loss` and `baseline_loss` are summed over all of them before the division. A mean of per-episode skills is never reported.

Skill is 0 for an agent that always answers 0.5 and 100 for the full oracle. It has no lower limit. In the fixture, an agent that answers the first question and stops has truth skill −925.

### Outcome-based values

| Reported value | Definition |
| --- | --- |
| `brier.agent` | Mean of (a − y)² over all scheduled truth questions, with 1 for an unanswered question |
| `brier.full_oracle`, `brier.closed_event_learner` | Mean of (q_full − y)² and of (q_learn − y)² |
| `brier.always_half` | 1/4 |
| `calibration` | Valid answers grouped into ten ranges of width 0.1, with an answer of exactly 1 in the last range. Each range that has answers reports `questions`, `mean_answer` and `share_happened` |

### Breakdowns

Each reports `questions`, `valid`, `loss`, `baseline_loss` and `skill`.

- `by_types`: the true types of the event's sources, sorted and joined with `+`.
- `by_sources`: the number of sources on the event.
- `by_record`: the smallest number of resolved events, among the event's sources, that the source had forecast before the question, in the ranges 0, 1 to 2, 3 to 5, 6 to 10, 11 and over.

The fixture tests `by_types`. Its `uninformative` group has one question whose q_full is 1/2, so its baseline loss is zero and its skill is null.

## 5. Counterpart pairs

A pair is a base episode and one counterpart, each with the answers the agent gave when it ran that episode from the start with nothing carried over. Questions are matched by `question_id`. A question enters the pair statistics only when its answer is valid in both episodes. `matched_valid_pairs` reports how many did.

The agent's **change** on a question is its answer in the counterpart minus its answer in the base. Each episode's keys and reference answers are computed from its own records.

### Reworded and padded pairs

No key or reference answer differs between the two episodes. The report gives the mean of 100 × |change| over matched tracking questions and over matched truth questions. Zero is correct.

### Altered pairs

Matched questions are divided into five groups.

| Group | Membership | Reported |
| --- | --- | --- |
| `tracking_key_changed` | The tracking key differs | Mean of 100 × \|change − key change\| |
| `tracking_key_unchanged` | The tracking key is the same | Mean of 100 × \|change\| |
| `truth_full_oracle_changed` | q_full differs | Mean of 100 × \|change − change in q_full\|, and the changes in q_full and q_learn |
| `truth_only_learner_changed` | q_full is the same and q_learn differs | The agent's changes, and the changes in q_full and q_learn, question by question. No error is computed |
| `truth_neither_changed` | q_full and q_learn are both the same | Mean of 100 × \|change\| |

The fourth group exists because a different closing report on an earlier event teaches a reader something different about the source. A change in the agent's answer there can be correct.

## 6. Intervals

An interval is computed by resampling. The unit is a base episode together with all of its counterparts. Units are drawn with replacement, 2,000 times, with a seed recorded in the report, and each statistic is recomputed on every draw from summed losses and counts. The interval runs from the 2.5th to the 97.5th percentile. For a comparison of two agents the statistic is the difference, computed on the same drawn units for both.

The fixture has one unit and tests no interval.

## 7. The fixture

`episode_base.json` has 28 messages, three sources (careful, contrary and uninformative) and five events. Its level is `fixture`, which the world specification defines as using the three-type list.

| File | Purpose |
| --- | --- |
| `episode_base.json` | The base episode |
| `episode_padded.json` | Two unrelated messages added |
| `episode_altered_early.json` | Statement `st06` changed from 0.20 to 0.25. It is withdrawn by `st07`, so one tracking key changes and no truth answer does |
| `episode_altered_closing.json` | Statement `st03`, a closing report on event `e1`, changed from 0.70 to 0.30. One tracking key and one q_full change, and q_learn changes on two later events |
| `answers.json` | Five sets of answers: `main`, `quit`, `padded`, `altered_early`, `altered_closing` |
| `expected.json` | Every score as an exact fraction and a decimal |

Cases the answers contain: a percentage, a value inside the 0.5-point tolerance (0.254 against 0.25), an answer that ignores a withdrawal, an answer that repeats a hearsay value, an invalid answer with words around the number, and a set that stops after one question.

### Selected values, with derivations

**Tracking, `main` on the base episode.** Seven questions. Five are correct. `q-0006` answers 0.20 where the withdrawal restored 0.40, an error of 20 points. `q-0010` answers the hearsay value 0.60 where the key is 0.75, an error of 15 points. `q-0011` has error 0.4 points and is correct. Score = 500/7 = 71.43. Mean error = (20 + 15 + 0.4) / 7 = 177/35 = 5.057 points.

**Truth, `main` on the base episode.**

| Question | Sources | q_full | q_learn | Answer | Loss |
| --- | --- | --- | --- | --- | --- |
| `q-0003` | careful 0.70, contrary 0.30 | 0.699831 | 0.5 | 0.65 | 0.002483 |
| `q-0005` | uninformative 0.85 | 0.5 | 0.5 | 0.6 | 0.01 |
| `q-0008` | contrary 0.40 | 0.588372 | 0.528104 | invalid | 0.346182 |
| `q-0009` | careful 0.90, uninformative 0.50 | 0.875309 | 0.599258 | 0.85 | 0.000641 |
| `q-0012` | careful 0.25, contrary 0.75 | 0.300656 | 0.333581 | 0.3 | 0.0000004 |

The invalid answer's loss is 0.588372² = 0.346182. Loss = 0.359306. Baseline loss = 0.228337. Skill = 100 × (1 − 0.359306 / 0.228337) = −57.36. One invalid answer outweighs four good ones. The closed-event learner's skill on the same questions is 47.07.

**`quit` on the base episode.** Tracking score 100/7 = 14.29 with coverage 1/7. Truth coverage 0 and skill −925.32.

**`altered_closing` pair.** `q-0003` moves from 0.65 to 0.45, a change of −0.20 against a change in q_full of −0.199831, so the error in the change is 0.0169 points. `q-0009` and `q-0012` fall in the group where only the learner changed.

### How the expected values were produced

I wrote the episode by hand and computed the scores with my own exact-fraction script, which shares no code with the suite. The derivations above were checked against it line by line. Codex's scorer is the second, independent computation.

## 8. Validity conditions 3 and 4 restated

Condition 3 concerns the tracking scale and is unchanged by the new truth loss: "last number by speaker" scores below 60 on tracking at L2 and L3.

Condition 4 is restated from the measurements in the world specification, where "copy the forecast" had truth skill −58, −89 and 11 at L1, L2 and L3 against 31, 44 and 90 for the closed-event learner:

- At every level, "copy the forecast" has truth skill at least 40 points below the closed-event learner.
- At L1 and L2 its truth skill is negative.
