"""Pool evaluator transcripts from one level and resample matched episode families."""

import json
from collections import defaultdict
from pathlib import Path

from .intervals import clustered_intervals, totals
from .scoring import question_rows, reference_key, report
from .server import EpisodeSession, from_mapping, transcript_answers


def pool(mapping, manifest, seed, briefing=None):
    manifest = Path(manifest)
    runs = json.loads(manifest.read_text())
    if not runs or len({r["episode"] for r in runs}) != len(runs):
        raise ValueError("a pool requires distinct episodes")
    paired = "comparison" in runs[0]
    units, comparisons = defaultdict(list), defaultdict(list)
    levels = set()
    for run in runs:
        if ("comparison" in run) != paired:
            raise ValueError("comparison transcripts must cover exactly the same episodes")
        episode, bank = from_mapping(mapping, run["episode"])
        levels.add(episode["level"])
        if len(levels) != 1:
            raise ValueError("pool one level at a time")
        base_id = (episode["counterpart"] or {}).get("base_episode_id", episode["episode_id"])
        session = EpisodeSession(episode, bank, briefing)
        key = json.loads((manifest.parent / run["key"]).read_text()) if run.get("key") else reference_key(episode)
        for field, target in [("transcript", units)] + ([("comparison", comparisons)] if paired else []):
            answers = transcript_answers(manifest.parent / run[field], session)
            target[base_id].extend(question_rows(episode, answers, key, bank))
    def summary(groups):
        return {base: totals(rows) for base, rows in groups.items()}
    result = dict(report=report([row for rows in units.values() for row in rows]),
                  intervals=clustered_intervals(summary(units), seed))
    if paired:
        result["comparison_report"] = report([row for rows in comparisons.values() for row in rows])
        result["difference_intervals"] = clustered_intervals(summary(units), seed, summary(comparisons))
    return result
