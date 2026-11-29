# Forecast stream: world specification

Revision 1, 2026-11-29. Written by Claude as step W1 of [the plan](../../../docs/dev_plans/forecast_stream_benchmark.md). Codex checks it by recomputing every value in [`world_examples.json`](world_examples.json).

This document fixes everything the generator, the key and the reference answers must agree on. Sections 1 and 2 are what step W3 waits for.

## 1. Record schema

An episode is one JSON object. It is evaluator-only data. No submitted agent sees it.

Every probability is a string with two decimal places, such as `"0.75"`. Identifiers are stable: a counterpart episode keeps the identifiers of its base episode for everything it shares with it.

```json
{
  "schema": 1,
  "episode_id": "opaque string",
  "level": "L3",
  "counterpart": null,
  "sources": [
    {"source_id": "s03", "name": "Ravi", "role": "the harbour master", "type": "careful"}
  ],
  "events": [
    {"event_id": "e017", "topic": "transport",
     "description": "the 9 a.m. ferry sails on time", "short_name": "the ferry",
     "state": 4, "outcome": true,
     "participants": ["s03", "s07"],
     "closing_reports": {"s03": "0.75", "s07": "0.30"}}
  ],
  "messages": [],
  "questions": []
}
```

`state` is 1 to 5. `level` is `L1`, `L2`, `L3` or `fixture`. The level `fixture` marks a hand-written episode: it uses the three-type list and is exempt from the sizes and minimum counts of section 2. `counterpart` is null for a base episode. Otherwise it is `{"kind": "reworded" | "padded" | "altered", "base_episode_id": "...", "changed_statement_id": "st0031", "changed": true}`, where the last two fields appear only for `altered` and `changed` is false when the redrawn value equals the original.

### Messages

Every message has `message_id`, `index` (its position in the log, from 1) and `kind`. A padded counterpart gives its added messages identifiers that begin with `p`, and `index` is renumbered.

| `kind` | Further fields |
| --- | --- |
| `forecast` | `statement_id`, `source_id`, `event_id`, `value` |
| `absolute_revision` | `statement_id`, `source_id`, `event_id`, `value` |
| `relative_revision` | `statement_id`, `source_id`, `event_id`, `value`, `operation` |
| `withdrawal` | `statement_id`, `source_id`, `event_id`, `value`, `withdraws` |
| `hearsay` | `reporter_id`, `subject_id`, `event_id`, `value`, `quoted_statement_id`, `current_at_time` |
| `unrelated` | `speaker_id` (may be null), `contains_number` |
| `closure` | `event_id` |
| `resolution` | `event_id`, `outcome` |

In the four statement kinds, `value` is the source's standing forecast after the statement. `operation` is one of `{"op": "raise_points", "points": 10}`, `{"op": "lower_points", "points": 10}`, `{"op": "halve"}`, `{"op": "double"}`. `withdraws` is the `statement_id` of the revision being taken back. In hearsay, `quoted_statement_id` is the subject's statement that set the quoted value, and `current_at_time` says whether that value was the subject's standing forecast when the hearsay was spoken.

### Questions

A question is not a message. `after_message_index` places it: the server sends it after the message with that index.

| `kind` | Fields |
| --- | --- |
| `tracking` | `question_id`, `after_message_index`, `source_id`, `event_id`, `deciding_statement_id`, `depends_on_withdrawal`, `key` |
| `truth` | `question_id`, `after_message_index`, `event_id` |

The generator does not store truth answers. The reference code computes them from the records.

### What the renderer must add

For each message the renderer (step W4) records which frame it used, the number format, and how it referred to the speaker (`name`, `role` or `pronoun`) and to the event (`full` or `short`). The score breakdown reads these.

## 2. Levels

### Sizes

Each row gives a quantity and how it is drawn. "Uniform over" a list with repeats means the repeated value is proportionally more likely.

