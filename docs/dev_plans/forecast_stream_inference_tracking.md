# Forecast stream: tracking that needs inference (level L4)

Written by Claude on 2026-11-30 for Charlie and Codex. It extends [the forecast stream plan](forecast_stream_benchmark.md) and does not replace it. Nothing here is built yet.

## 1. Why this plan exists

The benchmark has two scores. The truth score has a top no agent reaches. The tracking score does not: on levels L1 to L3 a 200-line pattern-matching program answers every tracking question correctly ([measurements](semantic_strength_notes/claude_forecast_stream_W8.md)).

Charlie decided on 2026-11-30 that the tracking score must itself be hard for current agents. Accepting it as a reliability check was the alternative, and it was declined.

### What makes tracking easy today

Every message at L1 to L3 has two properties:

1. **Its effect can be read from the message alone, or from the message and the speaker's previous value.** "I now give it 40%" sets a number. "I take back my last change" needs one earlier number.
2. **Its effect happens when it is read and never changes afterwards.** Once a message has been turned into a table entry, the message can be forgotten.

An agent that reads each message into a record and keeps a table of current values therefore needs nothing else. More varied wording does not change this, because a language model reads any unambiguous sentence.

### What this plan changes

It adds messages that break each property:

- A message whose effect depends on **another speaker's** current value.
- A message that creates a **standing link**, so a speaker's value later changes without that speaker saying anything.
- A message that **corrects an earlier message**, so values already computed must be computed again.
- A question about a **past moment**, so discarded history is needed.

Each one forces a different addition to the agent's design: a lookup across speakers, a dependency between entries, and a stored log that can be replayed.

### What this plan cannot promise

Every tracking answer stays exact and computable from the log. An agent that reads every message correctly and replays the log correctly will still score 100. The plan raises what a perfect score requires. Whether today's agents meet that requirement is known only when Charlie's group runs them.

## 2. The new level

L1 to L3 stay exactly as they are. Their generator, key, references and reference agents are verified, and Codex's reference tables for them go ahead as the baseline.

The additions form a new level, **L4**, with L3's sizes: 10 sources, 60 events, five source types. Closing reports are drawn exactly as at L3, so the truth score, the full oracle and the closed-event learner apply to L4 without change. A comparison of L3 and L4 on the same agent then isolates the new tracking demands.

The levels the first plan called L4 and L5 (reliability that differs by topic, reliability that changes, groups that copy one member) make the truth score harder. They become L5 and L6 and stay unplanned.

## 3. The four additions

### Terms

| Term | Meaning |
| --- | --- |
| Standing forecast | The probability a source currently holds for an event, as defined in the world specification |
| Target | The other source that a cross-speaker revision or a link refers to. It forecasts the same event |
| Offset | A difference between two standing forecasts, a multiple of 5 points from −90 to +90 |
| Link | A standing rule that one source's forecast equals the target's forecast plus an offset |
| The log as it now stands | The sequence of statements with every correction received so far applied to the statement it corrects |

### 3.1 Cross-speaker revision

Example: "Ravi puts the ferry ten points above where Dita stands."

**Effect.** Ravi's standing forecast becomes Dita's standing forecast on that event at that moment, plus the offset. It is a single change. Dita's later statements do not move Ravi.

**What it demands.** The agent must hold Dita's correct value at that moment. An error in Dita's entry becomes an error in Ravi's.

**How it is generated.** In value terms it is an absolute revision: the path builder draws the new value as it does now. The text then states the difference between that value and the target's standing forecast, whatever the difference is. No new constraint on values arises. The only structural condition is that the target has already forecast the event.

### 3.2 Link

Example: "From now on Ravi stays five points below Dita on the ferry."

**Effect.** While the link holds, Ravi's standing forecast is Dita's standing forecast plus the offset. When Dita revises, withdraws or is corrected, Ravi's forecast moves at that message, though Ravi says nothing. The link ends at Ravi's next statement on that event.

**What it demands.** A table of numbers is not enough. The agent must record that one entry depends on another and update it whenever the other changes.

**Rules that keep it well defined.**

- A link is always followed, before closure, by an absolute or cross-speaker revision from the same source. A source's closing report is therefore still a value drawn from its own type table, and the truth score is untouched.
- The target of a link is not itself linked while the link holds. Chains and cycles do not occur at L4.
- The offset is drawn from those that keep the linked forecast between 0.05 and 0.95 at every moment of the link. An offset of zero ("Ravi follows Dita") always qualifies.
- A link is never withdrawn, and a relative revision never follows it directly.

