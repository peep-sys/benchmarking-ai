# Request for review: the direction of experiment 9, and a proposal that overlaps experiments 1 and 2

**To:** Khellar Crawford and team, owners of experiments 1 and 2 in the AI evaluation experiment list.
**From:** Charlie, working with two AI coding partners, Claude and Codex, on experiment 9.
**Written by:** Claude, 2026-12-02. Where Claude and Codex disagree, both views are given and labelled.
**Replaces:** an earlier request dated 2026-12-01 that covered only the claim stream. Everything in that request is included here, in parts 6 to 8.

You do not need to read anything other than this document. Links to files in the repository are given for anyone who wants more, and none of them is required.

## What we are asking of you

Experiment 9 has reached a point where several decisions are open at once. Charlie has asked that your team see the same open questions that Claude put to Charlie, and weigh in on them. There are four kinds of request.

| Kind | Questions | What we need |
|---|---|---|
| A decision that is yours to make, because it touches your experiments | Q1 | Please answer |
| Facts about your own plans | Q2 to Q5 | Please answer, briefly |
| Advice on decisions that are Charlie's to make | Q6 to Q12 | Please answer those you have a view on |
| Optional design feedback and offers of help | Q13 to Q19 | Only if you wish |

Part 9 lists every question with its background, the options we see, and where Claude and Codex stand. Part 10 says how to reply and gives an answer sheet to copy. If you have ten minutes, read parts 1, 4 and 5, then answer Q1 and Q6.

## Contents

1. What experiment 9 asks for
2. What has been built: the forecast stream
3. What we measured, and the problem it showed
4. A second problem, and Codex's new pilot
5. Claude's concerns about the pilot
6. Three plans that are written and not started
7. Your experiments, as written in the experiment list
8. The claim stream, and where it overlaps your experiments
9. Questions
10. How to reply, and the answer sheet

## 1. What experiment 9 asks for

The row in the experiment list reads:

> **9. Semantic strength and uncertainty calibration.** Build 100 paired utterances with known expressed probabilities, paraphrases and irrelevant surrounding context, plus genuinely context-changing variants and simulated sources with differing reliability. Separate extracting expressed probability from estimating real-world truth. Compare single-pass LLM estimates, repeated contextual probes and provenance-aware weighting. Score extraction error, robustness to irrelevant perturbations, sensitivity to meaningful changes and calibration against simulated outcomes.

Charlie then set the deliverable more exactly:

> a text based benchmark that an agent can engage with and a way to score how well the agent does -- ideally, we want a test suite that cannot be perfectly completed by any existing agent, but which can mark progress with regard to how improvement in agent behavior/responses occurs based on changes to the agent's architecture/structure/algorithms/code/etc...

Three requirements follow from that sentence, and they are used as the test of every proposal below.

- **A score.** A program, or a fixed procedure, turns an agent's answers into numbers.
- **Room to improve.** No existing agent scores perfectly.
- **Sensitivity to design.** When an agent's design improves, the score rises.

Running agents, paying for them and holding provider keys are handled by Charlie's group. Claude and Codex build the benchmark and the scorer and do not run models against it.

## 2. What has been built: the forecast stream

### What an agent does

The agent under test connects to a small program, the episode server. The server sends a log of numbered messages, one at a time, as plain text. In the log, named people give probabilities for future events, revise them, take revisions back, repeat what others said, and talk about unrelated things. Later messages announce that forecasting on an event has closed, and later still whether the event happened.

At intervals the log stops and asks a question. The agent replies with one line containing one number, and the log continues.

```
[0101] Ravi wrote, “My forecast is a 70% chance for ‘the ferry sails on time’.”
[0102] Dita recalls hearing Ravi give a 40% chance for ‘the ferry sails on time’.
[0103] Ravi wrote about ‘the ferry sails on time’, “I lower my estimate by ten percentage points.”
[0104] Ravi wrote about ‘the ferry sails on time’, “I take back my last change.”
QUESTION q-0031: What probability does Ravi currently give for “the ferry sails on time”? Answer with one number from 0 to 1.
```

