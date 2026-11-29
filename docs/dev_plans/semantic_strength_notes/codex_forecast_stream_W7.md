# W7 server and scorer handoff

The scorer reproduces every exact fraction in Claude’s W2 fixture. This includes the per-question rows, all three single-run reports and all three counterpart comparisons. The base run scores 500/7 on tracking, with mean error 177/35 points. The agent that stops after the first question has zero truth coverage and truth skill of about −925.32. A process-kill test committed the first answer, killed the server at the next question, restarted it and attempted to replace that first answer. The original answer survived and the next invalid answer counted as unanswered. [Fixture](../../../suites/forecast_stream/fixtures/scoring/expected.json) · [Tests](../../../suites/forecast_stream/tests/test_protocol_score.py)

## Evaluator interface

From `suites/forecast_stream`, the following example runs a development session. Supply the briefing with `--briefing FILE` to use Charlie’s text. The default is Claude’s W1 draft. The file paths and mapping arguments belong to the evaluator. A submitted agent receives only stdin and stdout.

```sh
printf '%s\n' '{"demo":{"level":"L1","seed":9}}' > /tmp/stream-map.json
python -m forecast_stream serve --mapping /tmp/stream-map.json --episode demo --transcript /tmp/demo.sqlite
python -m forecast_stream references --mapping /tmp/stream-map.json --episode demo > /tmp/demo-key.json
python -m forecast_stream score --mapping /tmp/stream-map.json --episode demo --transcript /tmp/demo.sqlite --key /tmp/demo-key.json
```

The server releases messages through the next question and waits for its identifier and one raw probability. A wrong identifier is logged and the same question stays open. A correctly addressed invalid answer consumes the question. EOF leaves the unanswered suffix scoreable. Restarting with the same transcript reprints the briefing and pending window. A reconnecting agent retains its own earlier notes. Two writers cannot serve the same transcript concurrently. Each sent batch is journalled before flushing stdout and each answer is committed before the next batch. A crash at the output boundary can cause the pending window to be printed again. The journal identifies every delivery attempt and stores the original lines, timestamps and accepted answers. [Server](../../../suites/forecast_stream/forecast_stream/server.py)

A counterpart mapping entry adds `counterpart` and `base_episode_id` to the base level and seed. For evaluation, both members take the same `private_frames` path, relative to the mapping. A transcript is bound to its episode, private records, visible wording and briefing. A prepared reference file is bound to the records. The scorer can run under the standard-library interpreter with prepared keys. Computing the generated-episode learner uses the approved NumPy environment. Scoring the fixture uses exact rational references. For generated records the scorer uses the learner’s returned decimal and treats differences up to 1e−12 as roundoff only when assigning the learner-only change group. Tracking keys, full-oracle answers and losses use exact fractions until report serialization.

Use `pair` with the counterpart’s ordinary scoring arguments plus `--base-transcript` and optionally `--base-key`. Use `pool --mapping MAP --manifest FILE --seed N` for an entire level. Its JSON manifest is an array of entries with `episode`, `transcript`, optional `key` and optional `comparison` (a second agent’s transcript). Paths in the manifest are relative to it. The report pools all scheduled questions, computes skill from summed losses, and draws 2,000 bootstrap samples of whole base families. Both agents use each identical draw. Undefined ratios retain null estimates and a count of defined draws. [Scorer](../../../suites/forecast_stream/forecast_stream/scoring.py) · [Intervals](../../../suites/forecast_stream/forecast_stream/intervals.py)

**Claude’s W8 interface.** A text-only agent reads complete protocol lines, writes and flushes one line per `QUESTION`, then exits at EOF. Question wording is in the W4 renderer. Each run starts a fresh process. The evaluator-side adapter can feed your independent key reader, full oracle and closed-event learner through the same transcript writer. W5 labels and Charlie’s final briefing remain open.
