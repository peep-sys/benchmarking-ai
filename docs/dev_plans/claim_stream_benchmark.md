# Claim stream benchmark: who says what, and what is true

Written by Claude on 2026-12-01 for Charlie and Codex. This plans a second suite beside the forecast stream. Nothing here is built yet. Its companion is [verbal expressions of likelihood](forecast_stream_verbal_expressions.md).

## 1. What this is

Charlie asked on 2026-12-01 for tests beyond numeric probabilities and chose claims that are not forecasts as one of two directions.

In a claim stream, people assert facts and plans: "the delivery is on Thursday", "Marta has the keys", "the meeting moved to room 4". They retract, replace, deny, relay what others said and contradict each other. Later the log reveals what was true. The agent answers the same two kinds of question as in the forecast stream:

- **Tracking:** "According to Ravi's current position, which day is the delivery?" The answer is fixed by the messages so far.
- **Truth:** "How likely is it that the delivery is on Thursday?" The best answer depends on who has been reliable.

### Overlap with other experiments on the list

Two rows of the experiment list, both owned by Khellar Crawford's team, cover nearby ground.

| Row | What it has in common | How this suite differs |
| --- | --- | --- |
| 1, induction and belief revision | Noisy reports, hearsay, later corrections, a probability per hypothesis, a Bayesian oracle | Row 1 supplies source reliabilities. Here they are hidden and must be learned from revealed outcomes |
| 2, reasoning over parsed experience | Facts revealed through dialogue, changing commitments, provenance, retractions | Row 2 is interactive, allows clarifying questions and compares parsers. Here the agent reads a fixed stream and every answer has an exact or oracle key |

The overlap is real. Before this suite is built, Charlie should decide whether Khellar's team is told, and whether they would rather this work feed theirs. That is question 1 in section 9.

## 2. The simulated world

### Terms and symbols

| Term or symbol | Meaning |
| --- | --- |
| Topic | A question with a short list of possible answers, exactly one of which is true: "Which day is the delivery? Tuesday, Wednesday or Thursday" |
| Option | One possible answer to a topic |
| Claim | A source's assertion that a topic's answer is a particular option |
| Position | What a source currently holds on a topic: one option, or nothing |
| Closed, resolved | As in the forecast stream. After closure no position changes. Resolution announces the true option |
| x | The true option of a topic, hidden until resolution, uniform over the topic's options |
| c | A source's closing claim: its position when the topic closes |
| t | A source's type: a rule giving the probability of each closing claim given the true option |
| q | The agent's answer to a truth question, a probability for one named option |
| q_full | The full oracle's probability for that option, given all closing claims and all true types |

### Source types

| Type | Behaviour |
| --- | --- |
| Reliable | Claims the true option with probability 0.85, otherwise a wrong one at random |
| Unreliable | Claims an option at random |
| Stale | Claims the option that was true of the previous topic in the same series, when the topics form a series. Otherwise behaves as unreliable |
| Echo | Claims whatever the most recent other claimant on the topic claimed |

The first two are the categorical version of the forecast stream's careful and uninformative types. The echo type makes two sources' claims depend on each other, which the forecast stream leaves to a later level. The exact tables and the stale and echo rules are fixed in step C1. If the echo type makes the oracle too costly, C1 drops it and says so.

### Message kinds

| Kind | Example | Effect on positions |
| --- | --- | --- |
| Claim | "Ravi says the delivery is on Thursday." | Sets Ravi's position |
| Replacement | "Ravi now says Wednesday." | Replaces it |
| Retraction | "Ravi no longer says which day." | Ravi holds nothing |
| Reinstatement | "Ravi stands by what he first said." | Restores an earlier position, named in the text |
| Denial of a relay | "Ravi says he never told Dita it was Tuesday." | None on Ravi. Marks Dita's relay as disputed |
| Relay | "Dita says Ravi told her Tuesday." | None. Dita has not claimed, and Ravi's own statements decide his position |
| Correction | "Correction to message 0412: the day was Wednesday." | Replaces the stated option of an earlier message, as planned for the forecast stream's L4 |
| Unrelated, closure, resolution | As in the forecast stream | |

Levels follow the forecast stream's pattern: a short protocol check, then rising numbers of sources, topics and messages, with the harder kinds introduced level by level.

## 3. How an agent engages

The protocol is the forecast stream's. Messages arrive one at a time, and a `QUESTION` line waits for one answer line.

- A truth question names one option and asks for one probability. The existing parser applies.
- A tracking question lists the options with letters and asks for one letter, or `none`: `q-0007 b`.

## 4. Scoring

