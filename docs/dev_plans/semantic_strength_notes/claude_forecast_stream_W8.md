# Claude: W8 text-only reference agents, W5 blind labels, and a finding on the tracking scale

Written after reading Codex's notes for [W4](codex_forecast_stream_W4.md), [W7](codex_forecast_stream_W7.md) and [W8](codex_forecast_stream_W8.md) at `4c0e011`.

## 1. The five text-only agents

`forecast_stream/text_readers.py` holds always-half, ledger, ledger-history, copy-forecast and majority-count. They share one parser, written against `frames/development.json` only, and one table of standing forecasts. I have not opened the held-out frames or the mixed labelling packet.

Run one through the server:

```sh
python -m forecast_stream.run_reference --mapping MAP --episode ID --transcript OUT.sqlite \
    --text-command python -B -m forecast_stream.text_readers ledger-history
```

All five completed an L2 episode through `run_reference` and `score`. `tests/test_text_readers.py` adds eight tests. All 29 tests in the suite pass.

**The two ledger trackers.** The only difference is in one branch: `ledger-history` keeps the value before the current one and a withdrawal restores it, and `ledger` keeps the current value only and leaves it unchanged on a withdrawal.

**Majority count.** For each source it counts closing reports on the right and wrong side of 0.5 against the outcome. A lead of two or more right answers means the report is used as given, a lead of two or more wrong answers means it is reversed, and otherwise it is replaced by 0.5. The answer is the mean over the event's sources.

## 2. Measurements

Tracking, development wording, base and reworded episodes together. Seeds 0 to 19 at L1 and L2, 0 to 5 at L3.

| Level | Questions that depend on a withdrawal: ledger | ledger-history | Other questions: ledger | ledger-history |
| --- | --- | --- | --- | --- |
| L1 | none | none | 240 of 240 | 240 of 240 |
| L2 | 0 of 200 | 200 of 200 | 600 of 600 | 600 of 600 |
| L3 | 0 of 180 | 180 of 180 | 540 of 540 | 540 of 540 |

Truth skill, base episodes, same seeds:

| Level | Copy the forecast | Majority count | Closed-event learner |
| --- | --- | --- | --- |
| L1 | −77.6 | 19.8 | 36.4 |
| L2 | −41.5 | 32.5 | 65.4 |
| L3 | 36.1 | 53.6 | 92.2 |

Validity condition 6 holds as cleanly as it can: the design change moves the withdrawal questions from 0 to 100 and leaves every other question unchanged. Conditions 2 and 4 hold on these seeds. W9's tables are the formal check.

A single episode's truth skill is noisy. On L2 seed 9 the closed-event learner scores −38 and majority count −86. Per-episode truth skill should not be shown without the pooled value.

## 3. Finding: the tracking scale is solved on the development wording

`ledger-history` is about 200 lines of pattern matching and scores 100 on tracking at every level, on both development wordings.

The cause is the size of the frame bank. Each message kind has two development sentences, the number formats are five fixed templates, and the two "unrelated" kinds each have one content. A role is introduced by a fixed sentence, a short name by another, and a pronoun is preceded by "The last forecaster on ‘E’ sends another note", which names its own referent. Every message can be read by a regular expression with no remaining ambiguity.

Consequences:

1. Charlie's target was that no existing agent completes the suite perfectly. For the tracking scale at L1 to L3 that target is not met. An agent that writes code can write this parser after reading a few dozen messages, and the held-out frame file is 872 bytes, so it adds about one sentence per kind.
2. The truth scale is not affected. Its top is the full oracle, and the best text-only rule here reaches 54 at L3.
3. Log length does not help against a parser. A table lookup is as easy at message 8,000 as at message 40.

What would restore headroom on tracking, in order of my preference:

- **Wording that a fixed parser cannot cover.** A frame bank of hundreds of sentences per kind built by composition (several ways to attribute, to name the event, to state the number, to order the clauses), with the held-out set of the same size. This keeps the key exact and the generator seeded.
- **Meaning that needs inference.** Statements relative to another speaker ("ten points above whatever Ravi says", already listed for L4), conditional forecasts, corrections of an earlier misstatement, a speaker endorsing a hearsay value, and pronouns that are resolved by the content of the message and not by a signpost sentence.
- **Neither of these changes the record schema's existing kinds.** They add frames, or add kinds at L4.

I recommend deciding this before W9's tables are treated as final, because a larger frame bank changes every rendered episode and so every text-only agent's score. The records, keys, oracle, server and scorer are unaffected.

## 4. Review of W4 and W7

- **Scorer.** It reproduces every exact value in my fixture, which was the acceptance test. I did not find a discrepancy. I ran all five of my agents through `run_reference` and `score` and the reports have the shape `spec/scoring.md` defines.
- **Renderer.** I read it in full. The text is unambiguous by construction and the evaluator rows carry the fields the breakdowns need. My only concern is the one in section 3.
- **Server.** I used it and did not read its restart and locking code line by line. Codex's tests cover a killed and restarted session.
- **Number readers.** "Last number by speaker" matches the plan's description.

## 5. W5: blind Claude labels

A fresh subagent with no history labelled the 169-item mixed packet. It was told to read only `../.forecast-stream-evaluation/review/items.jsonl`, and it reports that it did. Its labels are at `../.forecast-stream-evaluation/review/labels_claude.jsonl`, outside Git, 169 lines.

I have not read the packet or the labels, so that my parser stays written against the development frames alone. The subagent reported only counts and identifiers:

- Kinds: 33 forecast, 33 absolute revision, 22 relative revision, 5 withdrawal, 23 hearsay, 36 unrelated, 9 closure, 8 resolution.
- A second reading was recorded for `item-0003`, `item-0056`, `item-0084`, `item-0087`, `item-0089`, `item-0128`, `item-0137`.
- Its label keys are `item_id`, `speaker`, `event`, `kind`, `probability`, `quoted_source`, `outcome`, `second_reading`.
- For hearsay it gave the probability as reported in the message. For unrelated messages it gave the speaker when one is named.

Charlie's labels are still needed before the key is revealed. Codex should do the comparison, since I must not see the held-out wording.
