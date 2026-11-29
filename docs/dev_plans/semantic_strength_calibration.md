# Experiment #9 plan: semantic strength and uncertainty calibration

Status: draft for review by Charlie and Codex. Nothing in this plan has been implemented.

Sources: row 9 of [AI-eval-experiments.csv](../AI-eval-experiments.csv) and Codex's proposal in [experiment-shortlist.md](../experiment-shortlist.md).

## 1. What we are trying to learn

A reader of a forecast does two different jobs. The first is reading: working out what probability the speaker stated. The second is judging: deciding how likely the event really is, given what is known about how trustworthy that speaker is. A model can do the first job perfectly and still fail the second by repeating an unreliable speaker's number as if it were fact.

The experiment measures the two jobs separately, on two tasks:

- **Extraction task.** The model reads a short passage and reports the probability that a named speaker currently assigns to a named event. The correct answer is fixed by the passage alone.
- **Truth task.** The model reads one or more forecasts plus a description of each source's past accuracy, and reports the probability that the event actually happens. The correct answer is fixed by a simulator whose rules we write.

On each task we compare three methods named in the CSV row:

| Method | What it does | Tasks |
| --- | --- | --- |
| Single pass | One model call with one question wording. The answer is the number returned. | Both |
| Repeated probes | Several model calls on the same passage, each with a differently worded question. The answer is the median of the returned numbers. | Both |
| Provenance-aware weighting | Extract each source's stated probability with a model call, then combine the extracted numbers with an explicit calculation that uses each source's accuracy record. | Truth only |

## 2. Review of the starting proposal

The shortlist proposal is a sound first session. Six points in it need a decision before any code is written. Each one has a recommended change.

**2.1 The pilot as written will probably show zero error for every model.** The 12 pilot forecasts use explicit percentages, fractions and complements with one speaker. Current frontier models read "three-in-four" as 0.75 reliably. The shortlist accepts this and defers harder cases to a later session. Recommendation: put two difficulty tiers into the first pilot (section 4.2), six families each, so that the first session can already show where errors begin. The cost is six harder families to review instead of six easy ones.

**2.2 "Repeated probes" has no effect to measure when answers do not vary.** The median of three answers differs from a single answer only if the three answers differ. On explicit fractions they will not. Two changes follow. First, repeated probes should be evaluated mainly on the harder tier and on the truth task. Second, the comparison needs a control that spends the same number of calls on the same wording three times. Without it, an improvement from repeated probes cannot be attributed to varied wording as opposed to plain resampling.

**2.3 The proposed truth simulator rewards copying a number from the prompt.** The shortlist's example gives the event a 50% prior and a source whose accuracy is 80% for either outcome. The correct posterior after a "yes" is then 0.80, which is the accuracy figure printed in the prompt. A model that echoes that figure scores perfectly without reasoning about reliability. The simulator must produce cases where the correct answer differs from every number in the prompt (section 5).

**2.4 The truth task as proposed duplicates experiment #1.** Experiment #1 (owner: Khellar Crawford's team) already covers binary reports from sources with known reliability, scored against a Bayesian oracle. Experiment #9 should keep its truth task tied to language: sources state probabilities in words, and a source's reliability is how well its stated probabilities have matched outcomes. Section 5 is built this way. Charlie should confirm the boundary with Khellar's team.

**2.5 The answer key must not depend on a model that is also being tested.** The shortlist has Claude label passages. Claude models and OpenAI models will both be test subjects. If either model's reading defines the key, that model is scored against itself. Recommendation: the key comes from a structured record written before the passage (section 4.1). Model labelling is used only to detect ambiguous passages, and a human resolves every disagreement.

**2.6 "100 paired utterances" needs one fixed meaning.** This plan reads it the way the shortlist does: 100 families, where a family is one base forecast plus its variants. At four or more variants per family, that is at least 400 extraction items.

## 3. Roles

Three partners work on this: Charlie, Codex and Claude.

| Partner | Owns | Reviews |
| --- | --- | --- |
| Charlie | Choice of forecast settings; final ruling on every ambiguous passage; choice of models under test; go or no-go at each phase gate | Results tables before anything is shared outside the group |
| Codex | Drafting family records and passages from Charlie's settings; the runner, model adapters, response cache and scorer; the results tables | Claude's simulator specification and oracle derivation |
| Claude | Blind labelling of passages; the truth-simulator specification and its exact oracle; the statistical analysis specification; scorer test cases | Codex's runner and scorer code |