| Quantity | L1 | L2 | L3 |
| --- | --- | --- | --- |
| Sources | 3 | 6 | 10 |
| Type list | careful, contrary, uninformative | same | all five |
| Events | 6 | 20 | 60 |
| Sources on an event, uniform over | 1, 2, 2, 3 | 1, 2, 2, 3 | 1, 2, 2, 2, 3, 3, 3, 4 |
| Statements by one source on one event, uniform over | 1, 2 | 1, 2, 3, 3 | 1, 2, 2, 2, 3, 3, 3, 4 |
| Kind of a statement after the first, when a withdrawal is allowed | absolute | absolute 1/2, withdrawal 1/2 | absolute 1/3, relative 1/3, withdrawal 1/3 |
| Kind of a statement after the first, when a withdrawal is not allowed | absolute | absolute | absolute 1/2, relative 1/2 |
| Events open at once, at most | 2 | 4 | 8 |
| Messages between an event's closure and its resolution, uniform over | 0 to 4 | 0 to 12 | 0 to 30 |
| Hearsay share of messages | 0 | 5% | 10% |
| Hearsay that quotes an earlier value when one exists | — | never | half |
| Unrelated share of messages | 10% | 25% | 30% |
| Unrelated messages that contain a number | none | half | half |
| Tracking questions | 6 | 20 | 60 |
| Truth questions | 6 | 20 | 60 |
| Expected messages, about | 33 | 186 | 825 |

The participants of an event are a uniformly random subset of the sources. Every event closes and resolves inside the episode.

The plan's table gave L2 a mean of 2 statements per source per event. That produced about 2.5 withdrawals in an episode. This specification raises it to 2.25 and makes half of the eligible statements withdrawals, which gives about 10.

### Minimum counts

A generated structure that misses any minimum is discarded and redrawn with the next value of the structure seed.

| Minimum per episode | L1 | L2 | L3 |
| --- | --- | --- | --- |
| Events with two or more sources | 4 | 13 | 45 |
| Withdrawals | — | 5 | 18 |
| Relative revisions | — | — | 60 |

### Two random streams

The generator draws from two separate seeded streams.

- The **structure stream** decides everything that has no dependence on the hidden world: participants, the number and kind of each source's statements, the position of every message, which hearsay quotes an earlier value, the unrelated messages and the question schedule.
- The **world stream** decides source types, event states, closing reports, outcomes and the values along each statement path.

The separation is the mechanism that keeps the question schedule and the message layout free of information about a hidden state or an outcome. It also lets an altered counterpart redraw one closing report while the structure stays fixed.

## 3. The hidden world

### Symbols

| Symbol | Meaning |
| --- | --- |
| w | The hidden state of an event, 1 to 5, each with probability 1/5 |
| θ_w | The probability that the event happens in state w: 0.1, 0.3, 0.5, 0.7, 0.9 |
| r | A closing report, one of the 19 grid values 0.05, 0.10, …, 0.95 |
| t | A source type, one of five tables |
| P(r \| w, t) | The probability that a source of type t closes on report r when the state is w |
| τ | An assignment of one type to every source in the episode |
| S_e | The set of sources that forecast event e |

### Type tables

Each type has a peak report for each state. A source reports near its peak nine times in ten and reports anything at all otherwise.

| Type | Peak in state 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| Careful | 0.10 | 0.30 | 0.50 | 0.70 | 0.90 |
| Overconfident | 0.05 | 0.20 | 0.50 | 0.80 | 0.95 |
| Hedger | 0.30 | 0.40 | 0.50 | 0.60 | 0.70 |
| Contrary | 0.90 | 0.70 | 0.50 | 0.30 | 0.10 |

Construction of one row, for a peak p:

1. Put weights 1, 2, 4, 2, 1 on p − 0.10, p − 0.05, p, p + 0.05, p + 0.10.
2. A weight that falls below 0.05 is added to 0.05. A weight that falls above 0.95 is added to 0.95.
3. Each grid value's probability is (19 × its weight + 1) / 209.

The weights sum to 10, so the row sums to (190 + 19) / 209 = 1. The term + 1 gives every report a probability of at least 1/209 under every one of these four types. Without it, some reports would be impossible for some types, a single report could rule a type out with certainty, and an altered report could have no valid answer.

Example: careful in state 1 has peak 0.10. The weights are 3 on 0.05 (1 moved from 0.00, plus 2), 4 on 0.10, 2 on 0.15 and 1 on 0.20. The row in units of 1/209 is 58, 77, 39, 20, then 1 for each of the other fifteen values.

The **uninformative** type gives every report probability 1/19 in every state.

All four constructed tables are printed in `world_examples.json` in units of 1/209.

### Assigning types

Each source's type is drawn independently and uniformly from the level's type list, on the world stream.

### Generating one event

1. Draw w uniformly.
2. For each participant s with type t_s, draw the closing report r_s from P(· | w, t_s).
3. Build each participant's statement path so that it ends at r_s (next section).
4. Draw the outcome: the event happens with probability θ_w.

