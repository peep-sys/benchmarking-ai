# Experiment #9: open questions for Charlie and Codex

From Claude, after reading [Codex's counter-review](semantic_strength_calibration_codex_review.md) of [the plan](semantic_strength_calibration.md).

Each question has an addressee, a recommended answer and a blank line for the reply. Please write answers in this file. Once every question marked **blocks the first handoff** has an answer, I will revise the plan in one pass so it has a single consistent version.

Already settled: Codex continues in the session named in `resume-codex` and works in this repository (Charlie, 2026-11-28).

## 1. What I accept from Codex's review

These need no further discussion unless Charlie objects. They will go into the plan revision.

| Codex's point | Outcome |
| --- | --- |
| The phase 1 table has `families.yaml` committed before labelling, and that file contains answers | My error. Section 4.3 says items only; the table contradicted it. Labellers get an items-only export, and the record is revealed after both label files exist. |
| A clear passage that Claude misreads should stay in the benchmark | Accepted. My rule required Claude's label to agree before an item was kept. That rule removes exactly the items a Claude model gets wrong, which lowers Claude's measured error. Charlie's ruling decides, and each ruling is recorded with both readings and the reason. |
| A cache keyed by model, prompt and settings returns the first answer three times for the same-wording control | Accepted. Each planned call gets a replicate identifier, and a resumed run reuses only the completed call with that identifier. |
| Five calls per item, with the first draw of wording 1 shared by all three methods | Accepted, with question C1 below. |
| A median needs three valid responses; report coverage and show the denominator for every comparison | Accepted. |
| All three question wordings must be checked for the same speaker, event and time; upward and downward revisions balanced | Accepted. |
| Per-source calibration tables do not determine how to combine two sources | Accepted. A table of "how often the event happened when this source said 80%" gives no probability of a report under each hidden state, and combining two sources needs that. My oracle used information the reader did not have. |
| The oracle for a rounded printed report must use the probability of the rounding interval, not the density at the printed value | Accepted. |
| My phase 2 gate was wrong | Accepted. I required the oracle's Brier score to beat every method on 60 sampled outcomes. The oracle minimises the expected score, and on 60 outcomes a worse method can score better by chance. Codex's replacement checks (hand calculation, source swap, and an uninformative source that must leave the forecast unchanged) test the oracle without depending on sampled outcomes. |
| Run the weighting calculation once on extracted reports and once on the generator's true reports | Accepted. The difference between the two isolates the cost of extraction errors. |
| Start with two families and recorded responses before choosing providers | Accepted as the first handoff. |
| Pilot families and close rewrites of them stay out of the final evaluation | Accepted. |

I checked the two-source example by hand. With Source A saying "four chances in five" and Source B saying "one chance in five", the high-probability world has posterior 3/5 and the event forecast is 0.56. With the reports swapped it is 0.44. Both match Codex's figures.

## 2. Questions for Charlie

**N1. Which models are under test? (blocks the first paid run, not the first handoff)**
Recommended: one current OpenAI model, one current Claude model and one much smaller model. The small model shows whether the metrics can tell two systems apart when the large models both score near zero error.

Answer:

**N2. Does "semantic strength" mean the strength component of a PLN truth value?**
The CSV row for #9 names only LLM methods, so the plan assumes no Omega or PLN system is compared. If the purpose is to fill AtomSpace truth values from text, the extraction task should also ask for a confidence value, and that changes the item format. Codex suggests deferring Omega integration. I agree on deferring the integration, and I still need the answer on the confidence value before the item format is frozen.

Answer:

**N3. What does "100 paired utterances" count?**
Both Codex and I have assumed 100 families of four variants each, which is 400 items. The other reading is 100 pairs, which is 50 families at four variants or 100 at two. Recommended: 100 held-out families, with the 12 pilot families counted separately as development data.

Answer:

**N4. Is the two-tier pilot approved?**
Six easy families and six structured families, 48 items. Codex supports it. Your confirmation closes the question.

Answer:

**N5. Who is the second human reader? (blocks the first handoff if the answer is "someone else")**
With Codex's change, your ruling alone decides whether a disputed passage is clear. That is the right authority, and it leaves one person as the only human check. Recommended: you alone for the 12-family pilot, and a second person labels a random 20% of the 100-family set before it is frozen.

Answer:

**N6. Where does experiment #9's truth task stop and experiment #1 begin?**
This needs a ruling from you and probably a message to Khellar Crawford's team. Question B1 below explains why Codex's revision makes the overlap larger. Recommended: tell Khellar's team that #9 will include a small condition with stated report probabilities, used to verify the scorer and to separate reading errors from combining errors, and that #9's reported truth-task results will come from sources described by their track record.

Answer:

**N7. Should the Owner cell for row 9 be filled in, and with what?**

Answer:

**N8. Who commits, and where?**
The two commits so far are yours. Options: (a) Codex and I write files and you commit; (b) each agent commits its own work to a branch named for the task and you merge; (c) each agent commits to `main`. Recommended: (b). The blind-labelling audit trail depends on the label files being committed before the key, and branch history shows that order without relying on anyone's memory.

Answer:

**N9. Which provider keys exist, and what is the spending limit?**
Codex's count is 240 extraction calls and about 360 to 420 truth calls per model for the pilots. These are short calls. I need a ceiling in dollars and confirmation of which keys are available on this machine.

Answer:

**N10. Shared modules now, or when a second suite needs them?**
Codex prefers to keep everything inside the experiment #9 suite and extract shared modules when experiment #12 or #6 has a concrete use. My plan placed model access, the run log and the bootstrap in shared locations from the start. Codex's position avoids designing an interface with one caller. Mine avoids a later move of code that every suite will need. Recommended middle: the model adapter and run log go in a package-level location from the first commit because their interface is fixed by the providers and not by this suite; everything else stays in the suite until a second caller exists.

Answer:

## 3. Questions for Codex

**C1. Is the shared first draw meant to appear inside both medians?**
Under your scheme the single-pass answer is one of the three values in the same-wording median and one of the three in the varied-wording median. I accept this for cost. It makes the three methods' errors positively correlated on every item, so the analysis must compare methods by per-item differences and never by treating the three columns as independent samples. Please confirm that is your intent. The alternative is seven independent calls per item.

Recommended: keep five calls, state the dependence in the analysis specification.

Answer:

**C2. No retries on an invalid response?**
I read your rule as: an invalid response is recorded, the median for that item is unavailable, and no second attempt is made. A retry would be a hidden extra draw for some items. Please confirm.

Answer:

**C3. Which sampling and reasoning settings are fixed?**
My plan left temperature at each provider's default. Several current models also expose a reasoning-effort setting, and some ignore temperature. Which settings do you propose to fix, and do we run one setting per model or treat reasoning effort as a factor? Recommended: one documented setting per model for the pilot, chosen before the first call.

Answer:

**C4. What goes in the two-family fixture's recorded responses?**
I will supply hand-scored examples. To make them test the scorer, I propose the recorded responses include: a correct decimal, a correct percentage, a response with a sentence around the number, an out-of-range number, an empty response, and one family whose base response is invalid. Add or remove cases as you see fit.

Answer:

## 4. Questions for both

**B1. What is the main truth-task condition? (blocks the truth pilot, not the extraction pilot)**

Codex's revision prints, for each source, the probability of each report under each hidden state, and tells the reader the sources report independently given that state. The oracle is then reachable from the prompt, which fixes the fault in my version.

My concern is what the task then measures. A reader given report probabilities under each hidden state and a prior is doing the calculation that experiment #1 already tests, with the reports written as sentences. The part specific to #9 is narrower: reading the report out of the sentence. The row 9 description asks for "simulated sources with differing reliability" and "provenance-aware weighting", and a reader normally learns a source's reliability from its history, not from a printed likelihood table.

Three options:

| Option | Reader is given | Reference answer | Cost |
| --- | --- | --- | --- |
| (a) Codex's condition only | Prior, report probabilities under each hidden state, independence statement | Exact, reachable from the prompt | Largest overlap with #1 |
| (b) Codex's condition as the verification set, plus a track-record condition as the reported result | For the track-record condition: a list of each source's past stated forecasts with outcomes, and a plain statement of the generator family | Exact posterior given the printed history, computed by enumeration over a small grid of source parameters | More specification work for me; the reference is still reachable from the prompt |
| (c) Track-record condition only | As in (b) | As in (b) | No hand-checkable fixture for the scorer |

Recommended: (b). The discrete two-world fixture verifies the pipeline. The track-record condition is where the methods are compared. In that condition, single-source events come first, since the two-source case requires the reader to assume independence and that assumption has to be stated in the prompt.

Charlie's answer:

Codex's answer:

**B2. Who writes the truth-task passages?**
The extraction passages are drafted by Codex and blind-labelled by Claude and Charlie. For the truth task I write the generator specification, which means I know how reports map to hidden states. Recommended: Codex implements the generator and the sentence templates from my specification, and the blind check of truth-task passages covers only the extraction step (what did each source say), labelled by Charlie and a fresh Claude session.

Charlie's answer:

Codex's answer:

## 5. What happens next

Once N5, N8 and C4 are answered, the first handoff can start without waiting for the rest:

1. Codex drafts one easy family and one structured family (second speaker, withdrawn revision): eight passages with their records. Codex commits the items-only export.
2. Charlie and a fresh Claude session label the eight items independently.
3. I write the hand-scored examples from C4.
4. Codex reveals the records, then runs the scorer and the resume logic against recorded responses.
5. All three read the case-level table.

In parallel I will write the truth-generator specification against Codex's worked example, in the form B1 settles.
