# Forecast stream: verbal expressions of likelihood (level LV3)

Written by Claude on 2026-12-01 for Charlie and Codex. It extends [the forecast stream plan](forecast_stream_benchmark.md). Nothing here is built yet. Its companion plans are [L4, tracking that needs inference](forecast_stream_inference_tracking.md) and [the claim stream suite](claim_stream_benchmark.md).

## 1. What this adds and why

In the current levels every forecast states a number. Charlie asked on 2026-12-01 for situations beyond numeric probabilities and chose two: forecasts stated in words, covered here, and claims that are not forecasts, covered in the claim stream plan.

Speakers will say "likely", "I doubt it" or "almost certain". Each speaker means something a little different by the same phrase, and the meaning is hidden. Ravi's "likely" may cover 55% to 65% and Dita's 75% to 85%.

Two consequences follow.

- **The tracking score gets a top that no agent reaches.** A tracking question still asks for the number a speaker currently holds. That number exists in the records and is the key, but the text shows only a phrase. The agent can narrow it down and cannot know it. Careful bookkeeping no longer earns 100.
- **A new ability is measured: learning what each speaker means.** An agent that reads "likely" the same way for everyone loses to one that keeps a per-speaker record of how each person uses words.

This is the subject experiment #9 is named for: the strength a statement expresses, as distinct from whether it is true.

## 2. Design

### Terms and symbols

| Term or symbol | Meaning |
| --- | --- |
| Phrase | One of a fixed, ordered list of verbal expressions, from "almost no chance" to "almost certain" |
| v | A source's standing forecast, a grid value from 0.05 to 0.95, exactly as in the world specification |
| Lexicon | One source's rule for turning a value into a phrase: the grid is cut into consecutive ranges, one per phrase. Higher values never get a weaker phrase |
| Lexicon profile | One of a small published set of lexicons. Each source has one, drawn independently and uniformly, and hidden |
| Anchored statement | A statement that gives a phrase and its number together: "likely, I'd put it at 60%" |
| a | The agent's answer to a tracking question |

### How a statement is worded

The world is drawn exactly as at L3: types, states, closing reports, outcomes and statement paths. Every standing forecast v is still a grid value in the records.

Wording is a layer on top. Each forecast and absolute revision is rendered in one of three ways, chosen on the structure stream:

| Rendering | Text shows | Share at LV3 |
| --- | --- | --- |
| Numeric | The number, as now | 30% |
| Verbal | The phrase that the speaker's lexicon gives for v | 55% |
| Anchored | The phrase and the number | 15% |

Relative revisions and withdrawals are worded as now. "I raise my estimate by ten points", said after a verbal forecast, moves a number the agent never saw.

**An LV3 episode is the L3 episode of the same seed with this layer applied.** Records, keys and truth answers are identical. Only the text differs, and the lexicon profiles are drawn on their own stream. L3's records keep their exact bytes.

### Lexicon profiles

Seven phrases and six profiles. The profiles differ in two ways: where the middle of the scale sits (a cautious speaker says "likely" only from 75%, a generous one from 55%), and how wide the extreme phrases are. The world specification will print all six as tables. A phrase covers two to four grid values in a typical profile.

The profiles are published, as the source-type tables are. Which speaker has which profile is protected by the private seeds.

### What the agent can learn from

1. **Anchored statements.** Each one shows a number that lies inside one phrase's range for that speaker.
2. **Numeric and verbal statements by the same speaker over time.** A speaker who says "likely" and then raises by ten points and says "very likely" reveals something about both ranges.
3. **Outcomes.** Events that follow a speaker's "almost certain" happen at some rate.

### Tracking score at LV3

A tracking question is unchanged in wording: "What probability does Ravi currently give for the ferry sailing on time?"

The loss on one question is the squared distance (a − v)², and an unanswered question takes the largest loss available, as on the truth scale. **Tracking skill** is 100 × (1 − L_agent / L_base), with both losses summed over the level's episodes before dividing. L_base is the loss of the generic reader described below. An agent that knows every hidden number scores 100.

The share-correct score used at L1 to L4 is also reported, for the questions whose answer is fully determined by numeric and anchored text.

Questions are labelled by what the answer depends on: numeric only, a verbal statement by a speaker with anchors, a verbal statement by a speaker without anchors, a relative revision applied to a verbal statement.

### Truth score at LV3

Unchanged. The full oracle knows the true closing reports and the types, so its answers are those of L3. Running one agent on L3 and LV3 with the same seeds isolates what reading words costs on the truth scale: any loss beyond its L3 loss comes from not knowing the reports.

### Reference agents

