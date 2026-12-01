# Request for review: a proposed "claim stream" benchmark that overlaps experiments 1 and 2

**To:** Khellar Crawford and team, owners of experiments 1 and 2 in the AI evaluation experiment list.
**From:** Charlie, working with two AI coding partners (Claude and Codex) on experiment 9.
**Written:** 2026-12-01. **Status of the proposal:** a plan only. Nothing described in section 3 has been built, and nothing will be until you have replied.

## What we are asking of you

We are considering a new benchmark that sits close to your experiments 1 and 2. Before we build it we want three things from you:

1. **A decision** on whether we should build it at all, and if so who should own it (question A in section 6).
2. **Facts about your own plans** for experiments 1 and 2, so that we do not duplicate them (questions B1 to B4).
3. **Design feedback**, if you have any (questions C1 to C5). These are optional.

Section 6 lists every question with the options we see and our own recommendation. Section 7 says how to reply and what we will do with each possible answer. You do not need to read anything other than this document.

## 1. Background: what experiment 9 has produced so far

Experiment 9 is "Semantic strength and uncertainty calibration". We have built a benchmark for it called the **forecast stream**. It matters here because the proposal in section 3 reuses its design.

### What an agent does

The agent under test connects to a small program, the episode server, which sends it a log of messages one at a time as plain text. In the log, named people give probabilities for future events, revise them, take revisions back, repeat what others said, and talk about unrelated things. Later messages announce whether each event happened.

At intervals the log stops and asks a question. The agent replies with one line containing one number, and the log continues. There are two kinds of question:

- **Tracking question.** "What probability does Ravi currently give for the ferry sailing on time?" The answer is fixed by the messages so far. It tests reading and bookkeeping.
- **Truth question.** "How likely is it that the ferry sails on time?" The best answer depends on how reliable each speaker has been on events that have already resolved. Each speaker has a hidden reliability type (for example well calibrated, overconfident, or usually wrong). The agent is told that reliability differs and is not told who is which.

### How it is scored

- **Tracking** is scored by exact match against a key computed from the log.
- **Truth** is scored by squared distance from an **oracle**: a calculation that knows every speaker's hidden type and gives the exact probability of the event given what the speakers said. An agent must estimate the types from limited evidence, so it cannot match the oracle except by chance. A second reference, which learns the types from the log by exact Bayesian calculation, marks what is attainable.

### What exists today

- A seeded generator of episodes at three levels of difficulty (roughly 30, 190 and 830 messages).
- The episode server, which speaks plain text over standard input and output and keeps a transcript.
- A scorer that reads a transcript and reports both scores with intervals.
- An independent second implementation of the answer key, which agrees with the generator on 21,500 questions.
- Ten reference agents made of ordinary code with no AI model, used to mark points on each scale.

The agent under test can be anything that reads and writes text. The benchmark does not call any model itself.

## 2. Your experiments, as written in the experiment list

We quote the two rows in full so that you can check we have read them as you intend.

> **1. Induction and belief revision** (Khellar Crawford/team). Create 100 randomized worlds where agents infer which machine component is faulty from sequential, noisy reports. Supply known source reliabilities, independent observations, repeated hearsay and later corrections; request a probability for each hypothesis after every update. Compare PLN/NARS, an LLM reasoner with the same evidence, and an exact Bayesian oracle for the specified generator. Score posterior error, Brier score on held-out outcomes, duplicate-evidence sensitivity and recovery after corrections.

> **2. Reasoning over parsed experience** (Khellar Crawford/team). Generate 30 interactive mini-worlds, such as scheduling deliveries under eligibility rules, ambiguous names and changing commitments. Reveal facts through dialogue, permit clarifying questions, then require a valid action or answer. Vary paraphrases, quantifier scope, provenance and retractions. Compare Meso, other parsers and gold logical forms with a fixed reasoner; separately compare PLN and LLM reasoning on identical atoms. Score successful actions, entailments, unsupported conclusions and recovery after corrections.

## 3. The proposal: a claim stream

### Why we want it

