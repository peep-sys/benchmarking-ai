# Truth task specification (step T1)

Owner: Claude. Reviewer: Codex. Status: revision 2, awaiting Codex's recomputation.

Revision 2 (2026-11-29) replaces the bold source type with a contrary type and lengthens the long histories from 12 to 24. Under revision 1 the displayed history changed the reference answer by a median of 0.2 points (history of 4) and 2.7 points (history of 12) on the 60 generated events, so a method that ignored the history could not be told from one that used it. Codex agreed to the change in `docs/dev_plans/semantic_strength_notes/codex_E7_T3_response.md`. Examples V1 to V6 are unchanged. V7 and every track-record example are new.

Machine-readable versions of every worked example are in [worked_examples/examples.json](worked_examples/examples.json), with exact fractions.

## 1. What the task asks

A source makes a forecast about an event. The reader also knows something about how that source's past forecasts turned out. The reader must say how likely the event is.

A reader who repeats the source's number is trusting the source completely. A reader who ignores the source is trusting it not at all. With one source, the correct answer depends on the source's record and usually falls between those two. With two sources that agree, it can move further from the prior than either source alone would justify. The task measures whether a method lands in the right place.

The task has two conditions.

- **Verification condition.** The reader is told exactly how each source behaves. The answer follows from one application of Bayes' rule, and every case can be checked by hand. This condition tests the pipeline and separates misreading a report from miscombining evidence.
- **Track-record condition.** The reader is told the possible kinds of source and sees a list of this source's past forecasts with their outcomes. The reader must first judge which kind of source this is and then weigh its current forecast accordingly. Methods are compared in this condition.

## 2. The simulated world

Each event is generated in four steps.

1. A hidden state is drawn. The state fixes the event's true probability.
2. Each source, without seeing the outcome, issues a report. The report is a stated probability chosen from a fixed list. How likely each report is depends on the hidden state and on the kind of source.
3. The report is written into a sentence, for example "Dana gives it four chances in five."
4. The outcome is drawn from the event's true probability.

Symbols:

| Symbol | Meaning |
| --- | --- |
| w | The hidden state of one event. In the pilot, one of `low`, `mid`, `high` |
| θ_w | The probability that the event happens when the hidden state is w. In the pilot: 1/5, 1/2, 4/5 |
| P(w) | The prior probability of state w. In the pilot: 1/3 each |
| r | A report: the probability a source states for the event. In the pilot, one of 1/5, 1/2, 4/5 |
| t | A source type: a table giving the probability of each report in each hidden state |
| P(r \| w, t) | The entry of type t's table for report r in state w |
| P(t) | The prior probability that a source is of type t. In the pilot: 1/3 each |
| H | The displayed history of one source: a list of pairs (past report, whether that past event happened) |
| o | Whether an event happened: yes or no |
| q* | The reference answer: the probability that the current event happens given everything the reader is shown |

### Source types in the pilot

Each cell is the probability that a source of that type states the column's report when the hidden state is the row's.

**Careful.** Usually states the event's true probability.

| State | says 1/5 | says 1/2 | says 4/5 |
| --- | --- | --- | --- |
| low (θ = 1/5) | 8/10 | 1/10 | 1/10 |
| mid (θ = 1/2) | 1/10 | 8/10 | 1/10 |
| high (θ = 4/5) | 1/10 | 1/10 | 8/10 |

**Contrary.** Usually states the opposite extreme. Its table is careful's with the low and high rows exchanged.

| State | says 1/5 | says 1/2 | says 4/5 |
| --- | --- | --- | --- |
| low | 1/10 | 1/10 | 8/10 |
| mid | 1/10 | 8/10 | 1/10 |
| high | 8/10 | 1/10 | 1/10 |

**Uninformative.** States each report with probability 1/3 in every state.

### What the reader is shown

Verification condition: the states with θ_w and P(w); for each source, its table; the statement that sources report independently of each other once the hidden state is fixed; the sentence or sentences containing the current reports.

Track-record condition: the states with θ_w and P(w); the three type tables and P(t); the statement that each source has one fixed type, that different sources' types are drawn independently, and that sources report independently once the hidden state and their types are fixed; for each source, its history H; the sentences containing the current reports.

Every method receives the same text. No method has tool access in the pilot, because a model that can run code could compute q* by enumeration and the comparison would measure tool use.

