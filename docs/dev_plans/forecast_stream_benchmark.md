# Forecast stream benchmark: plan for experiment #9

Written by Claude on 2026-11-29 for Charlie and Codex. This plan replaces [the execution plan](semantic_strength_execution_plan.md). The working rules for two agents sharing one checkout (sections 4 and 5 of that plan) stay in force and are not repeated here.

## 1. Why the plan changed

Charlie set the target on 2026-11-29:

- The deliverable is a text-based benchmark that an agent can engage with, and a way to score how well the agent does.
- No existing agent should be able to complete it perfectly.
- The score should move when an agent's architecture, structure, algorithms or code improve.
- Running agents or models, provider keys and spending are outside Claude's scope. Charlie's group runs the agents.

Charlie then made three design decisions: the benchmark is a stream, the agents under test may use tools and write code, and source reliability is hidden from the agent.

The previous design does not meet the target for four reasons.

| Property of the previous design | Why it misses the target |
| --- | --- |
| The harness calls a model five times per item and compares three calling methods | The agent is supplied by someone else. The suite's job is to hand over text and score what comes back |
| Extraction items are short standalone passages | A capable agent reads them without error. Charlie labelled them and wrote "seems too easy" |
| The truth task prints the whole probability model | An agent that writes code computes every answer exactly |
| Twelve hand-written families | The suite cannot be made harder as agents improve |

## 2. What the benchmark is

The agent works through a long log of messages, one at a time. In the log, people forecast events, change their minds, take changes back, repeat what others said, and talk about unrelated things. Events resolve later in the log and the outcome is announced. At points the log stops and asks the agent a question. The agent answers with one probability and the log continues.

There are two kinds of question.

- **Tracking question**: "What probability does Mara currently give for the ferry sailing on time?" The answer is fixed by the messages so far. Answering needs correct reading of each message and correct bookkeeping of who currently holds which forecast.
- **Truth question**: "How likely is it that the ferry sails on time?" The best answer depends on how reliable each forecaster has been on events that have already resolved. The agent is told that reliability differs between sources and is not told how reliable anyone is.

Difficulty is set by parameters: the length of the log, the number of speakers and events, how often forecasts are revised, how much hearsay and unrelated talk there is, and how varied the wording is. An episode is reproduced from its level and seed.

### Why this meets the target

- **A perfect truth score is unreachable.** The top of the truth scale is an oracle that knows every source's hidden reliability. The agent must estimate reliability from a finite record, so its expected score is strictly below the oracle's.
- **A perfect tracking score is reachable in principle and hard at scale.** Every tracking answer is exact. Getting all of them right in a log of several thousand messages requires the agent to keep an accurate record of every speaker's current forecast on every open event. That is a property of the agent's memory and belief-tracking design.
- **The score is graded.** Each scale runs from simple code baselines to the oracle, at each level. An agent change shows up as movement on a level it previously failed.

### What this plan cannot establish

How far below the top today's agents land is unknown until Charlie's group runs them. The plan produces reference scores from code-only baselines at every level, and the level parameters are independent so the group can set the difficulty where their agents start to fail.

### How the experiment list's wording maps to the stream

| Phrase in row 9 of the CSV | Realisation |
| --- | --- |
| Paired utterances with known expressed probabilities | Every forecast message is generated from a record that holds the stated probability |
| Paraphrases and irrelevant surrounding context | Counterpart episodes: the same underlying log rendered with different wording, or with extra unrelated messages. Answers must not change |
| Genuinely context-changing variants | Counterpart episodes in which one forecast value differs. Answers must change by the known amount |
| Simulated sources with differing reliability | Hidden source types |
| Separate extracting expressed probability from estimating real-world truth | Tracking questions and truth questions, scored on separate scales |
| Single-pass, repeated probes, provenance-aware weighting | Agent designs that Charlie's group may run. The suite does not implement them |
| Calibration against simulated outcomes | Brier score and calibration table on truth questions |

## 3. The simulated world

### Terms

| Term | Meaning |
| --- | --- |
| Episode | One complete log with its questions, generated from a level and a seed |
| Event | Something that will happen or not, with a description and a topic (weather, transport, sport and so on) |
| Source | A named speaker who makes forecasts |
| Standing forecast | The probability a source currently holds for an event, after all of that source's statements so far |
| Closed | An event is closed when the log announces that forecasting on it has ended. No standing forecast for it changes afterwards |
| Resolved | An event is resolved when the log announces whether it happened |
| Frame | A sentence pattern used to word a message |