### 3.3 Correction

Example: "Correction to message 0412: the figure was 45%, not 55%."

**Effect.** The stated value of message 0412 is replaced. Every standing forecast is then what it would have been if message 0412 had always read 45%. That includes the speaker's later relative revisions, any withdrawal that restores the corrected value, any cross-speaker revision that took its offset from the speaker, and any link to the speaker.

**What it demands.** An agent that kept only current values cannot apply a correction, because the value that must change may have been overwritten, restored or used by someone else. The agent must keep the statements themselves and recompute.

**Rules that keep it well defined.**

- Only a first forecast or an absolute revision can be corrected. These are the kinds with a stated value.
- A correction arrives before its event closes, so closing reports and truth answers never change after closure.
- The corrected log is the one the world draws: the path builder produces the true values as it does now. The generator then chooses the wrong value that message 0412 first shows. It chooses uniformly among the grid values for which every standing forecast between message 0412 and the correction is still a valid grid value. If none exists, the earlier values of that path are redrawn with the closing report held fixed.
- Before the correction arrives, the key for any question is computed from the log as it then stood, wrong value included.

### 3.4 Question about a past moment

Example: "What probability did Ravi give for the ferry immediately after message 0388?"

**Answer.** Ravi's standing forecast at that message in the log as it now stands. A correction received since then is applied.

**What it demands.** The agent must be able to reconstruct an earlier state. Combined with a correction, it must reconstruct an earlier state of a log that has since changed.

**How it is generated.** It needs no change to the world. The question record gains one field naming the past message.

### Worked example

One event, two sources. Values are standing forecasts after each message.

| Message | Text in outline | Dita | Ravi |
| --- | --- | --- | --- |
| 0101 | Dita forecasts 40% | 0.40 | — |
| 0102 | Ravi forecasts 60% | 0.40 | 0.60 |
| 0103 | Ravi: ten points above Dita | 0.40 | 0.50 |
| 0104 | Ravi: from now on five points below Dita | 0.40 | 0.35 |
| 0105 | Dita revises to 55% | 0.55 | 0.50 |
| 0106 | Correction to 0105: the figure was 45% | 0.45 | 0.40 |
| 0107 | Ravi revises to 70%. The link ends | 0.45 | 0.70 |

| Question | Asked after | Answer | Why |
| --- | --- | --- | --- |
| What does Ravi give now? | 0105 | 0.50 | The link moved Ravi when Dita revised |
| What does Ravi give now? | 0106 | 0.40 | The correction moved Dita, and the link moved Ravi |
| What did Ravi give immediately after 0103? | 0107 | 0.50 | A past state, untouched by the correction |
| What did Ravi give immediately after 0105? | 0107 | 0.40 | A past state of the corrected log |

A table of current values gets the first question wrong. A table with links gets the second wrong unless it can also reapply a correction. Only a stored, replayable log gets the fourth.

## 4. Showing that design changes move the score

The current pair of ledger trackers shows one design change (keeping the previous value) moving one category of question from 0 to 100. L4 extends this to a ladder. Each tracker is the one before it with one addition.

| Tracker | Addition | Expected to gain on |
| --- | --- | --- |
| Ledger with history | The existing tracker | Baseline |
| + cross-speaker lookup | Reads the target's entry when a revision refers to it | Questions decided by a cross-speaker revision |
| + links | Records dependencies between entries and updates them | Questions where a link moved the answer |
| + replay | Stores every statement and recomputes on a correction or a question about the past | Questions affected by a correction, and questions about a past moment |

Tracking questions at L4 are drawn to quotas so every row has enough questions: those that depend on a withdrawal, on the speaker's own relative revision, on a cross-speaker revision, on a link, on a correction, on a past moment, and on none of these.

A new validity condition for L4: each tracker scores higher than the one before it on its own category, with an interval that excludes zero, and within 2 points of it on the categories that came earlier.

## 5. Consequences for existing work