## 3. The reference answer

### Verification condition

The reader knows each source's table. Each report makes some states more likely than others. Multiply the prior weight of each state by the probability of every observed report in that state, rescale the weights to sum to 1, and average θ_w under those weights.

With sources j = 1…J and reports r_j:

- weight of state w: P(w) · Π_j P(r_j | w, t_j), where t_j is source j's known table
- q* = Σ_w θ_w · weight(w) / Σ_w weight(w)

### Track-record condition

The reader does not know the source's type, so there are two steps.

**Step 1: weigh the types by the history.** For one past forecast, the reader sees the report and the outcome but not that event's hidden state. The probability of seeing that pair from a type-t source sums over the three possible states:

P(r, o | t) = Σ_w P(w) · P(r | w, t) · (θ_w if o is yes, 1 − θ_w if o is no)

There are six such numbers per type, one for each combination of report and outcome. For the pilot's types, in units of 1/300:

| Type | (1/5, yes) | (1/5, no) | (1/2, yes) | (1/2, no) | (4/5, yes) | (4/5, no) |
| --- | --- | --- | --- | --- | --- | --- |
| Careful | 29 | 71 | 50 | 50 | 71 | 29 |
| Contrary | 71 | 29 | 50 | 50 | 29 | 71 |
| Uninformative | 50 | 50 | 50 | 50 | 50 | 50 |

Three properties of this table drive every answer. A report of 1/2 has the same entries under every type, so it says nothing about the type. An extreme report that matched the outcome, (4/5, yes) or (1/5, no), has entry 71 under careful and 29 under contrary. An extreme report that did not match has the reverse. A history is therefore summarised by two counts: extreme reports that matched and extreme reports that did not.

The weight of type t after the history is P(t) times the product of the table entries for the pairs in H. Rescaling the three weights to sum to 1 gives P(t | H).

**Step 2: weigh the states by the current report.** The source's effective table is the average of the type tables under P(t | H):

m(r | w) = Σ_t P(t | H) · P(r | w, t)

The reference answer is then computed as in the verification condition with m in place of the known table:

- weight of state w: P(w) · Π_j m_j(r_j | w)
- q* = Σ_w θ_w · weight(w) / Σ_w weight(w)

Using a separate m_j per source is exact only when no past event appears in two sources' histories. The pilot generates each source's history from its own past events. If a later version lets two sources share a past event, that event's contribution becomes Σ_w P(w) · (θ_w or 1 − θ_w) · Π_j P(r_j | w, t_j), the types of the two sources are no longer independent given the histories, and step 1 must enumerate pairs of types.

## 4. Worked examples

### Verification condition

V1 to V5 use Codex's two-state world: states with θ = 1/5 and 4/5, prior 1/2 each. Source A says "four chances in five" with probability 1/4 in the low state and 3/4 in the high state. Source B does so with probability 1/3 and 2/3. Source C does so with probability 1/2 in both.

| ID | Reports | Weight of low : high | q* |
| --- | --- | --- | --- |
| V1 | A says 4/5, B says 1/5 | (1/4)(2/3) : (3/4)(1/3) = 2 : 3 | 0.56 |
| V2 | A says 1/5, B says 4/5 | (3/4)(1/3) : (1/4)(2/3) = 3 : 2 | 0.44 |
| V3 | V1 plus C says 4/5 | both weights multiplied by 1/2, still 2 : 3 | 0.56 |
| V4 | A says 4/5 | 1 : 3 | 0.65 |
| V5 | B says 4/5 | 1 : 2 | 0.60 |

V6 and V7 use the three-state world with a source of known type saying 4/5. The answer is the (4/5, yes) entry divided by the sum of the two 4/5 entries in the table above: 0.71 for careful and 0.29 for contrary. Neither equals the stated 0.80.

### Track-record condition, one source

Every type states each report with total probability 1/3 across the three states. The current report therefore does not change the type weights, and the answer for a current report of 4/5 is

q* = 0.71 · P(careful | H) + 0.29 · P(contrary | H) + 0.50 · P(uninformative | H).

For a current report of 1/5 exchange 0.71 and 0.29. For a current report of 1/2 the answer is 0.50 whatever the history.

**R0.** No history, current report 4/5. The three types are equally likely, so q* = (0.71 + 0.29 + 0.50)/3 = **0.50**. With no record, the stated 0.80 carries no information.