### Symbols

| Symbol | Meaning |
| --- | --- |
| w | The hidden state of one event, one of five levels |
| θ_w | The probability that the event happens in state w: 0.1, 0.3, 0.5, 0.7, 0.9 |
| r | A report: a source's standing forecast for an event at the moment the event closes, on a grid from 0.05 to 0.95 in steps of 0.05 |
| t | A source's type: a table giving the probability of each report in each hidden state |
| P(r \| w, t) | The entry of type t's table for report r in state w |
| H_s | The record of source s at some point in the log: its closing reports on resolved events, each with the outcome |
| q | The agent's answer to a truth question |
| q_full | The full oracle's answer: the event probability given every closing report and the true type of every source |
| q_learn | The learner reference's answer: the event probability given every closing report and every source's record, knowing the list of possible types and not which source has which |

### How an event is generated

1. The event's hidden state w is drawn uniformly from the five levels.
2. Each source assigned to the event draws its closing report r from P(r | w, t).
3. The generator builds each source's path of statements so that it ends at r. Earlier values on the path are drawn from a fixed distribution that depends only on r. Given r, the earlier values carry no information about w or t.
4. The outcome is drawn with probability θ_w.

Step 3 keeps the two question kinds separate. Tracking questions may be asked at any time and concern whatever the standing forecast is at that moment. Truth questions are asked only after the event closes and before it resolves, so the evidence for them is the set of closing reports.

### Source types

| Type | Behaviour | What a correct reader does with its report |
| --- | --- | --- |
| Careful | Reports close to θ_w | Trusts it, slightly discounted |
| Overconfident | Reports further from 0.5 than θ_w | Pulls it back toward 0.5 |
| Hedger | Reports closer to 0.5 than θ_w | Pushes it away from 0.5 |
| Contrary | Reports close to 1 − θ_w | Reverses it |
| Uninformative | Reports uniformly at random | Ignores it |

Each table is a peak value on the grid with a small symmetric spread of ±0.10. Claude's specification fixes the exact tables. Levels 1 and 2 use careful, contrary and uninformative. Level 3 and above use all five.

The agent's briefing says, in plain words and without numbers, that sources differ in reliability, that a source's reliability is a fixed trait within an episode unless the level says otherwise, that some sources overstate or understate, and that some are usually wrong.

### Message kinds

| Kind | Example | Effect on standing forecasts |
| --- | --- | --- |
| Forecast | "Ravi gives the 9 a.m. ferry three chances in four of sailing on time." | Sets Ravi's standing forecast |
| Absolute revision | "Ravi now says 40%." | Replaces it |
| Relative revision | "Ravi has halved his estimate." | Replaces it with a computed value |
| Withdrawal | "Ravi takes back his last change." | Restores the previous value |
| Hearsay | "Dita says Ravi put it at 60%." | None. Dita has not forecast, and Ravi's own statements decide his standing forecast. Hearsay may be out of date |
| Unrelated | "The harbour café has new chairs." | None |
| Closure | "Forecasts on the 9 a.m. ferry are now closed." | Freezes all standing forecasts for the event |
| Resolution | "The 9 a.m. ferry sailed on time." | Adds one entry to each participating source's record |
| Question | "QUESTION q-0412: ..." | None. The log waits for the agent's answer |

Stated probabilities appear as percentages, fractions, odds for and against, and as the chance of the opposite outcome. Later messages may refer to a speaker by role or pronoun and to an event by a short name.

### Levels

Every row is a parameter the generator accepts on its own. The named levels are fixed combinations so that results are comparable.

| Parameter | L1 | L2 | L3 | L4 | L5 |
| --- | --- | --- | --- | --- | --- |
| Messages | 40 | 150 | 500 | 2,000 | 8,000 |
| Sources | 3 | 6 | 10 | 20 | 40 |
| Events | 6 | 20 | 60 | 200 | 800 |
| Events open at once, at most | 2 | 4 | 8 | 15 | 30 |
| Revision kinds | absolute | + withdrawal | + relative | + relative to another speaker | same |
| Hearsay share of messages | 0 | 5% | 10%, some out of date | 15% | 15% |
| Unrelated share of messages | 10% | 25% | 30% | 35% | 40% |
| Reference by role, pronoun, short name | no | no | yes | yes | yes |
| Source types | 3 | 3 | 5 | 5 | 5 |
| Reliability differs by topic | no | no | no | yes | yes |
| Reliability changes during the episode | no | no | no | no | yes |
| Groups of sources that copy one member | no | no | no | no | yes |
| Questions | 12 | 40 | 120 | 400 | 1,200 |