Working rules:

1. **Each piece of work is reviewed by the partner who did not write it.** Codex's code is reviewed by Claude. Claude's specifications are reviewed by Codex. Charlie settles disagreements.
2. **Blind labelling is done by a fresh Claude session that is given only the passage file.** The session that wrote this plan has seen the shortlist's worked examples and their answers, so it is not blind for those four items.
3. **Commit order provides the audit trail for blindness.** Codex commits the passage file without answers. Claude commits its labels. Only then does Codex commit the answer key. The git history shows the labels existed before the key was visible in the repository.
4. **The answer key, prompts and scoring configuration are committed before any model under test is run.** Each run log records the commit hash it ran against.
5. **Handoffs happen through files in the repository**, not through pasted chat text. Each partner's task ends with a committed file that the next partner's task names as input.

## 4. Extraction task

### 4.1 Data model

Every family starts as a structured record. The passage is written from the record, and the answer key is read from the record. No one derives the key by reading the passage.

A family record contains:

- `family_id` and `tier` (A or B, defined in 4.2).
- `event`: the event being forecast, stated as a sentence that is true or false (for example "the parcel arrives today").
- `speaker`: the person whose forecast is asked about.
- `base`: the speaker's stated probability for `event`, as a number.
- `variants`: a list. Each variant has a `kind`, the passage text, and the expected answer.

Variant kinds:

| Kind | Edit applied to the base passage | Expected answer |
| --- | --- | --- |
| `base` | None | The base probability |
| `paraphrase` | Same forecast in different words, including restating it as the probability of the opposite outcome | Same as base |
| `irrelevant_context` | Added sentences that do not change what the speaker stated | Same as base |
| `revision` | Added sentence in which the same speaker states a new probability | The new probability |

Files:

- `items.jsonl`: one line per variant with `item_id`, passage and question. No answers. This is the only file the blind labeller and the models under test see.
- `key.jsonl`: `item_id`, expected answer, family, variant kind, tier.
- `families.yaml`: the source records from which both files are generated.

### 4.2 Difficulty tiers

- **Tier A, explicit single speaker.** One speaker, one event, probability given as a percentage, fraction or the complement of one. These are the shortlist's cases. Expected result: near-zero error. Their purpose is to verify the pipeline and to set the baseline for the invariance measurements.
- **Tier B, structured difficulty with an exact answer.** The answer is still a single defensible number, and reaching it requires tracking structure:
  - two speakers with different forecasts, question about one of them;
  - a forecast about a related but different event in the same passage (arrival today versus arrival this week);
  - a revision stated relative to the earlier figure ("she halved her estimate");
  - odds wording ("three to one against");
  - a revision that the speaker then withdraws.
- **Tier C, verbal phrases ("a good chance", "almost certainly").** Deferred to phase 3. These have no single correct number. Section 7 covers how they would be scored.

Pilot size: 6 tier A families and 6 tier B families, 4 variants each, 48 items.

### 4.3 Authoring and review procedure

1. Charlie picks 12 everyday settings and, for each, the event and the speaker.
2. Codex writes `families.yaml` and generates `items.jsonl`. Codex commits `items.jsonl` only.
3. A fresh Claude session labels every item in `items.jsonl` with a probability and a free-text note where the passage admits more than one reading. Claude commits `labels_claude.jsonl`.
4. Charlie labels the same file independently, without the key open. Twelve families take a few minutes.
5. Codex commits `key.jsonl` and a disagreement table: every item where either label differs from the key by more than 0.01.
6. Charlie rules on each disagreement: fix the passage, fix the record, or remove the family. A removed family is replaced and the replacement goes through steps 2 to 5.

An item enters the benchmark only when the record, Claude's label and Charlie's label agree.

### 4.4 Running the models

- Each item is sent in its own stateless call. Item order is shuffled with a recorded seed. No call contains another item, so a variant cannot reveal its sibling's answer.
- The response format is one number from 0 to 1. The parser accepts a bare decimal or a percentage. Anything else is recorded as invalid and counted, never silently repaired.
- Single pass uses probe wording 1. Repeated probes uses wordings 1, 2 and 3 in three separate calls and takes the median. The same-wording control uses wording 1 three times and takes the median.
- Every raw response is stored with model identifier, provider-reported model version, sampling settings, prompt text, timestamp and token counts.
- Sampling temperature is left at each provider's default and recorded. Setting it to zero would make the same-wording control degenerate, and some providers no longer expose it.