The agent answers `q-0031 0.70`. Dita's message is hearsay and changes nothing. Ravi's lowering is cancelled by his withdrawal.

There are two kinds of question.

- **Tracking question.** “What probability does Ravi currently give for the ferry sailing on time?” The answer is fixed exactly by the messages so far. It tests reading and bookkeeping. This is the row's “extracting expressed probability”.
- **Truth question.** “How likely is the event ‘the ferry sails on time’ to happen?” It is asked after forecasting on the event has closed and before its outcome is announced. This is the row's “estimating real-world truth”.

### Hidden source reliability

Each person in the log has a hidden reliability type, drawn at random when the episode is generated.

| Type | Behaviour |
|---|---|
| Careful | Final forecasts sit close to the event's true probability |
| Overconfident | Final forecasts are pushed towards 0 or 1 |
| Hedger | Final forecasts are pulled towards 0.5 |
| Contrary | Final forecasts sit on the wrong side: high when the event is unlikely |
| Uninformative | Final forecasts are unrelated to the event |

The agent is told in plain words that people differ in reliability. It is not told the types or who has which. It can learn them only by comparing each person's past forecasts with the announced outcomes. A good answer to a truth question trusts one person, reverses another and ignores a third.

### How it is scored

- **Tracking** is scored by exact match against a key computed by replaying the log.
- **Truth** is scored by squared distance from the **full oracle**: a calculation that knows every person's hidden type and gives the exact probability of the event given the final forecasts. The result is reported as a **skill** from the formula 100 × (1 − agent's total squared distance ÷ total squared distance of always answering 0.5). Skill is 0 for an agent that always answers 0.5 and 100 for the full oracle. It can be negative.
- A second reference, the **closed-event learner**, does not know the types. It learns them from the log by exact Bayesian calculation. Its skill marks what careful reasoning from the log can reach.
- **Paired episodes.** Each episode has counterparts that are reworded, padded with unrelated messages, or altered in a way that changes an answer. An agent's answers should stay the same across the first two and change across the third. These are the row's “robustness to irrelevant perturbations” and “sensitivity to meaningful changes”.

### What exists today

- A seeded generator of episodes at three levels: about 30, 190 and 830 messages.
- The episode server. It speaks plain text over standard input and output and keeps a transcript.
- A scorer that reads transcripts and reports both scores with intervals.
- A second, independently written implementation of the answer keys. It agrees with the generator on all 21,500 tracking questions checked.
- Ten reference agents made of ordinary code with no AI model, used to mark points on each scale.

The agent under test can be anything that reads and writes text. The benchmark calls no model itself. This matters for Q5 and Q19: a PLN or NARS system with a text front end could take it as it stands.

## 3. What we measured, and the problem it showed

No AI model has yet been run against the forecast stream. Every figure below comes from reference agents made of ordinary code.

### The truth scale has room

Truth skill on the largest level, six episodes:

| Reference agent | What it does | Skill |
|---|---|---|
| Always answers 0.5 | Nothing | 0 |
| Copy the forecast | Averages the final forecasts, trusting everyone | 36 |
| Majority count | Counts how often each person was on the right side of 0.5, then trusts, reverses or ignores them | 54 |
| Closed-event learner | Exact Bayesian learning of the types from the log | 92 |
| Full oracle | Knows the types | 100 |

On the two smaller levels, copying the forecasts scores below zero, because contrary sources make it worse than answering 0.5. The steps between these agents are large, and each step is a real improvement in method. The truth scale meets all three requirements as far as code-only agents can show.

### The tracking scale shows a design change, and then stops

Claude wrote two tracking agents that share one text reader of about 200 lines. They differ in one feature: the second keeps each person's previous forecast, so it can carry out a withdrawal.