The first build covers L1 to L3. L4 and L5 add world features whose oracle needs its own specification, and they are built after L1 to L3 have reference scores.

## 4. How an agent engages

### Protocol

The suite provides an episode server that speaks plain text over standard input and output.

```
$ python -m forecast_stream serve --episode <episode-id>
BRIEFING
<several lines of plain-language rules>
END BRIEFING
[0001] Lena: The harbour café has new chairs.
[0002] Ravi gives the 9 a.m. ferry three chances in four of sailing on time.
...
QUESTION q-0007: What probability does Ravi currently give for the 9 a.m. ferry sailing on time? Answer with one number from 0 to 1.
```

After a `QUESTION` line the server waits for one line of the form `q-0007 0.75` and then continues. The agent cannot read ahead of an unanswered question. A Python class offers the same steps to an agent that runs in the same process.

The server writes a transcript: every message sent, every answer received and the time of each. Scoring reads the transcript and regenerates the key from the episode's level and seed.

### Answer format

The existing parser applies: one bare decimal from 0 to 1 or one bare percentage, ASCII digits. Any other text is recorded as invalid and counted as no answer.

### Keeping the test honest

The generator, the frames and the seeds are in the repository. An agent that can read them can rebuild the key. Three rules follow.

1. The agent under test runs where it can reach the server's text and nothing else in this repository.
2. An episode is addressed by an opaque identifier. A private file maps identifiers to level and seed. Charlie's group keeps the mapping for evaluation episodes out of the repository.
3. The frame bank is split. Development episodes use the development frames. Evaluation episodes also use frames that appear in no development episode, so a parser written against the development wording fails on part of the evaluation wording.

## 5. Scoring

### Tracking scale

For each tracking question, the error is the absolute difference between the answer and the key in percentage points. An unanswered question counts as the worst possible error for that question.

- **Tracking score**: the share of tracking questions answered within 0.5 points of the key. Reported from 0 to 100.
- **Mean tracking error**, in points.
- **Breakdown by what the question tests**: plain forecast, after an absolute revision, after a relative revision, after a withdrawal, hearsay about the speaker exists, reference by role or pronoun, and distance in messages since the deciding statement.

### Truth scale

- **Truth skill**: 100 × (L_base − L_agent) / (L_base − L_full), where L is the mean absolute difference from q_full over truth questions, L_base is that loss for a fixed answer of 0.5, and L_full is zero. An agent that always answers 0.5 scores 0. The full oracle scores 100.
- **Learner reference line**: the truth skill of q_learn on the same episode, computed by the suite. It marks what is attainable by a reader who knows the list of types and learns each source from its record. An agent is not given the list, so the line is a reference and not a ceiling.
- **Brier score** against outcomes, shown beside the Brier scores of q_full and q_learn, and a calibration table grouping questions by q.
- **Breakdown** by the true type of the sources involved, by length of their records at the time of the question, and by number of sources on the event.

### Counterpart episodes

Three kinds of counterpart share one underlying log:

- **Reworded**: every message rendered with a different frame and number format.
- **Padded**: additional unrelated messages inserted.
- **Altered**: one forecast value changed.

For reworded and padded pairs, the report is the mean absolute difference between the agent's answers to matching questions. The correct difference is zero. For altered pairs, the report is the error in the agent's change against the key's change, on the questions the alteration affects, and the mean absolute change on the questions it does not affect.

### Reference agents

These are code, contain no model, and run in seconds. The suite publishes their scores at every level.

| Reference agent | Purpose |
| --- | --- |
| Full oracle | Top of the truth scale |
| Learner reference | Attainable reference on the truth scale |
| Key reader | Returns the tracking key. Confirms the tracking scale tops out at 100 |
| Always 0.5 | Bottom of the truth scale |
| Copy the forecast | Truth answer is the mean of the closing reports. Shows the cost of ignoring reliability |
| Majority count | Per source, counts closing reports on the right and wrong side of 0.5, then trusts, reverses or ignores. A simple reliability rule |
| Last number seen | Tracking answer is the most recent number in the log. Shows how much of tracking is trivial |
| Last number by speaker | Tracking answer is the most recent number in a message naming the speaker. Ignores withdrawals, relative revisions and hearsay |

### Comparing two agents or two versions of one agent

Both run the same episodes. The scorer reports the per-episode difference on each scale with an interval from resampling episodes.