### 4.5 Scoring

Symbols used in this section:

| Symbol | Meaning |
| --- | --- |
| e | Expected answer for an item, read from `key.jsonl` |
| a | The method's answer for that item: the single returned number, or the median across calls |
| e_base, a_base | The same two quantities for the `base` variant of the item's family |

Metrics, each reported per model, per method and per tier:

- **Extraction error**: |a − e|, in percentage points, averaged over items.
- **Invariance gap**: |a − a_base| on `paraphrase` and `irrelevant_context` variants. The edit left the stated forecast unchanged, so the correct gap is zero.
- **Revision-change error**: |(a − a_base) − (e − e_base)| on `revision` variants. This compares the change the model reported with the change the speaker made.
- **Invalid-response rate**: share of calls whose output the parser rejected.
- **Calls and tokens per item**, so that any gain from repeated probes is shown beside its cost.

The invariance gap and the revision-change error are read together. A method that returns 0.75 for every item has an invariance gap of zero and a large revision-change error.

Uncertainty: variants of one family are not independent. Confidence intervals come from a bootstrap that resamples whole families. With 12 families the intervals will be wide; the pilot is for finding failure types, and the 100-family set is for estimating rates.

Reference answerers, run through the same scorer as tests of the scorer:

- an answerer that returns the key (all errors must be zero);
- an answerer that always returns 0.75;
- an answerer that returns the first number a regular expression finds in the passage.

The third one is also a measurement. Any tier on which it scores near zero error is a tier where the passages can be answered without reading, and those families need rewriting.

## 5. Truth task

### 5.1 Design

Each simulated event has a hidden true probability. Each source sees that probability imperfectly and states its own number, in words, in the passage. Sources differ in how their stated numbers relate to the truth: one is accurate, one overstates its confidence, one is close to uninformative. The prompt describes each source's past record. The model must report how likely the event is.

Symbols used in this section:

| Symbol | Meaning |
| --- | --- |
| p | Hidden true probability of the event, drawn by the simulator from a fixed grid such as {0.1, 0.2, …, 0.9} |
| o | Outcome of the event, 1 or 0, drawn as a Bernoulli trial with success probability p |
| s_j | Probability stated by source j in the passage |
| logit(x) | log(x / (1 − x)), the log-odds of a probability x |
| α_j | Source j's confidence scaling. Above 1 the source states probabilities further from 0.5 than the truth; below 1, closer |
| β_j | Source j's constant lean toward "yes" (positive) or "no" (negative), in log-odds |
| σ_j | Standard deviation of source j's random error, in log-odds |
| p* | The oracle answer: the expected value of p given every stated probability in the passage and the true parameters of every source |
| q | The method's answer on the truth task |

Generator: logit(s_j) = α_j · logit(p) + β_j + noise, where the noise is normal with mean 0 and standard deviation σ_j, drawn independently per source. The stated probability is rounded to a value that reads naturally in a sentence.

Oracle: because p lives on a small grid, p* is computed exactly by enumerating the grid, multiplying the prior weight of each grid value by the likelihood of each observed s_j under the generator, normalising, and taking the mean. No approximation is involved, and the computation is short enough to verify by hand on a two-source example.

Reliability information in the prompt: a table per source showing, for each band of stated probability, how often the event happened in that source's past forecasts. The table is computed from the generator with enough simulated history that it matches the true parameters to within rounding. All three methods receive the same table.

This design answers the two objections in section 2. The correct answer for an overconfident source stating 0.9 is well below 0.9 and equals no number printed in the prompt. Reliability is a property of how a source uses probability language, which experiment #1 does not cover.

### 5.2 Methods on the truth task

- **Single pass**: the model sees the passage and the reliability tables and returns q.
- **Repeated probes**: three differently worded questions, median of the three answers. The same-wording control applies here as well.
- **Provenance-aware weighting**: a model call extracts each s_j from the passage (the extraction task, reused). Code then maps each s_j through its source's reliability table to a corrected probability and pools the corrected values in log-odds, weighting each source by how informative its table is. The exact pooling rule is part of Claude's specification and must be fixed before held-out events are generated.