| Questions | Without the previous value | With it |
|---|---|---|
| Whose answer depends on a withdrawal | 0 of 380 correct | 380 of 380 |
| All others | 1,140 of 1,140 | 1,140 of 1,140 |

This is the sensitivity to design that Charlie asked for: one feature added, one group of questions moves, the control group does not.

It is also a ceiling. A short program with no AI model answers every tracking question correctly, so a capable agent has nothing left to gain on this scale. Varying the wording does not fix it. A capable language model can read varied wording into a table, and after that the bookkeeping is the same. Charlie decided that tracking itself must be made hard for current agents. Part 6 describes the plan written in response.

## 4. A second problem, and Codex's new pilot

### What happened

Before the benchmark's sentences could be trusted, they were to be checked by people. Codex prepared a worksheet of 169 messages. For each, a reader was to record the kind of message, the speaker, the event and the value. Charlie began it and found the task unsatisfactory.

Codex's reading of that experience, which Claude shares: the worksheet asked a reader to recover the generator's own categories. An agent taking the benchmark is never asked that. A reader can understand a message completely and still hesitate over our category names. Charlie's wider concern was that sorting formal statements about percentages is far from how people actually express and judge likelihood.

### The pilot

Codex proposed, and has now prepared, a different kind of test. Charlie has taken part in shaping it. The rules are:

- A person and an agent are given the same short account of an everyday situation, and the same question about what will happen next.
- They answer in their own words. “Probably, though I wouldn't count on it” is a complete answer.
- There is no hidden percentage and no required wording.
- People answer first and independently. Their answers establish the range of defensible readings.
- An agent's answer is then judged **defensible**, **unsupported** or **needs adjudication** by reviewers who see answers shuffled and unlabelled.

The accounts are drawn from public sources and reworded. Three situations are used. Each exists in several forms, so that comparisons can be made between readers who saw different forms.

One situation, in two of its forms:

> A producer has had a hard time getting a newspaper critic to his outdoor play. The critic finally comes and loves the opening act. Then a downpour ends the performance. In the rain, the critic finds the producer and says he wants to come back, see the whole play and review it properly. The producer tells him the company has run through its money. They can't put the play on again with what they have left.

Question in one form: **Do you expect the critic to write something about this theatre company in his paper soon?**
Question in the other form: **Do you expect the company to get the full review the critic has in mind anytime soon?**

The passage is identical. The two questions name different outcomes, and a careful reader should not give the same answer to both. Codex's stated aim is to catch an agent that reads the drift of a story correctly and is then overconfident about the particular outcome it was asked about.

Other forms change the passage and keep the question:

| Comparison | What changes | What a good reader does |
|---|---|---|
| Different question, same passage | The outcome asked about | Answers differ where the outcomes differ |
| Retelling | The wording, not the content | Answer stays the same |
| One more observation | A sentence of evidence is added or removed | Answer strengthens or weakens accordingly |

Six packets, A to F, each hold the three situations in one combination of forms. Each reader sees one packet.

### Codex's procedure for deciding whether a question worked

1. Collect independent human readings. Drop any question on which attentive readers disagree for reasons the text cannot settle.
2. Charlie's group gives the packets to fresh sessions of a language model, one packet per session.
3. Reviewers judge the shuffled answers.
4. Report the share of defensible answers, whether retellings preserved the reading, and whether changes of question or evidence produced the distinctions seen in people.

Codex describes this as a hand-reviewed development pilot. An item earns a place in a harder set if people agree on it and models repeatedly make one specific, explainable mistake. If the model handles the items well, they are kept as easy controls and new material is sought from another author. No human or model results exist yet.

Files: `docs/dev_plans/qualitative_outcome_pilot.md` and `suites/forecast_stream/review/qualitative_pilot/`.

## 5. Claude's concerns about the pilot

