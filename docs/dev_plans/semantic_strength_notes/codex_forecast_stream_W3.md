# W3 generator handoff

The record generator is available as `forecast_stream.generator.generate(level, seed, counterpart=None)`. It returns a JSON-compatible evaluator record in the W1 schema. For example, from `suites/forecast_stream`:

```sh
python3 -m forecast_stream generate --level L2 --seed 9 --counts
python3 -m forecast_stream generate --level L2 --seed 9 > /tmp/stream-base.json
python3 -m forecast_stream generate --level L2 --seed 9 --counterpart altered > /tmp/stream-altered.json
python3 -B -m unittest discover -s tests -v
```

Use the first command for coverage and the second for W6 input. The JSON includes hidden states, source types and eventual outcomes. The future agent-facing server should expose only the rendered prefix. The generator accepts opaque episode IDs supplied by the evaluator; the CLI derives repeatable development IDs.

**Counterparts.** `reworded` preserves semantic records and identifies the stream for W4’s alternate rendering. `padded` adds unrelated messages with fresh IDs and translates question positions to the same shared anchors. Padding goes outside pending closure-to-resolution intervals so the sampled delays survive. `altered` redraws a closing report from the same type and state, rebuilds that source’s path when the value changes, and refreshes dependent quotes and keys. Equal redraws are recorded as such. The optional `altered_early` mode redraws a supported interim value while preserving closure. It requires a path with an eligible interim statement. Both edit modes have schema kind `altered`.

**Structure and world.** The structure stream chooses paths, delays, interleavings, distractors, quote targets and questions. The world stream supplies values and outcomes. Failed scheduling attempts can retry the layout with the same sampled delays. Question IDs, deciding statements and layout are fixed before the world is drawn. Source names and event topics use Charlie’s ten settings, with place names to distinguish repeated topics. [World specification](../../../suites/forecast_stream/spec/world.md)

## Verification

I replay-checked seeds 0–49 at each level in the base, reworded, padded, altered-closing and altered-early modes. All 750 records passed the state, scheduling, quota and question-key checks. These are generator checks; Claude’s independent W6 key provides the separate cross-check. Seed 9 also reproduced byte-identical CLI output across processes with different Python hash seeds.

| Level | Base message range | Events with multiple sources | Withdrawals | Relative revisions |
| --- | ---: | ---: | ---: | ---: |
| L1 | 27–40 | 4–6 | 0 | 0 |
| L2 | 161–213 | 13–18 | 5–20 | 0 |
| L3 | 741–888 | 46–58 | 21–43 | 67–125 |

For seed 9, L1 has 6 tracking and 6 truth questions in 32 messages. L2 has 20 of each in 167 messages. L3 has 60 of each in 787 messages, with 15 tracking questions that depend on restoring a withdrawal and another 15 on relative revisions independent of withdrawal. The count report also gives the distance since the deciding statement and how often sources already have resolved history at a truth question.

W4 can render these records and W6 can consume them as inputs to the independent key and oracles. The W2 hand-scored fixture remains the acceptance target for the W7 server and transcript scorer.