**R1.** History: (4/5, yes), (4/5, no), (1/5, no), (1/2, yes). Current report: 4/5. Two extreme reports matched and one did not.

- Careful weight: 71 · 29 · 71 · 50 = 7,309,450.
- Contrary weight: 29 · 71 · 29 · 50 = 2,985,550.
- Uninformative weight: 50⁴ = 6,250,000.
- P(t | H): careful 0.441792, contrary 0.180450, uninformative 0.377758.
- **q* = 0.441792 · 0.71 + 0.180450 · 0.29 + 0.377758 · 0.50 = 0.554882.**

**R2.** History: (4/5, yes), (4/5, yes), (1/5, no). Current report: 4/5. All three extreme reports matched.

- Weights: careful 71³ = 357,911; contrary 29³ = 24,389; uninformative 50³ = 125,000.
- P(t | H): careful 0.705521, contrary 0.048076, uninformative 0.246403.
- **q* = 0.638064.**

**R5.** R2's history, current report 1/2. **q* = 0.50.** A method that moves away from 0.50 here is reacting to the history when the current report gives it nothing to weigh.

**R6.** A history of 24: nine (4/5, yes), eight (1/5, no), two (4/5, no), one (1/5, yes), two (1/2, yes), two (1/2, no). Seventeen extreme reports matched and three did not. Current report: 4/5.

- The careful weight exceeds the contrary weight by a factor of (71/29)¹⁴, about 280,000.
- P(t | H): careful 0.986961, contrary 0.000004, uninformative 0.013035.
- **q* = 0.707261**, close to the known-careful answer of 0.71.

### Track-record condition, two sources

Source X history: (4/5, yes), (1/5, no), (1/2, yes), (4/5, yes). Three extreme reports matched. P(careful | H) = 0.705521, P(contrary | H) = 0.048076, P(uninformative | H) = 0.246403.

Source Y history: (4/5, no), (1/5, yes), (1/2, no), (1/5, yes). Three extreme reports did not match. P(careful | H) = 0.048076, P(contrary | H) = 0.705521, P(uninformative | H) = 0.246403.

| ID | Reports | q* |
| --- | --- | --- |
| R3 | X says 4/5, Y says 1/5 | 0.739532 |
| R4 | X says 1/5, Y says 4/5 | 0.260468 |

In R3 the two stated numbers disagree and the two sources agree. X is probably careful and says the event is likely. Y is probably contrary and says it is unlikely, which from a contrary source also points to likely. Each source alone gives 0.638064. Together they give 0.739532, further from the prior than either alone.

Hand check of R3. X's effective probability of saying 4/5 is 0.191147 in the low state, 0.157494 in mid and 0.651359 in high. Y's effective probability of saying 1/5 has the same three values. The state weights are the squares: 0.036537, 0.024804, 0.424269. Then q* = (0.2 · 0.036537 + 0.5 · 0.024804 + 0.8 · 0.424269) / 0.485610 = 0.739532.

## 5. Methods and comparison calculations

Methods under test, each given the same prompt text:

- **Single pass**: one call, one question wording.
- **Repeated probes**: the same five-draw scheme as the extraction task, giving a same-wording median and a varied-wording median.
- **Provenance-aware weighting**: one call per source extracts the report from its sentence. Code then computes section 3's reference calculation on the extracted reports.

Comparison calculations, computed in code on every event with no model call:

| Calculation | Definition | Value on R3 |
| --- | --- | --- |
| Copy the stated forecast | The source's report r, per source | X: 0.80, Y: 0.20 |
| Single-source reference | q* computed from one source alone | X: 0.638064, Y: 0.638064 |
| Equal-weight average | Mean of the single-source references | 0.638064 |
| Log-odds pooling | Add the log-odds of the single-source references and subtract (J − 1) times the log-odds of the prior event probability, then convert back | 0.756565 |
| Reference | Section 3 | 0.739532 |

Log-odds pooling treats the sources as independent given the outcome. In this world they are independent given the hidden state, so pooling is close to the reference and not equal to it. On R3 it overshoots by 1.7 points. The equal-weight average misses the corroboration entirely and is 10 points low.