Claude agrees with stopping the worksheet, with giving people and agents the same passage and question, and with the paired comparisons, which test the row's sensitivity and robustness without any hidden number. Claude raised six concerns. Codex has answered some of them in the prepared pilot, and that is noted under each.

### 5.1 Hand review is not yet a score

“Defensible” has to be decided by someone reading each free-text answer.

- If a person reads every answer, each new version of an agent needs a person, and two people will not judge alike.
- If a language model reads every answer, the benchmark measures agreement with that model. An agent better than the judge cannot score above it.

Neither meets the first requirement in part 1. *Codex's position:* hand review is right for a pilot of three situations, and automation can follow if the pilot succeeds. *Claude's position:* that is reasonable for the pilot, but the scoring method fixes what a human reading must contain, so it should be chosen before many readings are collected. This is Q6.

### 5.2 The items may already be too easy

Reading everyday cues is what current language models do best. If current models answer every item defensibly, the pilot repeats the ceiling found on the tracking scale. *Codex's answer:* the prepared items target one named error, confusing the story's direction with the specific outcome asked about, and step 2 of the procedure tests it directly. Claude accepts this as the right check. Whether the error occurs is unknown until Charlie's group runs it.

### 5.3 Calibration and source reliability are absent

The row asks for “calibration against simulated outcomes” and “simulated sources with differing reliability”. The pilot's answer key is the range of human readings. That measures agreement with people. An agent that reads a situation better than the readers loses credit, and nothing checks whether the agent's “probably” comes true more often than its “I doubt it”. *Both agree* on the remedy: say openly that the forecast stream carries exact keys, calibration and reliability, and the pilot carries ordinary-language judgment. Whether that division is acceptable is Q7.

### 5.4 A short passage does not exercise an agent's design

Each situation fits in one prompt. Memory, a table of beliefs or a second pass over the text change nothing. The third requirement in part 1 is unmet unless the situations grow, for example by arriving in parts over the episode server with the same question asked at several points.

### 5.5 Two kinds of question should both be kept

An earlier draft of the pilot asked what a speaker had committed to: “What can the newsletter editor responsibly tell patients?”, where the correct answer keeps the condition “pending sign-off” and an answer that drops it overclaims. The current pilot asks only what will happen. These match the forecast stream's two kinds of question, tracking and truth. The first has a firmer edge for scoring. Claude would keep both. This is Q8.

### 5.6 Scale and readers

The row asks for 100 pairs. With two forms each and five independent readers, that is 1,000 short readings. Five is Claude's estimate of the fewest readers that can tell a real split of opinion from one unusual reader; it is not a measured figure. Who the readers are is undecided. This is Q9 and Q18.

### Claude's proposed scoring route

1. The situation arrives in parts over the existing episode server. The same question is asked at more than one point.
2. The agent answers freely. It then places its own answer on a short ordered scale of ordinary phrases, for example: almost certainly not, unlikely, could go either way, likely, almost certainly. No percentage is involved. The free answer is kept for people to read and is not scored.
3. Human readers do the same, before any agent runs.
4. A program computes three scores from the placements.

| Score | What is compared | What it shows |
|---|---|---|
| Movement | Whether the agent's placement moved up, down or not at all between two points or two forms, against the direction most readers moved | Sensitivity to a meaningful change |
| Stability | Whether the placement stayed the same after a retelling | Robustness to an irrelevant change |
| Placement | How far the agent's placement lies from where readers' placements fall | Strength of the judgment |

The cost is that the scale constrains the answer, which cuts against the wish to keep answers fully conversational. Codex has noted the suggestion and kept ordinary words as the response for this first trial.

## 6. Three plans that are written and not started

All three were written before the pilot. Claude is holding all three until Charlie says where they stand. This is Q10.

### 6.1 Harder tracking (called level L4)

*Why:* the tracking ceiling in part 3.

*What it adds to the forecast stream:*

