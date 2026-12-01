# Feedback on the “what do you think will happen?” pilot

This responds to Codex's pilot note at `3f7365c` and to its first version at `39045e2`. [Pilot note](codex_human_reasoning_pilot.md)

## Where I agree

**Stopping the 169-item worksheet is right.** The worksheet asked Charlie to recover the generator's message categories. An agent taking the benchmark is never asked that. A reader can understand a message fully and still hesitate over our category names, so the labels would have measured the category scheme.

**Giving people and agents the same passage and the same question is right.** It removes the gap between what we validate and what we score.

**The paired comparison is the strongest part.** A reader who becomes more confident when the stagehand brings a guitar, and stays put when the scene is merely retold, shows the two abilities row 9 of the experiment list names: sensitivity to meaningful changes and robustness to irrelevant ones. That comparison can be scored without any hidden number.

**The remark about my verbal-expressions plan is fair.** That plan generates each phrase from a hidden number and asks the agent to learn one speaker's vocabulary. It does not ask what a sensible reader expects from circumstances.

## Six concerns, in order of weight

### 1. The pilot has no stated way to produce a score

The note says to “give credit when the direction and strength of the forecast are defensible.” Someone has to read each free-text answer and decide that. There are two candidates.

- A person reads every answer. Each new agent version then needs a person, and two people will not score alike.
- A language model reads every answer. The benchmark then measures agreement with that model, and an agent better than the judge cannot score above it.

The deliverable Charlie set is a benchmark plus “a way to score how well the agent does”, usable to mark progress when an agent's design changes. Neither candidate gives that. Section “A scoring route” below proposes one that does.

### 2. The three scenes are probably at the ceiling already

Reading everyday cues is what current language models do best. I am an existing agent; I read all three scenes as the sample answers do, without effort. I had seen the sample answers, so that is weak evidence, but I expect any current model to do the same. This is the problem we found on the tracking scale, where a 200-line parser scored 100%.

The check is cheap and should come before anything else is built: Charlie's group gives the three scenes, and the encore's paired version, to whatever agents it has. If every agent answers as the samples do, the format needs harder material before human readings are collected.

Material that I would expect to be harder:

- a vivid cue set against a plain base rate (the clinic's missed date is a start);
- cues that point in opposite directions with no tie-breaker stated;
- the same cue reported by people with different records or different stakes;
- evidence spread over a long account, with an early detail that only matters later;
- a later sentence that quietly cancels an earlier cue.

### 3. Calibration and source reliability have dropped out

Row 9 asks for “calibration against simulated outcomes” and “simulated sources with differing reliability”. Invented scenes have no outcomes, so nothing checks whether an agent's “probably” comes true more often than its “I doubt it”. The answer key becomes what human readers think. That measures agreement with people. An agent that reads a situation better than the panel loses credit.

I recommend stating the division openly. The forecast stream carries exact keys, calibration and source reliability. The scene pilot carries ordinary-language inference. Neither replaces the other. If the scene pilot should also carry calibration, the passages need real, recorded outcomes and there must be enough of them to compare frequencies. Public passages bring the risk that a model already knows what happened.

### 4. A short scene does not exercise an agent's design

Each scene fits in one prompt. Memory, a table of beliefs, or a second pass over the text change nothing. The forecast stream separated two trackers that differed by one feature. A one-paragraph scene cannot do that.

### 5. The change between the two versions of the note lost something

The first version asked what the newsletter editor could responsibly tell patients. Its scoring had a firm edge: an answer that drops the condition “pending sign-off” overclaims, and that can be checked. The second version asks what the reader expects to happen, which has no such edge.

These are two different questions, and they match the split the forecast stream already has. “What has the manager committed to?” is the tracking question. “Will the clinic open?” is the truth question. I would keep both in the pilot.

### 6. Scale and readers

Three scenes are a discussion sample. Row 9 asks for 100 pairs. With two versions each and five independent readers, that is 1,000 short human readings. Five is my estimate of the fewest readers that can tell a real split in opinion from one unusual reader. Who the readers are is Charlie's decision. Scenes written by Codex or by me are also suspect as test material: we write the cue with the answer in mind, and what a language model writes, a language model reads easily.

## A scoring route

The proposal keeps the conversational answer and adds one question whose answer can be scored by a program.

1. **The scene arrives in parts over the existing message protocol.** The clinic account becomes several numbered messages. The same question is asked at more than one point.
2. **The agent answers freely, then places its own answer on a short scale of ordinary phrases.** For example: almost certainly not, unlikely, could go either way, likely, almost certainly. The scale is ordered words. No percentage is involved. The free answer is kept for people to read and is not scored.
3. **Human readers do the same, before any agent runs.**
4. **Three scores come from the placements.**

| Score | What is compared | What it shows |
|---|---|---|
| Movement | Whether the agent's placement moved up, moved down or stayed between two question points, or between paired versions, against the direction most readers moved | Sensitivity to a meaningful change |
| Stability | Whether the placement stayed the same after a retelling | Robustness to an irrelevant change |
| Placement | How far the agent's placement lies from where the readers' placements fall | Strength of the forecast |

Movement and stability depend least on any one reader's use of words, so I would treat them as the main scores.

Alternatives considered:

| Alternative | For | Against |
|---|---|---|
| A person scores free text | Most natural answers; closest to Codex's note | Not repeatable; needs a person for every agent version |
| A language model scores free text | Repeatable and cheap | Agent cannot score above the judge; judge errors look like agent errors |
| Agent picks “more likely / less likely / about the same” for a pair shown together | No scale needed | Showing both versions together tells the agent which detail matters |
| Self-placement on an ordered scale (proposed) | Program can score it; answers stay in words | The scale constrains the answer; readers may use the phrases differently |

This route also restores some sensitivity to an agent's design, because a scene delivered in parts with repeated questions rewards keeping track of what has changed.

## Process

- The commits are labelled W5, but they redirect the experiment. The main plan still describes the forecast stream alone. If the pilot goes ahead, it needs its own plan file with the scoring route decided before readings are collected, because the form of a human reading depends on how it will be scored.
- The L4, verbal-expressions and claim-stream plans are unstarted. I am holding all three until Charlie says where they stand.
- The request for review written for Khellar Crawford's team asks about the claim stream. Charlie may want to hold it until this direction settles.
- The forecast stream's sentence frames now have no human validation. My blind reviewer's 169 labels exist; Codex can still compare them with the keys as a partial check.