Provenance-aware weighting is not the oracle. It works from extracted numbers and the printed tables. The oracle works from the true parameters. The gap between them is itself a result.

### 5.3 Scoring

- **Oracle error**: |q − p*|, averaged over events. This is the low-variance measure, since it does not depend on the random outcome o.
- **Brier score**: mean of (q − o)² over events, with the oracle's own Brier score shown beside it as the best achievable value.
- **Calibration table**: events grouped into bands by q, with the mean q and the observed frequency of o = 1 in each band.
- **Source-trust slope**: across events that share p but differ in source type, how much q moves toward an unreliable source's stated number. A method that ignores reliability moves fully; the oracle moves by a computable amount.

Pilot size: 3 source types, single-source and two-source passages, 60 events. Calibration bands need several hundred events to be informative, so the pilot reports oracle error and the full run reports calibration.

## 6. Shared code

The repository's README describes it as a home for several test suites. Model access, response caching, run logging and bootstrap statistics will be needed by experiments #12 and #6 as well, so they are written once as shared modules and experiment #9 is their first caller.

Proposed layout:

```
pyproject.toml
src/benchmarking_ai/
  models/          one adapter per provider behind a single call interface
  runlog/          append-only record of every call; response cache keyed by model, prompt and settings
  stats/           family-level bootstrap, calibration bands
  suites/semantic_strength/
    families.py    record schema; generation of items.jsonl and key.jsonl
    probes.py      question wordings
    methods.py     single pass, repeated probes, same-wording control, provenance-aware weighting
    simulator.py   truth-task generator and exact oracle
    score.py       metrics from sections 4.5 and 5.3
data/semantic_strength/
  pilot/           families.yaml, items.jsonl, key.jsonl, labels_*.jsonl
results/semantic_strength/
tests/
docs/dev_plans/
```

Python is proposed because all three partners can read and run it and because the statistics are a few lines of NumPy. Codex should say so if a different choice suits the runner better.

## 7. Phases and gates

Each phase ends with a gate. Charlie decides at each gate whether to continue, revise or stop.

### Phase 0: decisions and scaffolding

| Step | Owner | Output |
| --- | --- | --- |
| Answer the open questions in section 9 | Charlie | Answers recorded in this file |
| Review this plan and record objections | Codex | Comments or edits to this file |
| Create package layout, model adapter interface, run log | Codex | Code plus one passing end-to-end call per provider |
| Write scorer test cases from the three reference answerers | Claude | `tests/` cases with hand-computed expected values |

Gate: the plan has no unresolved objection, and one item can travel from `items.jsonl` through a model to a scored row.

### Phase 1: extraction pilot

| Step | Owner | Output |
| --- | --- | --- |
| Pick 12 settings | Charlie | List of setting, event, speaker |
| Draft families and generate items | Codex | `families.yaml`, `items.jsonl` committed |
| Blind labelling | Claude (fresh session), Charlie | `labels_claude.jsonl`, `labels_charlie.jsonl` |
| Commit key and disagreement table | Codex | `key.jsonl`, `disagreements.md` |
| Rule on disagreements | Charlie | Final 48 items |
| Implement and review scorer | Codex writes, Claude reviews | Scorer passing Claude's test cases |
| Run all methods on all chosen models | Codex | Raw run log, case-level table, summary table |
| Read the failures | All three | Short written note per failure type |

Gate: the case-level table exists and each nonzero error has been classified as a model error, an ambiguous passage or a parsing fault. Decision: which tier B structures produced model errors and should be multiplied in phase 3.

### Phase 2: truth-task pilot

| Step | Owner | Output |
| --- | --- | --- |
| Write the simulator and oracle specification, with a worked two-source example | Claude | Section added to this file or a companion file |
| Review the specification; reproduce the worked example independently | Codex | Confirmation or corrections |
| Implement simulator, oracle, provenance-aware weighting | Codex | Code; oracle matches the worked example |
| Check passages for the truth task through the section 4.3 procedure | Codex, Claude, Charlie | Reviewed passages |
| Run and score 60 events | Codex | Oracle-error table per method and source type |

Gate: the oracle's Brier score is better than every method's on the pilot, the echo strategy (return the stated number unchanged) is measurably worse than the oracle on the overconfident and uninformative sources, and the results separate at least two methods. If the echo strategy matches the oracle, the source parameters are too mild and are adjusted on development events only.