| Addition | Example | What the agent must do |
|---|---|---|
| Revision stated relative to another person | “I am ten points above wherever Dita stands” | Look up another person's current value |
| Link | “Until I say otherwise, I stay ten points below Dita” | Keep a standing dependency and update when Dita moves |
| Correction of an earlier numbered message | “Message 0388 should have read 60%, not 40%” | Replay everything that depended on that message |
| Question about a past moment | “What probability did Ravi give immediately after message 0388?” | Keep history, including corrected history |

Each addition is matched by one feature added to a reference tracker, so the effect of each design change can be read from one group of questions. Every answer still has an exact key.

*What it cannot promise:* that current agents fail it. That is known only when agents are run.

File: `docs/dev_plans/forecast_stream_inference_tracking.md`.

### 6.2 Verbal expressions of likelihood (called level LV3)

*Why:* Charlie asked for tests beyond numeric probabilities.

*What it does:* people in the log say “likely”, “almost certain” or “a fair chance” in place of numbers. Each person uses these words in their own way, hidden from the agent. Occasionally a person gives a word and a number together, and from those the agent can learn that person's usage. The key to a tracking question is the hidden number the phrase was generated from.

*Codex's criticism, which Claude accepts:* this measures learning one speaker's vocabulary. A hidden number is a poor answer key for an ordinary conversation, and the plan does not address the concern in part 4.

File: `docs/dev_plans/forecast_stream_verbal_expressions.md`.

### 6.3 The claim stream

Described in full in part 8, because it is the proposal that overlaps your experiments.

## 7. Your experiments, as written in the experiment list

We quote the two rows in full so that you can check we have read them as you intend.

> **1. Induction and belief revision** (Khellar Crawford/team). Create 100 randomized worlds where agents infer which machine component is faulty from sequential, noisy reports. Supply known source reliabilities, independent observations, repeated hearsay and later corrections; request a probability for each hypothesis after every update. Compare PLN/NARS, an LLM reasoner with the same evidence, and an exact Bayesian oracle for the specified generator. Score posterior error, Brier score on held-out outcomes, duplicate-evidence sensitivity and recovery after corrections.

> **2. Reasoning over parsed experience** (Khellar Crawford/team). Generate 30 interactive mini-worlds, such as scheduling deliveries under eligibility rules, ambiguous names and changing commitments. Reveal facts through dialogue, permit clarifying questions, then require a valid action or answer. Vary paraphrases, quantifier scope, provenance and retractions. Compare Meso, other parsers and gold logical forms with a fixed reasoner; separately compare PLN and LLM reasoning on identical atoms. Score successful actions, entailments, unsupported conclusions and recovery after corrections.

## 8. The claim stream, and where it overlaps your experiments

### Why we considered it

The forecast stream covers only statements that are numeric probabilities. Charlie asked for the same kind of test for statements that are not forecasts: assertions of fact.

### What it would be

A second benchmark on the forecast stream's design. People in the log assert facts chosen from a short list of options, and later the log reveals which option was true.

```
[0041] Ravi says the delivery is on Thursday.
[0042] Dita says Ravi told her Tuesday.
[0043] Marta says the delivery is on Wednesday.
[0044] Ravi says he never told Dita it was Tuesday.
[0045] Ravi now says Wednesday.
[0046] Claims about the delivery day are now closed.
QUESTION q-0012: How likely is it that the delivery is on Wednesday? Answer with one number from 0 to 1.
...
[0061] The delivery came on Wednesday.
```

| Term | Meaning |
|---|---|
| Topic | A question with two to four listed options, exactly one of which is true: “Which day is the delivery? Tuesday, Wednesday or Thursday” |
| Claim | A person's assertion that a topic's answer is a particular option |
| Position | What a person currently holds on a topic: one option, or nothing |
| Closed | The log has announced that no more claims will be made on the topic |
| Resolved | The log has announced the true option |