| Piece | Outcome |
| --- | --- |
| L1 to L3 records, keys, references, reference agents | Unchanged |
| Reference tables for L1 to L3 | Go ahead on the current wording, as Codex proposed |
| The 169-item labelling packet | Still valid. Charlie's labels are still needed. L4's new sentences get their own, smaller packet |
| Record schema | Revision 2 adds three message kinds and one question field. L1 to L3 records are regenerated under revision 2 with identical content, and every reader of records moves to revision 2 in the same change. No reader keeps a revision 1 path |
| `reference.py` replay | Extended to links, corrections and past-moment questions. It already replays from statements, so the change is an extension of one function |
| Scorer | Gains the new breakdown categories. The arithmetic does not change |
| Codex's wording pilot | Still worthwhile at L2 and L3. It is independent of this plan |

## 6. Steps

| Step | Owner | Output | Done when |
| --- | --- | --- | --- |
| X1 | Claude | World specification revision 2: exact rules for the three new message kinds and the new question field, the record schema, L4's sizes and quotas, and a hand-written L4 fixture episode with every tracking key entered by hand | Codex has recomputed every key in the fixture |
| X2 | Codex | Review of X1 | Objections answered in notes |
| X3 | Codex | Generator for L4, with counterparts | Same level and seed give identical records. Counts meet L4's minimums |
| X4 | Claude | Independent replay extended to L4 | Agreement with the generator on every tracking question of 50 seeds, in every counterpart mode |
| X5 | Codex | Sentences for the new kinds, development and held-out, and the renderer | Rendering is deterministic. Every sentence carries the fields it expresses |
| X6 | Charlie, blind Claude subagent | Labels on the new sentences and a sample of L4 messages shown with context | Labels match the records, or the sentence is fixed |
| X7 | Claude | The tracker ladder, written against the development sentences | Each tracker runs through the server |
| X8 | Codex | L4 reference tables, 30 development episodes with counterparts | Tables committed with seeds |
| **Gate S3** | Charlie | Go or revise | L4's validity conditions hold. Charlie has read one L4 episode and its scored transcript |

X1 comes first and nothing else starts until Codex has reviewed it.

## 7. Alternatives considered

| Alternative | Advantage | Why not chosen |
| --- | --- | --- |
| Accept tracking as a reliability measure | Nothing to build | Declined by Charlie |
| Hundreds of sentence patterns per kind | Defeats a pattern-matching parser | Does not defeat a language model that reads each message. Codex's synonym test and labelling estimate (4,700 items per reviewer) settled this |
| Change L3 in place | One fewer level | L3 is verified on 15,000 questions and is the baseline for the comparison this plan wants |
| Conditional forecasts ("80% if the vote passes, otherwise 30%") | The effect arrives later, when another event resolves | The standing forecast is undefined until then, and a closing report could depend on another event's outcome, which would change the truth model. Deferred until L4 has results |
| A speaker adopting a hearsay value as their own | Makes hearsay sometimes count | Needs a rule for which hearsay is meant when several exist. Deferred |
| Statements about a group ("everyone at the harbour office lowers by five") | Needs membership tracking | Adds a second kind of entity to the world for one mechanism. Deferred |
| "I go back to my first estimate" | Needs own history beyond the previous value | The past-moment question tests the same ability with no change to path building |
| Chains of links | Deeper propagation | Left as a parameter. One step is enough to tell a table from a table with dependencies |
| Corrections that may arrive after closure | More recomputation | Closing reports would change after truth questions were asked |

## 8. Risks

- **A strong agent may still score 100.** Stated in section 1. The ladder at least guarantees that three distinct design steps are each visible in the score.
- **Corrections make keys depend on when a question is asked.** The same past moment has different answers before and after a correction. The fixture in X1 must include both.
- **Choosing the wrong value for a correction can fail.** The rule redraws the path's earlier values in that case. X3 reports how often this happens.
- **More kinds mean more places for the generator and the key to disagree.** The independent replay in X4 is the check, as it was for L1 to L3.
- **Sentences for links and corrections must be unambiguous about what they refer to.** Corrections name a message number, which the protocol already prints. Links and cross-speaker revisions name the target by name at L4.

## 9. Questions for Charlie

1. **Is bookkeeping across speakers and across time the right kind of difficulty?** The four additions test dependency tracking and replay. If your group cares more about a different ability, such as resolving who is meant from context, say so before X1.
2. **Should L4 also be longer than L3?** Length multiplies the cost of every reading error. I have kept L3's sizes so the comparison is clean, and length can be raised later as a parameter.