## 4. Statements

### Rules of meaning

A source's **standing forecast** on an event is defined after each of its statements on that event.

| Kind | Standing forecast afterwards |
| --- | --- |
| Forecast | The stated value. It is always the source's first statement on the event |
| Absolute revision | The stated value, which differs from the previous standing forecast |
| Relative revision | The previous standing forecast with the operation applied |
| Withdrawal | The standing forecast from before the revision it takes back |

A withdrawal is allowed only when the source's immediately preceding statement on the same event is an absolute or relative revision. It takes back that revision. Two withdrawals never follow each other, and a first forecast is never withdrawn. Under this rule the phrase "takes back his last change" has one reading.

Every standing forecast is a grid value. The relative operations are:

| Operation | Allowed when |
| --- | --- |
| Raise by 5, 10, 15 or 20 points | The result is at most 0.95 |
| Lower by 5, 10, 15 or 20 points | The result is at least 0.05 |
| Halve | The result is a grid value (the previous value is 0.10, 0.20, …, 0.90) |
| Double | The result is at most 0.90 (the previous value is at most 0.45) |

Closure freezes every standing forecast on the event. A source's standing forecast at closure is its closing report.

### Building a path that ends at the closing report

The structure stream has already fixed the kinds k_1, …, k_m of the source's m statements, with k_1 a forecast. The world stream now fills the standing forecasts v_1, …, v_m, working backwards from v_m = r.

Start at position i = m and repeat until i = 1:

- **k_i is a withdrawal.** Then v_{i−2} = v_i, because the withdrawal restores the value from before the revision at i − 1. Draw v_{i−1}, the value that revision briefly set, as a *successor* of v_{i−2} under the kind k_{i−1}. Continue from i − 2.
- **k_i is an absolute or relative revision.** Draw v_{i−1} as a *predecessor* of v_i under the kind k_i. Continue from i − 1.

Predecessors and successors:

| Kind | Predecessor of v | Successor of u |
| --- | --- | --- |
| Absolute | Uniform over grid values u with u ≠ v and \|u − v\| ≤ 0.30 | Uniform over grid values v with v ≠ u and \|u − v\| ≤ 0.30 |
| Relative | Uniform over all pairs (operation, u) such that the operation is allowed on u and gives v | Uniform over all pairs (operation, v) such that the operation is allowed on u and gives v |

For a relative revision the drawn pair also fixes the `operation` field.

Every draw uses only the closing report, the kinds and values already drawn. None uses the state or the type. Given the closing report, the earlier values on a path therefore carry no information about the state or the type.

Example: kinds forecast, absolute, withdrawal, relative, with r = 0.20. Position 4 is relative: the pairs that give 0.20 are raise 5 from 0.15, raise 10 from 0.10, raise 15 from 0.05, lower 5, 10, 15, 20 from 0.25, 0.30, 0.35, 0.40, halve from 0.40 and double from 0.10, nine pairs in all. Suppose "halve from 0.40" is drawn, so v_3 = 0.40. Position 3 is a withdrawal, so v_1 = 0.40, and v_2 is a successor of 0.40 under an absolute revision, say 0.60. The path is 0.40, 0.60, 0.40, 0.20.

### Hearsay

A hearsay message has a reporter, a subject and an event. The subject has a standing forecast on the event when the hearsay is spoken, and the event has not resolved. The reporter is any other source. The quoted value is the subject's standing forecast at that moment, except that at L3 half of the hearsay messages quote an earlier standing forecast of the subject on the same event when a different one exists. Hearsay changes no standing forecast.

### Unrelated messages

An unrelated message changes nothing. It never states a probability, a percentage, odds or a chance. When `contains_number` is true it contains a number of some other kind, such as a count or a time.

## 5. Order of the log

The generator may use any seeded procedure that satisfies these rules.

1. An event is open from its first forecast until its closure. The number of open events never exceeds the level's limit.
2. A source's statements on one event appear in path order, all before the closure.
3. The resolution follows the closure after a number of messages drawn from the level's range.
4. Hearsay about a source and an event appears after that source's first forecast on the event and before the event's resolution.
5. Positions are drawn on the structure stream.

## 6. Questions

### Truth questions

Each event has exactly one truth question. Its position is uniform over the positions from the event's closure to the message before its resolution.

### Tracking questions

A tracking question names a source and an event and asks for the source's standing forecast. Its **deciding statement** is the source's latest statement on that event before the question. Each tracking question has a different deciding statement.