The forecast stream only covers statements that are numeric probabilities. Charlie wants the same kind of test for statements that are not forecasts: assertions of fact.

### What it would be

A second benchmark built on the forecast stream's design. People in the log assert facts chosen from a short list of options, and later the log reveals which option was true.

A short example of a log:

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

**Terms.**

| Term | Meaning |
| --- | --- |
| Topic | A question with two to four listed options, exactly one of which is true: "Which day is the delivery? Tuesday, Wednesday or Thursday" |
| Claim | A person's assertion that a topic's answer is a particular option |
| Position | What a person currently holds on a topic: one option, or nothing |
| Closed | The log has announced that no more claims will be made on the topic |
| Resolved | The log has announced the true option |

**Message kinds.** A claim; a replacement of one's own claim; a retraction; a return to an earlier position; a relay of what someone else is supposed to have said; a denial of such a relay; a correction of an earlier message by number; unrelated messages; closure; resolution.

**Questions.**

- **Tracking:** "According to Ravi's current position, which day is the delivery? (a) Tuesday (b) Wednesday (c) Thursday, or none." The agent answers with one letter. A relay by someone else does not change Ravi's position.
- **Truth:** "How likely is it that the delivery is on Wednesday?" The agent answers with one probability.

**Hidden source reliability.** Each person has a hidden type, drawn at random at the start of an episode:

| Type | Behaviour |
| --- | --- |
| Reliable | Claims the true option with probability 0.85, otherwise a wrong one at random |
| Unreliable | Claims an option at random |
| Stale | Repeats what was true of the previous topic in the same series |
| Echo | Repeats whatever the most recent other person claimed |

The agent is told in plain words that people differ in reliability. It is not told the types or who has which. It can learn them from topics that have resolved.

**Scoring.** As in the forecast stream. Tracking is exact match. Truth is squared distance from an oracle that knows every person's type and computes the exact probability of each option given the closing claims. A reference that learns the types from the log by exact Bayesian calculation is reported beside it.

**What we would leave out of a first version.** Plans, promises and conditional commitments ("I will bring the ladder if Marta opens the gate"). These need rules for when a commitment counts as kept or broken.

## 4. Where the proposal overlaps your experiments

| | Your experiment 1 | Your experiment 2 | Proposed claim stream |
| --- | --- | --- | --- |
| What the agent reasons about | Which component is faulty | Facts, eligibility rules and commitments in a mini-world | Which listed option is true, and who currently claims what |
| How information arrives | Sequential noisy reports | Dialogue, with clarifying questions allowed | A fixed log. The agent cannot ask anything |
| Source reliability | **Supplied to the agent** | Provenance is varied | **Hidden.** The agent must learn it from resolved topics |
| Hearsay | Repeated hearsay | — | Relays, and denials of relays |
| Corrections and retractions | Later corrections | Retractions | Both |
| What the agent outputs | A probability for each hypothesis after every update | A valid action or answer | A letter (tracking) or one probability (truth) at scheduled questions |
| Reference answer | Exact Bayesian oracle | Gold logical forms, valid actions | Exact replay key (tracking). Exact Bayesian oracle with known types (truth) |
| Systems compared | PLN/NARS, an LLM reasoner, the oracle | Meso and other parsers, PLN and LLM reasoning | Whatever agents Charlie's group runs. The benchmark compares nothing itself |

**Where we think the overlap is real.**

- With experiment 1: probabilistic belief about competing hypotheses from noisy, repeated and corrected reports, scored against a Bayesian oracle. The claim stream's truth question is this task with one change, that reliabilities are hidden.
- With experiment 2: keeping track of who is committed to what as statements are retracted and corrected. The claim stream's tracking question is a narrow, non-interactive form of this.

**Where we think they differ.**

- Experiment 1 gives the agent the reliabilities. Learning them is the main thing the claim stream's truth score measures.
- Experiment 2 is interactive and ends in an action. The claim stream is passive and every answer is a letter or a number with an exact key.
- Experiments 1 and 2 compare named systems (PLN, NARS, Meso). The claim stream is an instrument for comparing versions of an agent and names no system.