| Agent | Reads | Tracking answer for a verbal statement | Purpose |
| --- | --- | --- | --- |
| Value reader | Records | The hidden number | Confirms the scale tops out at 100 |
| Lexicon oracle | Records, including each speaker's profile | Middle of the phrase's range in the speaker's true profile | What knowing the meaning is worth. Below 100 because a range is not a number |
| Lexicon learner | Text | For each speaker, weighs the six profiles by how well they fit that speaker's anchored statements, then answers the weighted middle of the phrase's range | An attainable reference that learns each speaker |
| Generic reader | Text | Middle of the phrase's range averaged over the six profiles, the same for every speaker | Bottom of the scale. Skill 0 |

The lexicon learner uses anchored statements only. It ignores what revisions and outcomes reveal, and the specification will say so beside its formula. An agent that uses those can beat it. It is a reference and not a ceiling.

The generic reader and the lexicon learner differ by one design change: a per-speaker record of meaning. A new validity condition requires the learner to beat the generic reader on questions about speakers with anchors, with an interval that excludes zero, and to match it on numeric-only questions.

## 3. Checking the wording

The number behind a phrase is hidden by design, so labellers cannot be asked for it. Blind labelling checks three things instead:

1. For each sentence: speaker, event and kind, as now.
2. For each phrase pair: which expresses the higher probability. The intended order must be the one Charlie and the blind reader give.
3. For anchored sentences: the number, as now.

## 4. Steps

| Step | Owner | Output | Done when |
| --- | --- | --- | --- |
| V1 | Claude | World specification addition: the phrase list, the six profile tables, the rendering shares, the lexicon learner's formula, worked examples and a hand-scored fixture | Codex has recomputed every example |
| V2 | Codex | Review of V1 | Objections answered in notes |
| V3 | Codex | The wording layer in the generator and renderer, development and held-out sentences | Same seed gives identical text. L3 records unchanged |
| V4 | Charlie, blind Claude subagent | Labels as in section 3 | Phrase order confirmed. Sentences match records or are fixed |
| V5 | Claude | Lexicon oracle, lexicon learner and generic reader. Squared-loss tracking skill in the scoring specification | Fixture values reproduced |
| V6 | Codex | Scorer support for tracking skill and the new labels. LV3 reference tables | Tables committed with seeds |
| **Gate** | Charlie | Go or revise | The validity condition holds. Charlie has read one LV3 episode |

## 5. Alternatives considered

| Decision | Chosen | Alternative | Advantage of the alternative | Why not chosen |
| --- | --- | --- | --- | --- |
| What the tracking key is | The hidden number | The phrase itself | Exact and checkable | Reading back a phrase is trivial and measures nothing |
| Meaning of a phrase | Differs by speaker, from a small published set of profiles | One fixed public mapping | Simpler | No per-speaker learning to measure, and a lookup table solves it |
| Meaning of a phrase | Same | A free, continuous lexicon per speaker | More realistic | No exact reference learner. Six profiles give one that can be checked by hand |
| Where it sits | A wording layer over L3 | A new world | Freedom to change sizes | Loses the paired comparison with L3, and the truth references would need rebuilding |
| Comparisons such as "more likely than Dita thinks" | Deferred | Included now | More evidence about meaning, and statements that only give a range | They tie two speakers' lexicons together, so the reference learner could no longer treat speakers one at a time. Added once LV3 has results |
| Tracking loss | Squared distance | Share within half a point | Same as L1 to L4 | Nearly every verbal answer would count as wrong, and partial credit for a close estimate is the point |

## 6. Risks

- **The phrases may carry too little uncertainty.** If each phrase covers two grid values, the lexicon oracle scores close to 100 and the headroom is small. V1 measures the oracle's and the learner's skill by simulation before the tables are fixed, and widens the ranges or cuts the phrase list if needed.
- **Anchors may be too rare or too common.** Too common and every speaker's lexicon is known early. Too rare and the learner cannot beat the generic reader. The share is a level parameter.
- **A phrase's natural meaning may disagree with a profile.** A profile that puts "likely" at 40% would be wrong English. Profiles are constrained so every phrase stays on its natural side of 50%, and step V4 checks the order.

## 7. Order of work across the three plans

Three plans now wait for a go-ahead: L4, this one and the claim stream. They are independent. My recommended order is this plan first, then L4, then the claim stream:

- this plan is the smallest, reuses the most, and gives tracking the unreachable top that prompted L4;
- L4 is specified in outline and reviewed by Codex;
- the claim stream is a new suite and overlaps two experiments owned by another team.

Charlie decides the order.