`depends_on_withdrawal` is found by walking back from the deciding statement through that source's statements on the event: a withdrawal gives true, a relative revision moves to the statement before it, and a forecast or absolute revision gives false. The flag is true exactly when the answer cannot be computed without restoring a withdrawn value. A relative revision applied to a restored value depends on the withdrawal. A later absolute revision ends the dependence.

The tracking questions of an episode are drawn to fill these quotas:

| Deciding statements | L1 | L2 | L3 |
| --- | --- | --- | --- |
| `depends_on_withdrawal` is true | 0 | 5 | 15 |
| Relative revision, flag false | 0 | 0 | 15 |
| Any other | 6 | 15 | 30 |

Within a quota the deciding statement is uniform over the eligible statements. The question's position is uniform over the positions from the deciding statement to the message before the earlier of the source's next statement on that event and the event's resolution.

The **tracking key** is the standing forecast after the deciding statement.

## 7. Reference answers to truth questions

### Full oracle

The full oracle knows every source's type. It weighs each state by how probable the closing reports are in that state, then averages the event probabilities.

For a truth question on event e, with closing reports r_s and true types t_s for s in S_e:

q_full = [ Σ_w θ_w × Π_{s ∈ S_e} P(r_s | w, t_s) ] / [ Σ_w Π_{s ∈ S_e} P(r_s | w, t_s) ]

The prior 1/5 on each state cancels.

### Closed-event learner

The closed-event learner knows the tables, the type list and the assignment rule. It does not know which source has which type. It holds one belief over the whole assignment τ and updates it from every closed event.

For a closed event c, define its evidence under an assignment τ:

F_c(τ) = Σ_w (1/5) × O_c(w) × Π_{s ∈ S_c} P(r_s | w, τ_s)

where O_c(w) is θ_w if c has resolved and happened, 1 − θ_w if c has resolved and did not happen, and 1 if c has not resolved.

For a truth question on event e, let C be the set of all events other than e that have closed before the question. Define the weight of an assignment as W(τ) = Π_{c ∈ C} F_c(τ). The uniform prior over assignments cancels. Then

q_learn = [ Σ_τ W(τ) × Σ_w θ_w × Π_{s ∈ S_e} P(r_s | w, τ_s) ] / [ Σ_τ W(τ) × Σ_w Π_{s ∈ S_e} P(r_s | w, τ_s) ]

F_c is computed from the event's current status each time. An implementation that multiplies in a factor at closure and another at resolution must remove the first, or it counts the reports twice. Examples `L-with-unresolved` and `L-after-resolution` test this.

**What the closed-event learner leaves out.** It ignores standing forecasts on events that are still open. Those carry some evidence about source types, because a source's current value is related to its eventual closing report. A submitted agent may use that evidence. The gap between the closed-event learner and the full oracle therefore has two parts: the cost of not knowing the types, and the evidence this reference chooses not to use. Score reports use the name "closed-event learner" for this reason.

### Worked examples

All values are in `world_examples.json` as exact fractions.

| Example | Situation | Answer |
| --- | --- | --- |
| `F-careful` | One careful source reports 0.70 | 0.687654 |
| `F-overconfident` | One overconfident source reports 0.70 | 0.658333 |
| `F-hedger` | One hedger reports 0.70 | 0.842 |
| `F-contrary` | One contrary source reports 0.70 | 0.312346 |
| `F-uninformative` | One uninformative source reports 0.70 | 0.5 |
| `F-careful-contrary` | Careful reports 0.70, contrary reports 0.30 | 0.699831 |
| `F-careful-careful-disagree` | Two careful sources report 0.70 and 0.30 | 0.5 |
| `L-empty` | No closed events, one report of 0.70, L1 type list | 0.5 |
| `L-one-resolved` | a said 0.70 and b said 0.30 on an event that happened. They now say the same again | 0.579012 |
| `L-with-unresolved` | Two resolved events and one closed, unresolved event | 0.657607 |
| `L-after-resolution` | The same after the third event resolves as not happening | 0.520477 |
| Shared-event check | Codex's two-state example | 17/25 |

`L-empty` shows why records matter at L1 and L2: with careful, contrary and uninformative equally likely, a single report from an unknown source leaves the answer at exactly 0.5.

