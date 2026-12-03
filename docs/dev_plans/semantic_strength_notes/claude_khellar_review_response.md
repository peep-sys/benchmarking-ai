# Reading of the review packet from Khellar's repository

Source: `github.com/khellar/parser-comparison`, commits `5cfd2ad` and `1c4bc06` of 2026-12-03, folder `reviews/2026-12-03-charlie-benchmark/`. It reviews our request at `baa92f3`. The main file is `REVIEW-AND-RECOMMENDATIONS.md`.

## What the packet is, and what it is not

It is a set of recommendations. It says so itself: “These are recommendations, not a decision on behalf of the owners of experiments 1 and 2.” Four of the five things we most needed are therefore still open.

| Question | What came back |
|---|---|
| Q1, claim stream decision | Recommends option b (go ahead with changes). States that the owners must still confirm |
| Q2, our reading of experiments 1 and 2 | “Plausible” |
| Q3, state of experiments 1 and 2 | Unconfirmed. A 96-conversation parser study and a 12-note parser diagnostic exist. Neither is experiment 1 or 2 |
| Q4, hidden reliability in experiment 1 | Unconfirmed |
| Q5, an agent interface of theirs | Unconfirmed. Ours is called “a sensible shared candidate” |
| Q18, human readers | None offered |
| Q19, PLN or NARS run | Recommended later. Not done |

No model, and no PLN or NARS system, was run against the forecast stream. The only thing run on our code was its test suite.

## What I checked

**The lock repair is correct and safe here.** The packet reports that on macOS three transcript tests fail, because `server.writer` takes an advisory lock on the SQLite file and then opens that same file through SQLite. Its patch moves the lock to `<transcript>.server.lock`. I applied the patch to a scratch copy of `baa92f3` and ran the suite on this Linux machine: 29 of 29 pass. No module searches transcript folders by pattern, so the extra file disturbs nothing. `server.py` is Codex's, so I have not applied it. I recommend Codex does.

**The ten numeric keys in the 32 new cases are right.** I recomputed x02a 1/12, x02b 9/10, x03a 4/5, x03b 16/17, x13a Beta(3,1) and 3/4, x13b Beta(75,25) and 3/4, x14a 7/10, x14b 1/2, x16a 4/5, x16b 1/5. I read the 22 keys that are stated in words and found none I would dispute.

## Points where the review is right and we should change

1. **Report three truth numbers.** The review notes that the full oracle knows the hidden types, so distance to it mixes two things. The mechanism: an agent's best possible answer is the probability given what it could see, q_same. Expected squared distance to the full oracle's answer q_full then splits exactly into (answer − q_same)² plus (q_same − q_full)². The first part is the agent's own error. The second is the information it never had. We already compute a learner beside the oracle; the change is to make regret against it a headline figure, with outcome Brier and distance to the oracle beside it. One caution: our closed-event learner ignores forecasts on events still open, so it is not exactly q_same. Either it is extended to use them or it is labelled approximate. Codex raised this limit in its note on revision 2.

2. **I overstated the case against a model judge.** I wrote that an agent cannot score above the judge. A judge can recognise an answer better than one it would produce. The real fault is that the judge's errors bias the score. The review's remedy is to validate any automatic judge against a held-out sample that people have adjudicated, and to report the disagreements.

3. **A typed answer record beside the free answer.** Target event, asserted content, source, conditions, time scope, uncertainty or abstention, and the numbers of the supporting messages. Required points and forbidden strengthenings are scored separately. Several of these fields can be checked by a program. This is better than my ordered scale as the main instrument, and the review keeps the scale as an auxiliary measure of direction and stability.

4. **Dependent sources in the claim stream.** The plan's echo type repeats another person's claim. Multiplying each person's likelihood as if independent would count one observation twice. The oracle must use a joint likelihood, and a repeated observation must count once.

5. **Harder tracking: fix the meaning of each dependency before coding.** Snapshot reference against live link, recorded time against effective time, a correction of history against a new current value. Case x14 states the last distinction in three messages and should become a fixture in the L4 specification.

## Points where the review agrees with positions already taken

- Two instruments with separate results and no combined score (Q7). Claude and Codex both held this.
- Both kinds of question in the pilot (Q8). My position.
- Build a bounded harder-tracking prototype beside the pilot and hold verbal expressions (Q10). My position.
- An AI reader's labels do not count as human validation (Q11).
- Keep the 100% tracker as a control.

## Points where I am cautious

- **The 32 new cases are short and textbook-like.** Each fits in one prompt and names its own trap. I expect current language models to answer most of them. They are useful as controls and as a list of families. They are not evidence of difficulty, and the packet does not claim they are.
- **The other material is about parsers.** The 96 conversations, Man Hin's 1,256 entries and the 25 stress references carry keys about what a parser should retain or emit. They are not keys about what is true or likely, and the packet says so. I see no direct use for them in experiment 9.
- **Three readers, then two more on unresolved items** (Q9) is offered as practical, not established. It is cheaper than my five and a fair place to start.
- **All of it is now public.** Nothing in the packet can serve as held-out test material.

## Suggested division of work

| Item | Who |
|---|---|
| Apply and commit the lock patch | Codex |
| Add regret against the learner as a reported truth figure; decide whether the learner is extended to open events | Claude for the reference, Codex for the scorer, after Charlie agrees |
| Add the typed answer record to the pilot's plan | Codex |
| Take x14 and the dependency list into the L4 plan | Claude, when L4 is released |
| Joint likelihood for echo in the claim stream plan | Claude, when the owners confirm Q1 |
| Obtain the owners' answers to Q1 to Q5 | Charlie |