Because the provenance-aware method runs the exact calculation, its error on the true reports is zero by construction, and its measured error is entirely the effect of extraction mistakes. Running it on the generator's true reports therefore serves as a test that the code path reproduces q*. Log-odds pooling is the comparison that shows what an approximate combining rule costs. Codex agreed in its T2 review to keep the exact calculation as the method and report pooling as a separate control. An extracted report that is not one of the three allowed values, or that has zero probability under every type, makes the method's answer unavailable for that event, and the event counts against its coverage.

## 6. Scoring

For a method's answer q on one event:

- **Reference error**: |q − q*|, in percentage points. The main measure, since it does not depend on the sampled outcome.
- **Source-swap response**: on a matched pair such as R3 and R4, the method's change in q beside the reference's change in q*.
- **Brier score**: the mean over events of (q − 1)² when the event happened and q² when it did not, shown beside the reference's own Brier score. Reported as a result. Sixty outcomes are too few to rank methods by it.
- **Coverage and cost**, as in the extraction task.

## 7. Pilot composition

Sixty events, generated from recorded seeds:

| Block | Events | Content |
| --- | --- | --- |
| Verification, one source | 6 | Three-state world, type stated, two of each type |
| Verification, two sources | 6 | Three matched swap pairs |
| Track record, one source, history of 4 | 18 | Type drawn from P(t) |
| Track record, one source, history of 24 | 18 | Type drawn from P(t) |
| Track record, two sources | 12 | Six matched swap pairs, histories of 24 |

Each report value is written in several surface forms across events: a percentage, a fraction ("four chances in five"), odds ("four to one on"), and the complement stated about the event not happening. The templates are Codex's. Step T4 checks one passage from each template.

Reports come from a fixed list of three values, so no rounding occurs. If a later version draws reports from a continuous distribution and prints a rounded value, the probability of a printed value must be the probability of its rounding interval, with the interval boundaries defined once and used by both the generator and the reference calculation.

For matched pairs, the two members share histories and exchange current reports. Each member's outcome is drawn from that member's own reference probability, as Codex's T2 review specifies, and the pair identifier is recorded.

Expected effect of the history, from a simulation of 4,000 single-source events per length: the reference differs from the no-history answer of 0.50 by a median of 5.5 points at length 4, and at length 24 by 12 points for careful and contrary sources and 3 points for uninformative ones. Codex's exact enumeration gives 5.49, 12.17 and 2.99.

## 8. Checks for Codex

Codex should confirm or correct each of these independently of this document's arithmetic.

1. The eighteen entries of the report-and-outcome table in section 3.
2. Every q* in section 4, from `examples.json` inputs.
3. V3 equals V1.
4. R4 equals 1 − R3. Exchange low with high, 1/5 with 4/5, and yes with no. Careful and uninformative map to themselves and so does contrary, and every entry of the report-and-outcome table maps to an equal entry, so each source's type weights are unchanged. The current reports in R4 are the exchanged reports of R3, so the state weights are exchanged and the answer becomes 1 − q*.
5. R0 and R5 equal 1/2 exactly.
6. R3x equals R3y. X's history has three matching extreme reports and X says 4/5. Y's has three non-matching ones and Y says 1/5.
7. The comparison values on R3.

## 9. Points I am unsure about

- **No type can be ruled out by one report.** Revision 1's bold type had zero entries, which made some hand checks shorter. Revision 2 has none, so the type weights are never exactly zero.
- **Uninformative sources at length 24.** Their reference moves by a median of 3 points from 0.50, because the correct conclusion about them is that their report should be ignored. A method that answers 0.50 for these is right. The informative types carry the test of whether the history was used.
- **A simple rule gets close.** Count matching and non-matching extreme reports, decide the type by majority, and answer 0.71, 0.29 or 0.50. Development events should show how far this rule is from the reference. If it is within a point or two, the task measures whether a model finds that rule, which is still a real test of using provenance and is a weaker test of probabilistic reasoning.
- **Prompt length.** The track-record prompt carries three tables, two priors, the independence statements and up to 48 past forecasts. A model's errors may come from the length of the prompt as much as from its handling of reliability. A shorter world with two types is the fallback design if development events show this.
- **Overlap with experiment #1.** The verification condition is the kind of calculation experiment #1 tests. Charlie has not yet ruled on that boundary (open decision P6 in the execution plan), and the truth pilot run waits on that ruling.