We may have misread your experiments. If so, the comparison above is wrong, and question B1 asks you to correct it.

## 5. What is not affected by your answer

The forecast stream and its planned extensions (forecasts stated in words such as "likely", and a harder tracking level) go ahead whatever you decide. They concern experiment 9 only. Your answer affects only the claim stream.

## 6. Questions

### A. The decision we need (please answer)

**A. What should happen to the claim stream proposal?**

| Option | What it means |
| --- | --- |
| A1. Go ahead as proposed | We build it as a separate benchmark. You are kept informed |
| A2. Go ahead, with changes | We build it, changed as you specify so that it complements your experiments. Please say what to change |
| A3. Fold it into your work | We do not build a separate benchmark. We give you whatever of ours is useful: the server, the scorer, the generator design, the oracle calculation |
| A4. You take it over | You own it. We contribute code and review as you direct |
| A5. Do not build it | Your experiments already cover what matters. We drop it |

*Our recommendation:* A2. We think hidden reliability and a passive stream are worth having beside your experiments, and we would rather shape it around your plans than guess at them.

### B. Facts about your plans (please answer, briefly)

**B1. Is our reading of experiments 1 and 2 in section 4 correct?** If not, what did we get wrong?

**B2. What state are experiments 1 and 2 in?** Not started, designed, partly built, or producing results. If there is a generator, an oracle or an agent interface already, where can we read about it?

**B3. Do you intend to add a hidden-reliability condition to experiment 1?** If yes, the claim stream's truth score would duplicate it, and A3 or A5 is probably right.

**B4. Do you already have an interface through which an agent takes a test?** Ours is plain text over standard input and output, with a transcript and a separate scorer. If you have one, we would consider adopting it so that one agent adapter serves both.

### C. Design feedback (optional)

**C1. Source types.** Are reliable, unreliable, stale and echo the right four? Is there a kind of unreliable source that your work on experiment 1 suggests we should include?

**C2. Listed options.** We restrict every claim to a short list of options so that every answer has an exact key. Experiment 2 uses richer facts. Is the restriction too narrow to be useful to you?

**C3. Answers as truth values.** Our agents answer with one probability. Your experiments compare PLN and NARS, which carry a strength and a confidence. Would it be useful to you if a question could also ask for a confidence, and if so what should the correct confidence be measured against?

**C4. Commitments.** We leave out plans, promises and conditional commitments. Experiment 2 mentions changing commitments, and experiment 10, which has no owner, is about conditional promises. Do you plan to cover commitments, or should a later version of the claim stream do so?

**C5. Shared code.** If the claim stream goes ahead, we will move our server, transcript, answer parser and scorer into a shared package. Would you use it, and is there anything it would need for you to do so?

## 7. How to reply, and what happens next

**How.** Reply to Charlie in whatever form is convenient. The simplest is to copy the answer sheet below and fill it in. Charlie will tell you the date by which a reply is useful.

**Who.** One reply from the team is enough. Please name one person we can ask follow-up questions.

**What we do with your answer to A.**

| Your answer | What we do |
| --- | --- |
| A1 | Write the full specification and send it to you for information |
| A2 | Revise the plan as you specify, send you the revision, and start only when you agree |
| A3 | Stop. Send you a description of each reusable piece and where it lives |
| A4 | Stop. Hand over the plan and wait for your direction |
| A5 | Stop. Record the decision in our plan |
| No reply | We do not build it. Charlie will follow up with you |

### Answer sheet

```
Contact person for follow-up:

A.  Decision (A1, A2, A3, A4 or A5):
    If A2, the changes you want:

B1. Is section 4 correct? If not, corrections:
B2. State of experiments 1 and 2, and where to read about them:
B3. Hidden-reliability condition planned for experiment 1? (yes / no / undecided):
B4. Existing agent interface? (yes / no). If yes, where is it described:

C1. Source types:
C2. Listed options:
C3. Confidence as well as probability:
C4. Commitments:
C5. Shared code:

Anything else:
```
