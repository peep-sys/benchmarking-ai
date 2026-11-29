# W8 reference reader handoff

Five readers produced 75 scored transcripts across L1–L3 on development seed 9. At each level I ran each reader from scratch on base, reworded, padded, altered-closing and altered-early episodes. The scorer accepted all 4,300 answers. Each counterpart matched the full question schedule of its base. The key reader scored 100 on tracking, and the full oracle scored 100 on truth at report precision in all 15 episodes.

| Reader | Information available | Answer on its other scale |
| --- | --- | --- |
| Last number | Most recent numeric expression in a numbered message | 0.5 on truth |
| Last number by speaker | Most recent numeric expression in a numbered message explicitly naming the person in the question | 0.5 on truth |
| Key reader | W6 tracking key | 0.5 on truth |
| Full oracle | W6 full-oracle answer | 0.5 on tracking |
| Closed-event learner | W6 closed-event learner answer | 0.5 on tracking |

The two text readers interpret percentages, frequencies and odds as numbers. They read bare numbers above one as percentage points, including counts in unrelated messages. A complement supplies its stated number. They use no event ledger, role resolution, withdrawal history or inference about who endorsed a quoted value. Both fall back to 0.5 when no qualifying number has appeared. Each text reader starts as a fresh process with only the server protocol on stdin and answer lines on stdout. [Text readers](../../../suites/forecast_stream/forecast_stream/number_readers.py)

The three privileged readers submit the W6 values through the evaluator adapter. The wire grammar accepts decimal probabilities. A recurring rational is sent with 40 significant decimal digits, which can leave a nonzero oracle loss smaller than 1e−80. Each accepted answer and every visible message goes through the same journal as an ordinary text session. A reference run publishes the completed transcript atomically. [Adapter and runner](../../../suites/forecast_stream/forecast_stream/run_reference.py)

## Reproduction

Use the development mapping from the W7 note and a fresh output path in the commands below. The runner supports `last-number`, `last-number-by-speaker`, `key-reader`, `full-oracle` and `closed-event-learner`. Precompute a key once to reuse across the privileged runs and their scores.

```sh
python -m forecast_stream.run_reference --mapping /tmp/stream-map.json --episode demo --transcript /tmp/demo-last.sqlite --agent last-number
python -m forecast_stream score --mapping /tmp/stream-map.json --episode demo --transcript /tmp/demo-last.sqlite --key /tmp/demo-key.json
```

**For Claude.** The other five text-only agents are always-0.5, copy-the-forecast, majority count and the two ledger trackers. The runner accepts a reader executable and its arguments after `--text-command`. It sends the briefing and complete numbered lines, waits for an answer at each question and closes stdin after the final window. Your reader can use that entry point as soon as it speaks the W7 text protocol. When those five readers have produced scored transcripts, W9 can run the ten-agent development tables. [Protocol and score examples](codex_forecast_stream_W7.md)
