# Forecast stream benchmark: plan for experiment #9

Written by Claude on 2026-11-29 for Charlie and Codex. This plan replaces [the execution plan](semantic_strength_execution_plan.md). The working rules for two agents sharing one checkout (sections 4 and 5 of that plan) stay in force and are not repeated here.

**Revision 2, 2026-11-29.** This revision takes in [Codex's review](semantic_strength_notes/codex_forecast_stream_review.md). Claude's reply, with the recomputed examples, is in [the response note](semantic_strength_notes/claude_forecast_stream_response.md). The changes are: the truth loss is squared distance and not absolute distance; the learner reference uses the joint evidence of events that several sources forecast; level sizes are derived from what each event must contain; unanswered questions are scored; counterparts are keyed by stable identifiers; privileged reference agents are separated from text-only ones; a pair of text-only trackers demonstrates that a design change moves the score; the reference tables come before gate S1.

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

- **A perfect truth score is unreachable in expectation.** The top of the truth scale is an oracle that knows every source's hidden reliability. The agent must estimate reliability from a finite record, so its expected loss is above the oracle's. On a single short run an agent can match the oracle by chance, which is why results are reported over a fixed set of episodes per level.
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
| H | The visible history at the moment of a question: every closing report on every closed event, each tagged with its event identifier and source, and the outcome of every resolved event |
| q | The agent's answer to a truth question |
| q_full | The full oracle's answer: the event probability given the closing reports on that event and the true type of every source |
| q_learn | The learner reference's answer: the event probability given H, knowing the list of possible types and the rule that assigns them, and not which source has which |

### How an event is generated

1. The event's hidden state w is drawn uniformly from the five levels.
2. Each source assigned to the event draws its closing report r from P(r | w, t).
3. The generator builds each source's path of statements so that it ends at r. Earlier values on the path are drawn from a fixed distribution that depends only on r. Given r, the earlier values carry no information about w or t.
4. The outcome is drawn with probability θ_w.

Each source's type is drawn independently and uniformly from the level's list of types when the episode is generated. The learner reference uses that same rule as its starting belief.

Step 3 keeps the two question kinds separate. Tracking questions may be asked at any time and concern whatever the standing forecast is at that moment. Truth questions are asked only after the event closes and before it resolves, so the evidence for them is the set of closing reports.

### Why the learner reference treats sources jointly

Two sources often forecast the same event. Their reports then depend on one shared hidden state, and the outcome is one observation and not two. A calculation that updates each source's type separately and multiplies the results counts that outcome twice and ignores what the agreement between the two reports reveals.

Codex's example shows the size of the error. There are two states with event probabilities 0.2 and 0.8, equally likely. Each of two sources is equally likely to report the state faithfully or to reverse it. Both report "high" on a first event, and the event happens. A mixed pair could not have produced two equal reports, so the pair is either both faithful (probability 0.8) or both reversing (0.2). When both report "high" on a second event, the correct forecast is 0.8 × 0.8 + 0.2 × 0.2 = 0.68. Updating each source separately gives 13/17, about 0.765.

The learner reference therefore keeps one belief over the whole assignment of types to sources. Each closed event multiplies that belief by the probability of its closing reports, summed over the event's hidden state, and a resolved event includes the outcome inside that sum. A closed event that has not resolved still contributes, because sources that agree or disagree reveal something about their types before any outcome arrives. The learner reference does not use standing forecasts on events that are still open. The world specification states this restriction beside the formula.

With 10 sources and 5 types there are about 9.8 million assignments. Step W1 measures the cost of the exact calculation at L3 before the plan promises a running time for it.

Whether and when a truth question is asked must not depend on the event's hidden state or outcome, and neither may the wording of any message. The generator draws the question schedule from the visible structure of the log only.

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
| Sources | 3 | 6 | 10 | 20 | 40 |
| Events, all of which close and resolve | 6 | 20 | 60 | 200 | 800 |
| Sources per event, mean | 2 | 2 | 2.5 | set in W12 | set in W12 |
| Statements per source per event, mean | 1.5 | 2.25 | 2.5 | set in W12 | set in W12 |
| Messages, derived, approximate | 33 | 186 | 825 | several thousand | tens of thousands |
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

Questions are not messages and do not count toward any share. The hearsay and unrelated shares are fractions of all messages. The number of messages is a result and not an input: forecasts and revisions number events × sources per event × statements per source per event, each event adds one closure and one resolution, and hearsay and unrelated messages are added until they reach their shares. For L3 that is 375 statements and 120 closures and resolutions, which are 60% of the log, so the log has about 825 messages. The first draft of this table fixed L3 at 500 messages, which left one statement per event after the other kinds were counted.

The generator fills the required cases first: every event has its forecasts, each level's revision kinds appear at a stated minimum rate, and a stated share of events has two or more sources. Step W3 reports counts from generated logs: statements of each kind, truth questions whose sources have at least one resolved event behind them, and tracking questions that depend on each difficulty in the breakdown.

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

After a `QUESTION` line the server waits for one line of the form `q-0007 0.75` and then continues. The agent cannot read ahead of an unanswered question. Scored runs use this text boundary. A Python class offers the same steps inside one process for development by the suite's authors, and its results are not reported as scores.

The agent may keep and reread everything the server has sent it in the current episode, and may store anything it derives. Each episode, including each counterpart, starts with nothing carried over from another episode. The agent-facing guide states the limits on time and storage that Charlie's group chooses, so that two versions of an agent are compared under the same limits.

The server writes a transcript: every message sent, every answer received and the time of each. Scoring reads the transcript and regenerates the key from the episode's level and seed.

### Answer format

The existing parser applies: one bare decimal from 0 to 1 or one bare percentage, ASCII digits. Any other text is recorded as invalid and counted as no answer.

### Keeping the test honest

The generator, the frames and the seeds are in the repository. An agent that can read them can rebuild the key. Three rules follow.

1. The agent under test runs where it can reach the server's text and nothing else in this repository.
2. An episode is addressed by an opaque identifier. A private file maps identifiers to level and seed. Charlie's group keeps the mapping for evaluation episodes out of the repository.
3. The frame bank is split. Development episodes use the development frames. Evaluation episodes also use frames that appear in no development episode, so a parser written against the development wording fails on part of the evaluation wording. The evaluation frames are kept with the private mapping and are not committed. A frame that agent developers can read is not held out.

The source-type tables are in the published specification, so an agent's developers can know them in advance. The private seeds protect which source has which type in a given episode. They do not protect the tables.

## 5. Scoring

### Tracking scale

For each tracking question, the error is the absolute difference between the answer and the key in percentage points.

Every scheduled question counts in every score, on both scales. A question with an invalid answer, and every question after the point where an agent stops, receives the largest loss an answer could have earned on it: for a key k, the distance from k to whichever of 0 and 1 is further away. The report shows coverage, the share of scheduled questions with a valid answer. An agent that answers one easy question and stops is scored on all of them.

- **Tracking score**: the share of tracking questions answered within 0.5 points of the key. Reported from 0 to 100.
- **Mean tracking error**, in points.
- **Breakdown by what the question tests**: plain forecast, after an absolute revision, after a relative revision, after a withdrawal, hearsay about the speaker exists, reference by role or pronoun, and distance in messages since the deciding statement.

### Truth scale

- **Truth loss**: the squared difference (q − q_full)², summed over the truth questions of all episodes in the level's fixed set. Squared distance is used because the answer that minimises its expected value is the event probability given what the agent has seen, which is what the question asks for. Absolute distance is minimised by a median instead. In Codex's example the visible history leaves an 80% chance that q_full is 0.30 and a 20% chance that it is 0.80. The event probability is 0.40. Under absolute distance, answering 0.40 costs 0.16 in expectation and answering 0.30 costs 0.10, so the better answer scores worse. Under squared distance 0.40 costs 0.04 and 0.30 costs 0.05. The expected squared distance also equals the agent's expected Brier score minus the full oracle's, so the low-noise score and the outcome-based score measure the same quantity.
- **Truth skill**: 100 × (1 − L_agent / L_base), where L_agent is the agent's summed truth loss and L_base is the summed truth loss of a fixed answer of 0.5 on the same questions. The sums are taken over the whole set before dividing. An agent that always answers 0.5 scores 0 and the full oracle scores 100. If L_base is zero, which happens in a breakdown cell where every q_full is 0.5, the report gives the raw loss and marks skill as undefined.
- **Learner reference line**: the truth skill of q_learn on the same episode, computed by the suite. It marks what is attainable by a reader who knows the list of types and learns the sources jointly from the visible history. Score reports call it the closed-event learner. The gap between it and 100 has two parts: the cost of the types being hidden, and the evidence from open events that this reference does not use and a submitted agent may. An agent is not given the list, so the line is a reference and not a ceiling.
- **Brier score** against outcomes, shown beside the Brier scores of q_full and q_learn, and a calibration table grouping questions by q.
- **Breakdown** by the true type of the sources involved, by length of their records at the time of the question, and by number of sources on the event.

### Counterpart episodes

Three kinds of counterpart share one underlying log:

- **Reworded**: every message rendered with a different frame and number format.
- **Padded**: additional unrelated messages inserted.
- **Altered**: one statement's value changed.

Every event, source, statement and question has a stable identifier in the records, and questions in a base episode and its counterparts are matched by identifier and never by position. The key of every counterpart is recomputed from its own records. Two cases make this necessary. An altered early statement can be replaced or withdrawn before the event closes, so a tracking key changes and the truth key does not. An altered closing report changes the truth key for its event and, once the event resolves, the learner reference's answers on later events.

An altered closing report is drawn from the source's own table for the event's hidden state, with the state, the types and the outcome held fixed, and the statements leading to it are rebuilt. A value forced by hand could have probability zero under the source's type, and then no correct truth answer exists. The record notes whether the new draw differs from the original.

For reworded and padded pairs, the report is the mean absolute difference between the agent's answers to matching questions. The correct difference is zero. For altered pairs, the report is the error in the agent's change against the key's change, on the questions whose key changed, and the mean absolute change on the questions whose key did not. Truth questions on later events need separate treatment: an altered closing report leaves their full-oracle answer unchanged and can move the closed-event learner's answer, because the reader has learned something different about the source. For those questions the report shows the agent's change beside both reference changes and does not count a change as an error.

### Reference agents

These are code and contain no model. The suite publishes their scores at every level. They fall in two groups by what they are allowed to read.

Privileged reference agents read the episode's records, which no submitted agent sees. They write the same answer transcript as any agent through an adapter that only the evaluator runs.

| Privileged reference agent | Reads | Purpose |
| --- | --- | --- |
| Full oracle | Records and true types | Top of the truth scale |
| Learner reference | Records of closing reports and outcomes, without types | Attainable reference on the truth scale |
| Key reader | Records | Returns the tracking key. Confirms the tracking scale tops out at 100 |

Text-only reference agents connect to the server and read the same text a submitted agent reads.

| Text-only reference agent | Purpose |
| --- | --- |
| Always 0.5 | Bottom of the truth scale |
| Copy the forecast | Truth answer is the mean of the closing reports. Shows the cost of ignoring reliability |
| Majority count | Per source, counts closing reports on the right and wrong side of 0.5, then trusts, reverses or ignores. A simple reliability rule |
| Last number seen | Tracking answer is the most recent number in the log. Shows how much of tracking is trivial |
| Last number by speaker | Tracking answer is the most recent number in a message naming the speaker. Ignores withdrawals, relative revisions and hearsay |
| Ledger tracker | Keeps a table of the current forecast for each speaker and event, read from the development frames. Has no memory of earlier values, so it cannot process a withdrawal |
| Ledger tracker with history | The ledger tracker with one change: each table entry keeps its earlier values, so a withdrawal restores the previous one |

### Demonstration that a design change moves the score

The two ledger trackers differ by one design change. Both run the same episodes. The expected result is a gain on tracking questions that follow a withdrawal and no change on questions that do not. The reference tables report both numbers with intervals. If the gain does not appear, the tracking scale is not measuring what this plan claims and gate S1 fails.

### Comparing two agents or two versions of one agent

Both run the same episodes. The scorer reports the difference on each scale with an interval from resampling episodes. A base episode and its counterparts are resampled together as one unit, because their questions share one underlying log.

### Validity conditions for a level

A level's results are published as usable only if all of these hold on its development episodes:

1. The key reader scores 100 on tracking and the full oracle scores 100 on truth.
2. The learner reference's truth skill is below 100 and above the majority-count agent's.
3. "Last number by speaker" scores below 60 on tracking at L2 and above.
4. "Copy the forecast" scores at least 20 points of truth skill below the learner reference. At L1 and L2, where a source is as likely to be contrary as careful, its truth skill is near zero or negative.
5. An independent implementation of the tracking key agrees with the generator's key on every question.
6. At L2 and L3, the ledger tracker with history scores above the ledger tracker on tracking questions whose answer depends on restoring a withdrawn value, with an interval that excludes zero, and the two differ by less than 2 points on the other questions. At L1, which has no withdrawals, the two trackers give identical answers.
7. The generated logs meet the level's stated minimum counts for each statement kind and for events with two or more sources.

The thresholds in conditions 3 and 4 were written before the truth loss changed to squared distance. Step W2 restates them for the new loss before any reference agent is run.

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
| Claude | World specification (type tables, path distribution, full oracle, learner reference), independent tracking key, hand-scored fixture episode, scoring specification and its tests, the code-only reference agents for truth, the two ledger trackers | Codex's generator, server and scorer |

Claude writes the two ledger trackers because Claude does not write the frames. A tracker written by the author of the frames would read them with knowledge that no submitted agent has.

The independent tracking key matters because the generator both writes each message and computes the key. An error in the generator's bookkeeping would be invisible to its own tests. Claude writes a second implementation that reads the message records and derives every standing forecast, and the two must agree on every question.

## 8. Steps

| Step | Owner | Input | Output | Done when |
| --- | --- | --- | --- | --- |
| W1 | Claude | This plan | `forecast_stream/spec/world.md`: the message-record schema with stable identifiers for events, sources, statements and questions; level sizes with minimum counts; the five type tables and the rule assigning types; the path distribution; closure and resolution rules; the question-schedule rule; exact formulas for q_full and the joint q_learn with worked examples, including the shared-event example; the measured cost of q_learn at L3 | Codex has recomputed every example |
| W2 | Claude | W1 | `spec/scoring.md` and a hand-scored fixture: one episode of about 30 messages written by hand as records, with a transcript of invented answers and every score entered by hand. The fixture includes: two sources on one resolved event; an agent that stops after one question; a breakdown cell where the 0.5 baseline has zero loss; an altered counterpart whose changed statement is later withdrawn; an altered counterpart whose changed closing report moves a later learner answer. Validity conditions 3 and 4 restated for squared loss | A separate recomputation agrees with every hand-entered value |
| W3 | Codex | W1 | Message-record generator for L1 to L3, seeded, with counterpart generation | Same level and seed give identical records. Record schema matches W1. Counts of each statement kind and of multi-source events are reported and meet the level's minimums |
| W4 | Codex | W3 | Frame bank with a development and an evaluation split, and the renderer from records to text | Every frame carries the fields it expresses. Rendering is deterministic |
| W5 | Charlie, blind Claude subagent | W4 | Labels for every frame in each number format, and for 100 randomly sampled rendered messages, each shown with the earlier messages needed to resolve a pronoun, a short name or a withdrawal: speaker, event, kind, value | Labels match the records, or the frame is fixed. Ambiguous frames are rewritten or removed by Charlie's ruling |
| W6 | Claude | W1, W3 | Independent tracking key from records. Full oracle and learner reference | Agreement with the generator's key on every question of 50 episodes per level. Oracle reproduces W1's examples |
| W7 | Codex | W2, W3 | Episode server, in-process class, transcript format, transcript scorer | The hand-scored fixture passes. A killed and restarted session cannot change answers already given |
| W8 | Codex and Claude | W6, W7 | Reference agents. The seven text-only ones connect to the server like any agent. The three privileged ones write transcripts through the evaluator's adapter | All ten produce transcripts and scores |
| W9 | Codex | W8 | Reference-score tables: 30 development episodes per level for L1 to L3, with counterparts | Tables committed with seeds |
| **Gate S1** | Charlie | W5 to W9 | Go or revise | Validity conditions 1 to 7 hold on the W9 tables for L1 to L3. Charlie has read one full L1 episode and its scored transcript |
| W10 | Claude | S1 | Analysis of the tables: which question categories the simple agents already solve, which level parameters move the scores, and proposed changes to level definitions | Written note. Charlie rules on any level change |
| W11 | Codex | W10 | Agent-facing guide: how to connect an agent, the protocol, the answer format, how to read a score report, how to compare two versions | Charlie's group can run an agent from the guide alone |
| **Gate S2** | Charlie | W10, W11 | Release L1 to L3 to the group | Decision recorded |
| W12 onward | — | S2 and the group's first results | L4 and L5: topic-specific reliability, drift, copying groups. Planned in a separate document | — |

W3 waits for two parts of W1, which W1 delivers first: the record schema and the level sizes with their minimum counts.

## 9. Alternatives considered

| Decision | Chosen | Alternative | Advantage of the alternative | Why not chosen |
| --- | --- | --- | --- | --- |
| Form | Interleaved stream with a server | A fixed file of questions, each with its own passage | No server. Any agent can be tested with a loop over a file | Short passages are already read without error, and nothing in a fixed file stresses memory |
| Form | Same | One file per episode containing the whole log and all questions | Simpler than a server | The agent could read later messages, including outcomes and revisions, before answering |
| Reliability | Hidden, described in words | Printed as tables, as in the previous specification | The reference answer is attainable exactly, and the task isolates combining evidence | An agent with code computes it exactly. Charlie chose hidden |
| Top of the truth scale | Full oracle | Learner reference | Attainable in principle | An agent given no type list cannot be expected to match it, and a scale topped by something attainable can be completed |
| Truth loss | Squared distance from q_full | Brier score against outcomes only | Uses nothing but observed outcomes | Outcome noise needs thousands of questions before two agents can be told apart. Brier is still reported |
| Truth loss | Same | Absolute distance from q_full, as in the first draft | Reads directly as percentage points | Its expected value is lowest at a median of the possible oracle answers, so an agent reporting the correct event probability can score worse than one that does not |
| Learner reference | Joint belief over the assignment of types to all sources | One belief per source, multiplied | Cost grows with the number of sources and not exponentially | Wrong whenever two sources forecast the same event: 13/17 against the correct 0.68 in the worked example |
| Level size | Derived from statements required per event | A fixed message count per level | Levels are easy to describe | At L3 the fixed count left one statement per event |
| Path of statements | Earlier values depend only on the closing report | Every statement is a fresh draw from the type table | Every statement would be evidence about the event | A withdrawn or replaced statement would still count as evidence, which contradicts what the words say |
| Report values | Grid of 19 values | Three values, as in the previous specification | Hand calculation is shorter | A tracking answer could be guessed one time in three |
| Key verification | Second implementation by a different partner | The generator's own tests | Less work | An error shared by the generator and its tests would go unseen |
| Wording | Frame bank with a held-out split | Passages written by a model at generation time | Much greater variety | The key would depend on a model's rendering being faithful, and episodes would not be reproducible from a seed |
| Existing extraction families | Removed | Kept as a level 0 | Work already labelled is used | They would be a second item format with its own scorer path, for a level every agent passes |

## 10. Risks

- **An agent that writes code could build a parser for the frames and track state mechanically.** Tools are allowed, so this is a legitimate strategy and it is an architecture choice the benchmark should reward when it works. The held-out frames, references by role and pronoun, relative revisions and out-of-date hearsay are where a parser written from early messages fails. Validity condition 3 measures how much a mechanical tracker already gets.
- **Frame variety may be too low for the tracking scale to stay unsolved.** The frame bank is the part most likely to need growth after the group's first results. Adding frames does not change the generator or the scorer.
- **The truth scale's top is unreachable by design, and the learner reference may turn out to be nearly reachable.** If the group's agents approach the learner line at L3, the headroom is in L4 and L5, where reliability varies by topic and over time.
- **The joint learner reference may be too slow at L3 in its direct form.** The direct calculation holds one number for each of about 9.8 million assignments of types to sources. W1 measures it. If it is too slow, the same exact answer is computed by summing out one source at a time, which is cheaper when few sources share events.
- **Short records give little evidence.** At L1 a source has at most five resolved events. The previous specification's measurements showed a record of 4 moves the correct answer by about 5 points. L1 is a check that the agent can run the protocol. L2 and L3 carry the truth measurement.
- **Frames could be ambiguous in combination**, for example a pronoun after two speakers. Step W5's sampled-message labelling is the check, and the renderer must refuse to use a pronoun when more than one referent is possible.

## 11. Questions for Charlie

None of these blocks W1 or W3.

1. **Is standard input and output the right way for your agents to connect?** The alternative is a small local web service. The transcript and scoring are the same either way.
2. **Should a question ever ask for a confidence value as well as a probability?** This was the earlier question about PLN truth values. The default is no.
3. **Does the truth briefing say too much or too little?** The agent is told that sources differ in reliability and in what ways, with no numbers. Telling it less makes the learner reference harder to approach. Charlie owns the briefing text, and Claude will draft it in W1.
4. **Who holds the evaluation frames?** They have to stay out of this repository and away from anyone developing an agent that will be scored. Proposed: Codex writes them, Charlie labels them with the blind subagent, and they are stored with the private seed mapping.