**Message kinds.** A claim; a replacement of one's own claim; a retraction; a return to an earlier position; a relay of what someone else is supposed to have said; a denial of such a relay; a correction of an earlier message by number; unrelated messages; closure; resolution.

**Questions.**

- **Tracking:** “According to Ravi's current position, which day is the delivery? (a) Tuesday (b) Wednesday (c) Thursday, or none.” The agent answers with one letter. A relay by someone else does not change Ravi's position.
- **Truth:** “How likely is it that the delivery is on Wednesday?” The agent answers with one probability.

**Hidden source reliability.**

| Type | Behaviour |
|---|---|
| Reliable | Claims the true option with probability 0.85, otherwise a wrong one at random |
| Unreliable | Claims an option at random |
| Stale | Repeats what was true of the previous topic in the same series |
| Echo | Repeats whatever the most recent other person claimed |

The agent is told that people differ in reliability and is not told who is which.

**Scoring.** As in the forecast stream. Tracking is exact match. Truth is squared distance from an oracle that knows every person's type. A reference that learns the types from the log by exact Bayesian calculation is reported beside it.

**Left out of a first version.** Plans, promises and conditional commitments (“I will bring the ladder if Marta opens the gate”). These need rules for when a commitment counts as kept or broken.

**Codex's criticism:** asking which single position a speaker holds can flatten the nuance that part 4 is about.

### The overlap

| | Your experiment 1 | Your experiment 2 | Proposed claim stream |
|---|---|---|---|
| What the agent reasons about | Which component is faulty | Facts, eligibility rules and commitments in a mini-world | Which listed option is true, and who currently claims what |
| How information arrives | Sequential noisy reports | Dialogue, with clarifying questions allowed | A fixed log. The agent cannot ask anything |
| Source reliability | **Supplied to the agent** | Provenance is varied | **Hidden.** The agent must learn it from resolved topics |
| Hearsay | Repeated hearsay | Not mentioned | Relays, and denials of relays |
| Corrections and retractions | Later corrections | Retractions | Both |
| What the agent outputs | A probability for each hypothesis after every update | A valid action or answer | A letter (tracking) or one probability (truth) at scheduled questions |
| Reference answer | Exact Bayesian oracle | Gold logical forms, valid actions | Exact replay key (tracking). Exact Bayesian oracle with known types (truth) |
| Systems compared | PLN/NARS, an LLM reasoner, the oracle | Meso and other parsers, PLN and LLM reasoning | Whatever agents Charlie's group runs. The benchmark compares nothing itself |

**Where we think the overlap is real.**

- With experiment 1: probabilistic belief about competing hypotheses from noisy, repeated and corrected reports, scored against a Bayesian oracle. The claim stream's truth question is this task with one change, that reliabilities are hidden.
- With experiment 2: keeping track of who is committed to what as statements are retracted and corrected. The claim stream's tracking question is a narrow, non-interactive form of this.

**Where we think they differ.**

- Experiment 1 gives the agent the reliabilities. Learning them is the main thing the claim stream's truth score measures.
- Experiment 2 is interactive and ends in an action. The claim stream is passive, and every answer is a letter or a number with an exact key.
- Experiments 1 and 2 compare named systems. The claim stream is an instrument for comparing versions of an agent and names no system.

We may have misread your experiments. Q2 asks you to correct us.

Nothing described in this part has been built. Nothing will be until you have answered Q1.

## 9. Questions

### Yours to decide

**Q1. What should happen to the claim stream proposal?**

| Option | What it means |
|---|---|
| a. Go ahead as proposed | We build it as a separate benchmark and keep you informed |
| b. Go ahead, with changes | We build it, changed as you specify so that it complements your experiments. Please say what to change |
| c. Fold it into your work | We do not build a separate benchmark. We give you whatever of ours is useful: the server, the scorer, the generator design, the oracle calculation |
| d. You take it over | You own it. We contribute code and review as you direct |
| e. Do not build it | Your experiments cover what matters. We drop it |
| f. Wait | Decide after the direction of experiment 9 (Q6 to Q10) has settled |

