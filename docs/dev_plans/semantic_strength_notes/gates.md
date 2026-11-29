# Gate decisions for experiment #9

Charlie decides each gate. Claude records the decision here when Charlie gives it in Claude's session.

## G1: go (Charlie, 2026-11-29)

Conditions from the execution plan, both met:

- The scorer reproduces the hand-computed fixture. All 30 tests pass at `efb8d79`, including the per-method means for the four metrics.
- The labelling procedure ran once from start to finish. For `dev_pair` (8 items) and `truth_templates` (14 items), the records match the digests committed before labelling, and Charlie's labels and the blind Claude labels match the revealed keys on every item. No ruling was needed.
- Review comments from both sides on the extraction code and fixture (E7) are resolved.

What this opens:

- **E9, Codex.** Draft the ten remaining pilot families from `suites/semantic_strength/data/pilot/settings.md`, with records kept outside the checkout. Commit the items-only export and its digest under `suites/semantic_strength/data/pilot/`. Charlie and a blind Claude subagent then label it.
- The truth-task track continues separately: Codex recomputes revision 2 of the specification and regenerates the 60 events.

Still undecided and needed before the first paid run (E12): the models under test (P1), provider keys and spending ceiling (P9), where the model client lives (P10). The item format question (P2, whether items need a confidence value) must be answered before the pilot freeze (E10).