### Validity conditions for a level

A level's results are published as usable only if all of these hold on its development episodes:

1. The key reader scores 100 on tracking and the full oracle scores 100 on truth.
2. The learner reference's truth skill is below 100 and above the majority-count agent's.
3. "Last number by speaker" scores below 60 on tracking at L2 and above.
4. "Copy the forecast" scores at least 20 points of truth skill below the learner reference. At L1 and L2, where a source is as likely to be contrary as careful, its truth skill is near zero or negative.
5. An independent implementation of the tracking key agrees with the generator's key on every question.

## 6. What happens to the existing work

Everything is migrated in this change. Nothing from the previous design is kept as a second mode.

| Existing piece | Outcome |
| --- | --- |
| `parser.py` and `parser_cases.json` | Kept unchanged |
| `truth.py` reference calculation | Generalised to five states, the report grid and five types. Becomes the full oracle and the learner reference |
| `truth/spec.md` revision 2 | Superseded by the world specification in step W1. Its worked examples are recomputed for the new tables |
| Sentence styles in `truth_pilot.py` and the 14 labelled templates | Become the first entries of the frame bank. Their labels stay valid |
| `score.py` | Rewritten to read transcripts. Family resampling becomes episode resampling |
| `draws.py`, `replay.py`, the five-draw fixture and its test | Removed. The agent decides how many times to consult a model, and the transcript replaces the journal |
| `data/dev_pair`, `data/pilot` (the ten families Codex published), `results/truth_revision_2` | Removed from the suite. Charlie does not need to label the 40 pilot items |
| `data/pilot/settings.md` | Its ten situations become event topics and speaker names for the generator |
| The blind-labelling procedure | Applied to frames and to a random sample of rendered messages |
| Package and directory name | Renamed from `semantic_strength` to `forecast_stream` |

Steps E9 to E13 and T4 to T5 of the execution plan are cancelled. Gate G1 stands as a record that the parser, the scoring arithmetic and the labelling procedure were verified.

## 7. Roles

| Partner | Owns | Reviews |
| --- | --- | --- |
| Charlie | Level definitions, the briefing text the agent sees, blind labels on frames and sampled messages, gate decisions, the private evaluation mapping | Reference-score tables before anyone outside the group sees them |
| Codex | Generator, frame bank and renderer, episode server, transcript scorer, reference agents that need the renderer | Claude's world specification and independent key |
| Claude | World specification (type tables, path distribution, full oracle, learner reference), independent tracking key, hand-scored fixture episode, scoring specification and its tests, the code-only reference agents for truth | Codex's generator, server and scorer |

The independent tracking key matters because the generator both writes each message and computes the key. An error in the generator's bookkeeping would be invisible to its own tests. Claude writes a second implementation that reads the message records and derives every standing forecast, and the two must agree on every question.

## 8. Steps

| Step | Owner | Input | Output | Done when |
| --- | --- | --- | --- | --- |
| W1 | Claude | This plan | `forecast_stream/spec/world.md`: the five type tables, the path distribution, the message-record schema, closure and resolution rules, and exact formulas for q_full and q_learn with worked examples | Codex has recomputed every example |
| W2 | Claude | W1 | `spec/scoring.md` and a hand-scored fixture: one episode of about 30 messages written by hand as records, with a transcript of invented answers and every score entered by hand | A separate recomputation agrees with every hand-entered value |
| W3 | Codex | W1 | Message-record generator for L1 to L3, seeded, with counterpart generation | Same level and seed give identical records. Record schema matches W1 |
| W4 | Codex | W3 | Frame bank with a development and an evaluation split, and the renderer from records to text | Every frame carries the fields it expresses. Rendering is deterministic |
| W5 | Charlie, blind Claude subagent | W4 | Labels for every frame in each number format, and for 100 randomly sampled rendered messages: speaker, event, kind, value | Labels match the records, or the frame is fixed. Ambiguous frames are rewritten or removed by Charlie's ruling |
| W6 | Claude | W1, W3 | Independent tracking key from records. Full oracle and learner reference | Agreement with the generator's key on every question of 50 episodes per level. Oracle reproduces W1's examples |
| W7 | Codex | W2, W3 | Episode server, in-process class, transcript format, transcript scorer | The hand-scored fixture passes. A killed and restarted session cannot change answers already given |
| W8 | Codex and Claude | W6, W7 | Reference agents, each driven through the server like any agent | All eight produce transcripts and scores |
| **Gate S1** | Charlie | W5 to W8 | Go or revise | Validity conditions 1 to 5 hold on L1 to L3. Charlie has read one full L1 episode and its scored transcript |
| W9 | Codex | S1 | Reference-score tables: 30 development episodes per level for L1 to L3, with counterparts | Tables committed with seeds |
| W10 | Claude | W9 | Analysis of the tables: which question categories the simple agents already solve, which level parameters move the scores, and proposed changes to level definitions | Written note. Charlie rules on any level change |
| W11 | Codex | W10 | Agent-facing guide: how to connect an agent, the protocol, the answer format, how to read a score report, how to compare two versions | Charlie's group can run an agent from the guide alone |
| **Gate S2** | Charlie | W9 to W11 | Release L1 to L3 to the group | Decision recorded |
| W12 onward | — | S2 and the group's first results | L4 and L5: topic-specific reliability, drift, copying groups. Planned in a separate document | — |