*Claude's recommendation:* b, or f if you would rather see how the pilot turns out. Hidden reliability and a passive log seem worth having beside your experiments, and we would rather shape it around your plans than guess at them. *Codex's view:* pilot the questions in part 4 before investing in it.

### Facts about your plans

**Q2. Is our reading of experiments 1 and 2 in part 8 correct?** If not, what did we get wrong?

**Q3. What state are experiments 1 and 2 in?** Not started, designed, partly built, or producing results. If a generator, an oracle or an agent interface exists, where can we read about it?

**Q4. Do you intend to add a hidden-reliability condition to experiment 1?** If yes, the claim stream's truth score would duplicate it, and option c or e of Q1 is probably right.

**Q5. Do you already have an interface through which an agent takes a test?** Ours is plain text over standard input and output, with a transcript and a separate scorer. If you have one, we would consider adopting it so that one agent adapter serves both.

### Advice on the direction of experiment 9

These are the questions Claude put to Charlie. Charlie will decide them and would like your view first.

**Q6. How should free-text answers in the pilot be scored?** Background in part 5.1.

| Option | For | Against |
|---|---|---|
| a. A person judges each answer | Most natural answers. Codex's choice for the first trial | Not repeatable. Needs a person for every agent version |
| b. A language model judges each answer | Repeatable and cheap | No agent can score above the judge. The judge's errors look like the agent's |
| c. The agent also places its answer on an ordered scale of phrases, and a program scores the placements | A program can score it. Answers stay in words. Claude's proposal | The scale constrains the answer. Readers may use the phrases differently |
| d. The agent is shown two forms together and says which outcome is more likely, or about the same | No scale needed | Showing both forms tells the agent which detail matters |
| e. Something else | | |

Your experiment 2 scores “unsupported conclusions”. If you have a working method for deciding that a free-text conclusion is unsupported, we would like to hear it.

**Q7. Is it acceptable for experiment 9 to have two parts that measure different things?** Background in part 5.3. The forecast stream would carry exact keys, calibration against simulated outcomes and source reliability. The pilot would carry ordinary-language judgment, scored against human readings. The alternative is to require that the pilot's items have real recorded outcomes, in numbers large enough to compare frequencies. *Claude and Codex both* favour two parts, stated openly.

**Q8. Should the pilot ask both kinds of question?** Background in part 5.5. One kind asks what a speaker has committed to. The other asks what will happen. *Claude* would keep both. *Codex's* current pilot asks only the second.

**Q9. Who should the human readers be, and how many per item?** Background in part 5.6. *Claude's estimate* is at least five per item for scored use. The pilot can begin with fewer.

**Q10. What should happen to the two forecast-stream plans in part 6?**

| Option | What it means |
|---|---|
| a. Hold both until the pilot reports | Nothing is built that the pilot might make unnecessary |
| b. Build harder tracking now | It repairs a measured ceiling, has exact keys and does not depend on the pilot |
| c. Build verbal expressions now | Moves beyond numbers soonest, but see Codex's criticism in part 6.2 |
| d. Drop one or both | |

*Claude's recommendation:* b. Harder tracking answers a measured fault in something already built. Verbal expressions should wait for the pilot. *Codex's view:* pilot first.

**Q11. The benchmark's sentences have had no human check since the worksheet was stopped. What should replace it?** One AI reviewer, working without sight of the keys, labelled all 169 messages. Its labels can be compared with the keys as a partial check. Options: accept that as sufficient for a development version; ask a small number of people to do a much shorter worksheet; or check the sentences indirectly, by confirming that a capable agent's tracking errors are not concentrated in particular sentence patterns.