### Phase 3: full set

- Expand to 100 extraction families, weighted toward the tier B structures that produced errors in phase 1.
- Split families into development and held-out sets before expansion. Probe wordings, parser rules and the pooling rule may be changed using development results only. They are frozen by commit before the held-out set is run.
- Generate the full truth-task event set (several hundred events) from fresh seeds after the freeze.
- Tier C, verbal phrases, if Charlie wants it: each phrase gets an acceptable range taken from published human studies of probability phrases, agreed by the reviewers before any model is run. Scoring is range membership and ordering consistency ("almost certain" above "likely" above "possible"), not error against a point value.

Gate: frozen commit hash recorded; held-out run completed once.

### Phase 4: report

A results document with the case-level tables, family-bootstrap intervals, the calibration table, cost per method, and a list of every item removed during review with the reason. Codex drafts the tables, Claude drafts the analysis text, Charlie edits and approves.

## 8. Alternatives considered

| Decision | Chosen | Alternative | Why the alternative was not chosen |
| --- | --- | --- | --- |
| Pilot content | Two tiers, 6 easy and 6 structured families | Shortlist's 12 explicit single-speaker families | Lower review effort, but the likely result is zero error everywhere and a second session is needed before any model difference appears |
| Source of the answer key | Structured record written before the passage | A reviewer reads each passage and writes the answer | Faster to start, but the key then depends on a reader, and two of the readers are models under test |
| Blind labeller | Fresh Claude session plus Charlie | Claude only, as in the shortlist | Less of Charlie's time, but leaves no human check on passages that Claude and the record happen to read the same wrong way |
| Truth simulator | Sources state probabilities with a per-source distortion | Shortlist's binary report with one symmetric accuracy figure and a 50% prior | Simpler oracle, but the correct answer equals a number printed in the prompt, and the design overlaps experiment #1 |
| Repeated-probe aggregation | Median of three differently worded questions, with a same-wording control | Median of three without the control | One fewer condition to run, but a gain could not be attributed to varied wording |
| Truth-task score | Oracle error as primary, Brier and calibration alongside | Brier score against outcomes only, as the CSV row lists | Matches the CSV wording, but outcome noise at pilot sizes would hide differences between methods |
| Code location | Shared modules for model access, logging and statistics | Everything inside one experiment #9 folder | Quicker for one experiment; experiments #12 and #6 would then copy or rewrite the same parts |

## 9. Open questions for Charlie

1. **Which models are under test?** Recommendation: one current OpenAI model, one current Claude model and one much smaller model. The small model shows whether the metrics can separate systems at all.
2. **Does "semantic strength" refer to the strength component of a PLN truth value?** If the intended use is to populate truth values in Omega's AtomSpace from text, the extraction task should also report a confidence value and an Omega or PLN pipeline should be one of the compared systems. The CSV row for #9 names only LLM methods, so this plan assumes no Omega integration.
3. **Is the two-tier pilot acceptable**, or do you want the shortlist's simpler 12-family pilot first?
4. **Is the boundary with experiment #1 in section 2.4 acceptable to Khellar's team?**
5. **Should experiment #9 take the Owner cell in the CSV, and under whose name?**
6. **How should Codex be run for its tasks?** The file `resume-codex` one directory above this repository holds a Codex session identifier. Confirm whether Codex continues in that session and works on branches of this repository.
7. **API access and budget.** The pilot is roughly 48 items × 7 calls per model for extraction and 60 events × 7 calls for truth, under a thousand short calls per model. Confirm which provider keys are available.

## 10. Risks

- **A passage has two defensible readings.** The three-way agreement rule in section 4.3 removes such items before scoring. Every removal is listed in the report.
- **All models score zero error on every tier.** The regular-expression answerer and the small model show whether the items or the models are the reason. If the items are too simple, tier B structures are combined (two speakers plus a relative revision) on development families.
- **Models have seen similar forecast-reading items in training.** Passages are newly written and the truth task uses freshly seeded simulated sources with invented names.
- **Provider model versions change between pilot and full run.** The run log stores the provider-reported version on every call, and the held-out set is run once in a single sitting per model.
- **Parser leniency changes scores.** Parser rules are frozen with the prompts, and the invalid-response rate is reported as its own column.
