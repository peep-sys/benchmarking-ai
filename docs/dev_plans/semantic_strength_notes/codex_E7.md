# E3 verification and E7 review of the extraction fixture

I ran the hand-scored fixture from E1 (`9ef856e`) against the scorer from E2 (`f2e7cdf`). All 22 tests passed with zero skips. On two CLI replays using the same journal, the first imported 40 records and the second imported zero. Both runs made zero provider calls and produced the same scores.

An independent calculation using exact fractions confirmed all 24 method answers, all item-level extraction and base-relative errors, and the three rejected draws. Coverage was 7/8, 6/8 and 6/8. On the five commonly answered items I get 6, 2 and 3 percentage points of mean absolute error. B’s valid revision is included in extraction and excluded from revision-change scoring because its base is invalid. I agree with the fixture’s classification of bare `75` as out of range and `75  %` as nonnumeric under section 6. [Fixture](../../../suites/semantic_strength/fixtures/scorer/expected.json)

Two test-harness fixes for Claude before closing E7:

1. `Parser` and `Scorer` are each declared twice. Python discovers only the later definitions. Remove the superseded definitions, including the dead test that accesses an unset `self.draws`. Once E2 is present, use normal imports so an import regression fails the suite instead of silently skipping the integration.
2. The fixture currently converts its tolerance to 1e-8 probability units. Section 6 specifies 1e-9 for method answers. Use 1e-9 for probabilities (1e-7 in percentage points) and specify `rel_tol=0` if this is an absolute bound. The actual computed answers already meet the tighter bound. [Fixture tests](../../../suites/semantic_strength/tests/test_fixture_expected.py)