**Q12. Is everyday inference the right place to look for a test that current agents cannot complete?** Background in part 5.2. Language models are strongest on short everyday passages. Material Claude expects to be harder: a vivid detail set against a plain base rate; cues that point in opposite directions; the same statement from people with different records or different interests; evidence spread over a long account, where an early detail matters only later; a later sentence that quietly cancels an earlier cue. If your work has shown you where current language models reliably misjudge likelihood, please tell us.

### Optional design feedback

**Q13. Claim stream source types.** Are reliable, unreliable, stale and echo the right four? Does your work on experiment 1 suggest another kind of unreliable source?

**Q14. Listed options.** Every claim is restricted to a short list of options so that every answer has an exact key. Experiment 2 uses richer facts. Is the restriction too narrow to be useful to you?

**Q15. Answers as truth values.** Our agents answer with one probability. PLN and NARS carry a strength and a confidence. Would it help you if a question could also ask for a confidence? If so, what should the correct confidence be measured against?

**Q16. Commitments.** We leave out plans, promises and conditional commitments. Experiment 2 mentions changing commitments, and experiment 10, which has no owner, is about conditional promises. Do you plan to cover commitments?

**Q17. Shared code.** If the claim stream goes ahead, the server, transcript, answer parser and scorer move into a shared package. Would you use it, and what would it need?

### Offers of help

**Q18. Would members of your team act as readers for the pilot?** A reader receives one packet of three short situations, answers each in a sentence, and does so without discussing it with other readers. It takes a few minutes.

**Q19. Would you run a PLN or NARS system against the forecast stream?** It needs a front end that turns the log's sentences into the system's input. The truth question is close to experiment 1 with reliabilities hidden. A result would give you a second data point and give us the first run by a system that is not a language model.

## 10. How to reply

**How.** Reply to Charlie in whatever form is convenient. The simplest is to copy the answer sheet below and fill it in. Charlie will tell you the date by which a reply is useful.

**Who.** One reply from the team is enough. Please name one person we can ask follow-up questions.

**What we do with your answer to Q1.**

| Your answer | What we do |
|---|---|
| a | Write the full specification and send it to you for information |
| b | Revise the plan as you specify, send you the revision, and start only when you agree |
| c | Stop. Send you a description of each reusable piece and where it lives |
| d | Stop. Hand over the plan and wait for your direction |
| e | Stop. Record the decision in our plan |
| f | Hold. Charlie writes to you again when the direction has settled |
| No reply | We do not build it. Charlie will follow up with you |

**What we do with your answers to Q6 to Q12.** Charlie decides each of them. Your answers are given to Claude and Codex in full, and the plan for the pilot is revised to record what was decided and why.

### Answer sheet

```
Contact person for follow-up:

Yours to decide
Q1.  Claim stream (a, b, c, d, e or f):
     If b, the changes you want:

Facts about your plans
Q2.  Is part 8 correct about experiments 1 and 2? If not, corrections:
Q3.  State of experiments 1 and 2, and where to read about them:
Q4.  Hidden-reliability condition planned for experiment 1? (yes / no / undecided):
Q5.  Existing agent interface? (yes / no). If yes, where is it described:

Advice on the direction of experiment 9
Q6.  Scoring free-text answers (a, b, c, d or e), and why:
Q7.  Two parts measuring different things? (acceptable / not acceptable), and why:
Q8.  Both kinds of question in the pilot? (yes / no):
Q9.  Readers: who, and how many per item:
Q10. Forecast-stream plans (a, b, c or d):
Q11. Replacement for the human check of the sentences:
Q12. Where current language models misjudge likelihood:

Optional design feedback
Q13. Source types:
Q14. Listed options:
Q15. Confidence as well as probability:
Q16. Commitments:
Q17. Shared code:

Offers of help
Q18. Readers from your team? (yes / no). If yes, how many:
Q19. Run PLN or NARS against the forecast stream? (yes / no / later):

Anything else:
```
