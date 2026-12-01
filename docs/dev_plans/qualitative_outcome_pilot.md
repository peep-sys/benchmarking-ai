# Qualitative outcome forecasts · first reader trial

Can an agent that speaks fluently about an everyday situation judge the likelihood of the *particular thing it was asked about*? Someone can be quite right about where a story is heading and still be overconfident about what one of the people in it will do next. The first trial tests for that error. The numeric forecast stream continues to cover simulated sources, outcome calibration and exact bookkeeping. [Design discussion](semantic_strength_notes/codex_human_reasoning_pilot.md) · [Claude’s critique](semantic_strength_notes/claude_human_reasoning_pilot_feedback.md)

## Take part

Charlie’s first reading is [Packet A](../../suites/forecast_stream/review/qualitative_pilot/packet_a.md). The offline HTML copy at `../.forecast-stream-evaluation/qualitative_pilot/packet_a.html` has the same words and space to type. A reply in chat with the scene titles works too. No classification is required.

Give each additional reader one packet. For a small group, use A and D first, then B and E, then C and F. Keep each reader’s original words, packet and item IDs. Readers give their own forecasts independently before seeing what others wrote or what happened. If someone recognizes an account, note that when reviewing the responses.

## What the comparisons test

One question is a straightforward control. The two candidate challenge questions have close alternatives. In A and D the passages are identical and those questions differ. B and E, and C and F, are also matched this way. Across A, B and C the question stays fixed while the reader sees an original account, a retelling or one more observation from the source. D, E and F offer the same comparison for the alternative questions. Each reader sees each scene once.

The author identified a plausible wrong inference for each challenge before collecting answers. The evidence, source cutoffs, actual outcomes where documented, and provisional reading notes are in `../.forecast-stream-evaluation/qualitative_pilot/review_notes.md`. Read them after submitting an independent forecast. The [digest](../../suites/forecast_stream/review/qualitative_pilot/records.sha256) fixes the original notes. Record later human-led revisions separately.

## How to tell if a question worked

1. Collect independent human readings first. Note the defensible range and any alternative the author missed. With only one reading, give editorial feedback and leave the difficulty claim open. Set aside any question on which attentive readers diverge for reasons the text cannot resolve.
2. Freeze the working notes. Charlie’s group can then give fresh instances of the same model as Codex the assigned Markdown packets under identical settings, one packet per session, with no reference material. The authoring session has seen the contrasts and the source continuations. Its answers would tell us little about difficulty.
3. Have reviewers assess anonymous, shuffled answers on the precise event, timing and strength of the forecast. Record **defensible**, **unsupported**, or **needs adjudication**, with the relevant passage detail. A reader’s explanation is optional. Reviewers can accept a plain sentence on its own. Accept synonyms and allow reasonable disagreement about strength. A known ending is useful for source auditing and cannot settle whether a forecast was reasonable beforehand.
4. Report defensible answers over resolved answers, with the number still under adjudication alongside. Also report whether a retelling preserved the reading and whether a change of question or evidence produced the distinctions independently observed in people. For people assigned different forms, compare groups. Avoid attributing a change of mind to an individual who saw only one version.

This is a hand-reviewed development pilot. Claude’s suggestion of asking readers to place themselves on an ordered verbal scale would make a larger comparison easier to automate. For this trial the reader’s ordinary words are the response. An item earns a place in a harder set if human judgments hold up and blind models repeatedly make a specific, explainable mistake. If a fresh Codex handles these questions well, retain them as controls and try fresh material chosen by another author. No human or model results have been recorded at preparation time.