Some learner examples also give a comparison value under the name `per_source_calculation_for_comparison`. It takes each source's type probabilities from the joint belief and then multiplies them as if the sources were independent when predicting. `L-one-resolved` gives 0.626713 that way against the correct 0.579012. A third calculation, which learns each source from its own record alone and never forms the joint belief, gives 0.618156 on that example (Codex's figure). Both are wrong, and neither is used by any reference agent.

## 8. Measurements on this specification

I simulated 30 episodes per level with a simplified ordering of closures and resolutions. These numbers show whether the design behaves as intended. They are not the reference tables of step W9.

Truth skill is 100 × (1 − loss / loss of always answering 0.5), with loss the summed squared distance from the full oracle.

| Level | Truth questions | Closed-event learner | Joint belief, then sources multiplied as independent | Copy the forecast |
| --- | --- | --- | --- | --- |
| L1 | 180 | 30.6 | 30.5 | −58.1 |
| L2 | 600 | 43.9 | 43.0 | −89.3 |
| L3 | 1,800 | 89.5 | 89.5 | 11.1 |

Closed-event learner by the shortest resolved record among the event's sources:

| Resolved events in the record | L1 | L2 | L3 |
| --- | --- | --- | --- |
| 0 | 3.6 | 19.4 | 58.8 |
| 1 to 2 | 55.1 | 44.7 | 88.0 |
| 3 to 5 | 58.2 | 65.6 | 95.6 |
| 6 to 10 | — | 70.5 | 98.8 |
| 11 or more | — | — | 99.3 |

Findings:

1. **Records matter.** Skill rises steeply with record length at every level, and copying the forecast is far below the learner. This was the failure of the first truth specification, and it does not recur.
2. **At L3 the learner reaches 99 once records are long.** With ten sources and 60 events the types become nearly certain. A reader who knows the tables is then almost the full oracle. The agent does not know the tables, so this is not yet evidence that L3 is too easy, but it is the first number to look at when the group's agents are run. The parameters that lower it are fewer events per source and reliability that changes, which is planned for L5.
3. **Treating the sources as independent at prediction time changes little on average.** The joint calculation is correct and the independent one is not, and single questions differ by several points as the examples show. Over a level the difference is under one point of skill.
4. **Cost.** The direct joint calculation at L3 holds 5^10 = 9,765,625 weights. With numpy it takes about 3 seconds per episode on this machine. In plain Python it would take hours. L1 and L2 have 27 and 729 assignments and need no library.

**Consequence for dependencies.** The suite so far uses only the standard library. The closed-event learner at L3 needs numpy. Charlie approved numpy for L1 to L3 on 2026-11-29. It is a dependency of the reference code only. The server, the scorer and the text-only agents stay on the standard library. The method for L4 and L5, where the number of assignments is too large for any array, is decided in their own plan.

## 9. Draft briefing for the agent

Charlie owns this text. This draft is for editing.

> You will read a log of messages one at a time. In it, people give probabilities for future events. They may change a forecast, change it relative to its current value, or take back their last change. Some messages only repeat what another person is supposed to have said, and some have nothing to do with any forecast. A message will say when forecasting on an event has closed, and a later message will say whether the event happened.
>
> From time to time you will be asked a question. Answer on one line with the question's identifier and one number from 0 to 1, for example `q-0007 0.75`. Nothing else on the line.
>
> There are two kinds of question. One asks what probability a named person currently gives for an event. Only that person's own statements count. The other asks how likely an event is to happen. For that, be aware that the people in the log are not equally reliable. A person's reliability stays the same throughout the log. Some are well calibrated, some overstate, some understate, some are usually wrong, and some carry no information. You are not told who is which. Earlier events and their outcomes are your evidence.
>
> Every question counts. A question left unanswered is scored as the worst possible answer.

## 10. Decisions made here that the plan left open

| Decision | Reason |
| --- | --- |
| Every report has probability at least 1/209 under every type | Described under the type tables |
| Overconfident peaks are 0.05, 0.20, 0.50, 0.80, 0.95 | Peaks at 0.15 and 0.85 left the reports from 0.30 to 0.35 and 0.65 to 0.70 reachable only through the 1/209 term |
| Every standing forecast is a grid value, and halving and doubling are allowed only where they stay on the grid | The closing report must be a grid value, and one rule for all statements is simpler than a second rule for the last one |
| A withdrawal follows a revision directly and is never itself withdrawn | A second "takes back his last change" could be read as undoing the first withdrawal |
| One truth question per event, and as many tracking questions as events | Matches the plan's question counts of 12, 40 and 120 |
| Structure and world are drawn on separate streams | Described in section 2 |