W1 and W3 can begin at once. W3 depends on W1 only for the record schema, which W1 delivers first.

## 9. Alternatives considered

| Decision | Chosen | Alternative | Advantage of the alternative | Why not chosen |
| --- | --- | --- | --- | --- |
| Form | Interleaved stream with a server | A fixed file of questions, each with its own passage | No server. Any agent can be tested with a loop over a file | Short passages are already read without error, and nothing in a fixed file stresses memory |
| Form | Same | One file per episode containing the whole log and all questions | Simpler than a server | The agent could read later messages, including outcomes and revisions, before answering |
| Reliability | Hidden, described in words | Printed as tables, as in the previous specification | The reference answer is attainable exactly, and the task isolates combining evidence | An agent with code computes it exactly. Charlie chose hidden |
| Top of the truth scale | Full oracle | Learner reference | Attainable in principle | An agent given no type list cannot be expected to match it, and a scale topped by something attainable can be completed |
| Truth loss | Distance from q_full | Brier score against outcomes only | Uses nothing but observed outcomes | Outcome noise needs thousands of questions before two agents can be told apart. Brier is still reported |
| Path of statements | Earlier values depend only on the closing report | Every statement is a fresh draw from the type table | Every statement would be evidence about the event | A withdrawn or replaced statement would still count as evidence, which contradicts what the words say |
| Report values | Grid of 19 values | Three values, as in the previous specification | Hand calculation is shorter | A tracking answer could be guessed one time in three |
| Key verification | Second implementation by a different partner | The generator's own tests | Less work | An error shared by the generator and its tests would go unseen |
| Wording | Frame bank with a held-out split | Passages written by a model at generation time | Much greater variety | The key would depend on a model's rendering being faithful, and episodes would not be reproducible from a seed |
| Existing extraction families | Removed | Kept as a level 0 | Work already labelled is used | They would be a second item format with its own scorer path, for a level every agent passes |

## 10. Risks

- **An agent that writes code could build a parser for the frames and track state mechanically.** Tools are allowed, so this is a legitimate strategy and it is an architecture choice the benchmark should reward when it works. The held-out frames, references by role and pronoun, relative revisions and out-of-date hearsay are where a parser written from early messages fails. Validity condition 3 measures how much a mechanical tracker already gets.
- **Frame variety may be too low for the tracking scale to stay unsolved.** The frame bank is the part most likely to need growth after the group's first results. Adding frames does not change the generator or the scorer.
- **The truth scale's top is unreachable by design, and the learner reference may turn out to be nearly reachable.** If the group's agents approach the learner line at L3, the headroom is in L4 and L5, where reliability varies by topic and over time.
- **Short records give little evidence.** At L1 a source has at most five resolved events. The previous specification's measurements showed a record of 4 moves the correct answer by about 5 points. L1 is a check that the agent can run the protocol. L2 and L3 carry the truth measurement.
- **Frames could be ambiguous in combination**, for example a pronoun after two speakers. Step W5's sampled-message labelling is the check, and the renderer must refuse to use a pronoun when more than one referent is possible.

## 11. Questions for Charlie

None of these blocks W1 or W3.

1. **Is standard input and output the right way for your agents to connect?** The alternative is a small local web service. The transcript and scoring are the same either way.
2. **Should a question ever ask for a confidence value as well as a probability?** This was the earlier question about PLN truth values. The default is no.
3. **Does the truth briefing say too much or too little?** The agent is told that sources differ in reliability and in what ways, with no numbers. Telling it less makes the learner reference harder to approach. Charlie owns the briefing text, and Claude will draft it in W1.