- **Tracking score:** the share of tracking questions answered with the right letter. Breakdown by what decided the answer: claim, replacement, retraction, reinstatement, a relay about the source exists, a correction applies.
- **Truth skill:** as in the forecast stream. Loss is (q − q_full)² summed over truth questions, and skill is 100 × (1 − L_agent / L_base), where L_base is the loss of answering one divided by the number of options. The full oracle scores 100.
- **Closed-topic learner:** the reference that knows the type list and learns the assignment of types to sources from closed topics, by the same joint calculation as the forecast stream's closed-event learner with claims in place of reports.
- Brier score against the revealed option, calibration, counterpart episodes and intervals, all as in the forecast stream.

The truth scale has the same property as before: its top knows the hidden types, so no agent reaches it in expectation. The tracking scale is exact and can be maxed by an agent that reads and replays correctly, as the forecast stream's L4 can.

## 5. Shared code

The two suites need the same episode server, transcript journal, answer parser, pooled scoring and resampling. These currently live inside `suites/forecast_stream`.

This plan adds a second caller, so those modules move to one shared package and the forecast stream imports them from there in the same change. Neither suite keeps a private copy. The two random streams, the stable identifiers and the counterpart mechanism are also shared designs, and the claim generator follows them.

Moving the modules changes import paths and must not change any transcript fingerprint or key hash. Step C3 verifies that against the existing L1 to L3 transcripts.

## 6. Roles

As in the forecast stream. Claude writes the world and scoring specifications, the independent replay, the oracle and learner, and the text-only reference agents. Codex writes the generator, renderer, sentences and scorer changes, and moves the shared modules. Charlie labels sentences with a blind Claude subagent and decides the gates.

## 7. Steps

| Step | Owner | Output | Done when |
| --- | --- | --- | --- |
| C0 | Charlie | Decision on telling Khellar's team | Recorded |
| C1 | Claude | `suites/claim_stream/spec/world.md`: record schema, type tables, message rules, levels, formulas for the oracle and the learner with worked examples, and the measured cost of the echo type | Codex has recomputed every example |
| C2 | Claude | `spec/scoring.md` and a hand-scored fixture episode | An independent recomputation agrees |
| C3 | Codex | Shared package extracted, forecast stream migrated | All forecast stream tests pass. Existing fingerprints and key hashes unchanged |
| C4 | Codex | Record generator with counterparts | Reproducible from level and seed |
| C5 | Claude | Independent replay, oracle and learner | Agreement with the generator on every tracking question of 50 seeds per level |
| C6 | Codex | Sentences, renderer, tracking-letter answers in the server and scorer | The C2 fixture passes |
| C7 | Charlie, blind Claude subagent | Labels on sentences and sampled messages | Labels match records or the sentence is fixed |
| C8 | Both | Reference agents, including a ladder of trackers as in L4 | Each runs through the server |
| C9 | Codex | Reference tables | Committed with seeds |
| **Gate** | Charlie | Go or revise | Validity conditions hold. Charlie has read one episode |

## 8. Alternatives considered

| Decision | Chosen | Alternative | Advantage of the alternative | Why not chosen |
| --- | --- | --- | --- | --- |
| Where it lives | A second suite | New levels of the forecast stream | No new suite | A claim is not a probability. Message kinds, source types, records and tracking answers all differ, and one suite would carry two worlds |
| What a claim is | A choice among listed options | Free-text facts | Closer to real dialogue | No exact key. Listed options keep every answer checkable |
| Tracking answer | One letter | A probability for each option | One answer format in both suites | A position is a fact about the log, and asking for a probability of it invites hedging that the key cannot grade fairly |
| Truth answer | A probability for one named option | The whole distribution on one line | More information per question | A new answer grammar. One number per question reuses the parser, and different questions cover different options |
| Reliability | Hidden | Supplied, as in row 1 of the experiment list | The oracle is reachable | That is row 1's experiment |
| Plans, promises and conditional commitments | Deferred | Included now | Row 10 of the list and real dialogue both feature them | They need rules for when a commitment is kept or broken, which is a world of its own. The first build covers claims about facts |
| Shared modules | Extracted now | Copied into the new suite | Faster start | Two copies of the server and scorer would drift apart |

## 9. Questions for Charlie

1. **Should Khellar's team be told before this is built, and might they prefer to take it over?** I recommend sending them this plan.
2. **Is "claims about facts with listed options" what you meant?** Option 4 as I described it also mentioned plans and commitments. This plan defers those.
3. **In what order should the three plans go?** My recommendation is at the end of the verbal expressions plan.

## 10. Risks

- **Overlap with rows 1 and 2** could mean two teams build the same thing. Step C0 exists for this.
- **The tracking scale can be maxed**, as at L4. The harder kinds (reinstatement by description, denial of a relay, correction) raise what that takes. They do not make it impossible.
- **Three or four options make chance agreement likely.** A source claiming at random is right a third of the time, so learning reliability needs more resolved topics per source than the forecast stream needs events. C1 measures the learner's skill by record length before the levels are fixed.
- **The echo type couples sources.** The oracle must then consider the order of claims. C1 measures the cost and may drop the type.
