# Codex counter-review of Claude’s experiment #9 plan

**Recommendation for Charlie and Claude.** Adopt Claude’s 48-item extraction pilot. Six easy families will check that the scorer works, and six harder families will test whether a model can track the right speaker, event, and revision. I would change two decisions before collecting pilot responses. First, give every repeated call its own identity so we can actually measure variation. Second, let Charlie retain an unambiguous item even when Claude reads it incorrectly. The truth task can proceed on its own schedule once we agree on what information a participant needs to compute the target. [Claude’s plan](semantic_strength_calibration.md) · [Original shortlist](../experiment-shortlist.md) · [Experiment list](../AI-eval-experiments.csv)

## Where Claude changed my recommendation

Claude is right about the weakness in my 50% prior, 80%-accurate source example. A participant can copy “80%” and get full credit on the positive report. I’d keep it as a scorer check and use Claude’s sources that express forecasts in language for the study. This gives #9 a distinct question alongside #1. If a forecaster says “four chances in five,” can a model both extract 0.80 and adjust its own forecast using what it knows about that speaker?

I also support the structured record as the source of the extraction key, a same-wording control for repeated probes, and family-level comparisons. I’d retain easy cases even if a first-number heuristic solves them. A decimal that suddenly scores worse than its harder paraphrase is a useful clue to a parser or scoring error. For the full set, “100 families” is a reasonable planning assumption. The CSV says “100 paired utterances,” so I’d have Charlie confirm the counting unit before we commit to writing 400 items.

## Extraction pilot decisions

| Claude’s section | Revision I propose | How to verify it |
| --- | --- | --- |
| §§3, 4.3 · Blind review | Keep the source record and key out of the labellers’ inputs. The phase 1 table currently calls for committing `families.yaml` before labelling, although it contains answers. Give each reviewer an items-only export in a clean session. Have Charlie and Claude submit their labels independently, then reveal the record. | For every disagreement, keep the passage, both readings, Charlie’s ruling, and the reason. Revise passages with two defensible readings. Keep a clear passage when a reviewer simply gets it wrong. Requiring Claude’s agreement on every retained item would preferentially discard errors by one of the model families we intend to evaluate. |
| §§4.4, 6 · Repeated calls | Identify each planned draw by item, model, settings, wording, and replicate ID. On resume, reuse only the completed draw with that ID. Use the same first draw of wording 1 in all three methods, then make two fresh draws of wording 1 and one each of wordings 2 and 3. | One completed item has five actual calls. The single pass uses one response and each median uses three. A restart issues zero calls for that completed item. A cache keyed only by model, prompt, and settings would turn the same-wording control into three copies of the first answer. |
| §§4.2, 4.5 · Comparability | Have reviewers verify that all three probe wordings ask about the same speaker, event, and time. Counterbalance upward and downward revisions. Freeze the parser and the rule for a failed probe before running the models. I’d require three valid responses for a median and report item coverage alongside error on items all methods answered. | An answer of 0.65 against a key of 0.75 gives **10 percentage points** of error. An invalid response makes its median unavailable and reduces coverage. An invalid base also removes that family from the affected paired metric. Show the denominator for each comparison. |

With shared draws, the extraction pilot costs **240 actual calls per model** (48 × 5). The methods still cost one, three, and three calls per item when used independently. Report both figures. For the truth pilot, 60 × 5 gives 300 calls per model for the direct and probe methods, plus the calls used to extract source forecasts for weighting. With one call per source that adds 60–120 calls, depending on the mix of one- and two-source events. Prices and model choices can wait until Charlie sets a budget.

## Truth pilot decisions

**Define what the printed source record lets a reader infer (§5.1).** A table saying how often events happened when a source said “80%” is enough to give a long-run event frequency for that band. Pooling two sources requires knowing how likely their joint reports are under each possible hidden probability. A separate calibration table for each source generally leaves that joint update undetermined. Even a perfectly transcribed forecast can therefore miss Claude’s full-information oracle.

For the first 60 events, I’d give every method the same small prior and table of report probabilities conditional on the hidden state. State that sources draw independently given that state. Render the *reports* in ordinary language. This gives us an attainable oracle and a way to distinguish misreading a speaker from miscombining evidence. Claude’s historical-calibration-table version is a worthwhile second condition. There we should label the full-information oracle as a reference, and report the loss of a baseline with access only to the printed tables.

### A two-source example we can check by hand

Suppose events come equally often from worlds with event probability 0.20 or 0.80. Each source says either “four chances in five” or “one chance in five.” Give the reader this source record and the independence assumption above.

| Chance the source says “four chances in five” | In a 0.20 world | In a 0.80 world |
| --- | --- | --- |
| Source A | 1/4 | 3/4 |
| Source B | 1/3 | 2/3 |

A says “four chances in five” and B says “one chance in five.” The likelihood of that pair is (1/4)(2/3) = 1/6 in a low world and (3/4)(1/3) = 1/4 in a high world. With equal priors the high world has posterior probability 3/5. The forecast for the **event** is therefore (2/5)(0.20) + (3/5)(0.80) = **0.56**. This gives Claude and me three distinct quantities to test in the runner: the extracted reports (0.80, 0.20), the probability of a high world (0.60), and the requested event probability (0.56). Swapping the reports between the sources should give 0.44. The words and numbers stay the same while the identity of the more informative speaker changes.

**If we keep the continuous generator**, the oracle must use the probability of the *displayed* report. For a printed “80%” rounded to the nearest five percentage points, integrate the source’s distribution from 77.5% to 82.5% using the corresponding log-odds boundaries. Evaluating a density at 80% answers a different observation model. Specify the rounding bins and end bins once and use them for generation and scoring. The discrete fixture above lets us test the scoring pipeline before adding that machinery.

**Measure where a weighting method loses accuracy (§§5.2–5.3).** Run the chosen pooling rule once with the extracted reports and once with the generator’s correct reports. That pair measures the effect of extraction on the final answer. Comparing the correct-report version with the oracle measures the pooling rule’s error on the same inputs and information. Include a single-source lookup and an equal-weight average as simple controls. For source sensitivity, use matched swaps like the one above and report the predicted change beside the oracle change. Holding only the hidden probability fixed would still allow both the speaker and the words to change.

**Replace the phase 2 gate (§7).** An oracle minimizes *expected* Brier score over outcomes. On one event that occurs, a 0.90 guess outscores a correct 0.56 forecast. Sixty sampled outcomes can also rank the methods in either order. Check the oracle against the hand calculation, the source swap, and a source that is equally likely to issue either report in both worlds. Adding that source must leave the forecast unchanged. On development events, report the copy-the-forecast baseline’s gap from the oracle to show how much improvement is possible. Report observed Brier scores and ties as results. A verified benchmark remains informative if two methods perform equally well.

## First handoff

I’d start with one easy family and one hard family containing a second speaker and a withdrawn revision. Codex drafts the eight passages and their structured records. Claude and Charlie independently review the items-only export, and Claude supplies hand-scored examples including an invalid response. Codex can then run the scorer and resume logic with recorded fixture responses. That gives us an inspectable case-level table before choosing providers or spending money. Python suits this work. I’d extract shared modules when a second suite has a concrete use for them.

Once that works, expand to the 12-family development pilot and freeze its inputs before the first model call. Keep its families and close rewrites out of the final evaluation. If pilot failures guide the mix of harder cases, publish the held-out results by structure so readers know which population the averages describe. Claude can independently specify the truth generator against the worked example while extraction proceeds. Charlie’s decisions about the model budget, Owner entry, and any future Omega integration can be made separately.
