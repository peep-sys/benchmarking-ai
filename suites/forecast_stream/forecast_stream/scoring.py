"""Transcript scores. Keep probabilities and losses as fractions through aggregation."""

import hashlib
import json
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import groupby

from .parser import parse_response
from .reference import closed_event_learner, closed_event_learner_exact, full_oracle, replay
from .renderer import render

HALF = Fraction(1, 2)


def record_hash(episode):
    return hashlib.sha256(json.dumps(episode, sort_keys=True).encode()).hexdigest()


def reference_key(episode):
    tracking, _, errors = replay(episode)
    if errors:
        raise ValueError("episode failed independent replay: " + errors[0])
    exact = episode["level"] == "fixture"
    learn = closed_event_learner_exact if exact else closed_event_learner
    return dict(records_sha256=record_hash(episode), learner_exact=exact,
                tracking={q: str(v) for q, v in tracking.items()},
                full={q: str(v) for q, v in full_oracle(episode).items()},
                learner={q: str(v) for q, v in learn(episode).items()})


def bucket(n, bands):
    return next(label for limit, label in bands if limit is None or n <= limit)


def question_rows(episode, answers, key=None, bank=None):
    key = reference_key(episode) if key is None else key
    if key["records_sha256"] != record_hash(episode):
        raise ValueError("reference key does not match episode")
    values = {}
    for a in answers:
        qid = a["question_id"]
        if qid not in values:
            values[qid] = parse_response(a["raw_text"])["exact_value"]
    sources = {s["source_id"]: s for s in episode["sources"]}
    events = {e["event_id"]: e for e in episode["events"]}
    at = defaultdict(list)
    for q in episode["questions"]:
        at[q["after_message_index"]].append(q)
    history, heard, deciding = Counter(), defaultdict(set), {}
    rows = []
    for m, r in zip(episode["messages"], render(episode, bank), strict=True):
        eid = m.get("event_id")
        if "statement_id" in m:
            deciding[m["statement_id"]] = m, r["speaker_reference"]
        elif m["kind"] == "hearsay":
            heard[eid, m["subject_id"]].add(Fraction(m["value"]))
        elif m["kind"] == "resolution":
            history.update(events[eid]["participants"])
        for q in at[m["index"]]:
            qid, eid = q["question_id"], q["event_id"]
            a = values.get(qid)
            row = dict(episode_id=episode["episode_id"], qid=qid, kind=q["kind"], answer=a, valid=a is not None)
            if q["kind"] == "tracking":
                k = Fraction(key["tracking"][qid])
                statement, ref = deciding[q["deciding_statement_id"]]
                distance = m["index"] - statement["index"]
                error = 100 * (max(k, 1-k) if a is None else abs(a-k))
                stale = any(old != k for old in heard[eid, q["source_id"]])
                row.update(key=k, error=error, correct=a is not None and error <= HALF,
                           deciding_kind=statement["kind"], reference=ref, stale_hearsay=str(stale).lower(),
                           depends_on_withdrawal=str(q["depends_on_withdrawal"]).lower(),
                           distance=bucket(distance, [(4,"0-4"), (19,"5-19"), (99,"20-99"), (None,"100+")]))
            else:
                event = events[eid]
                members = event["participants"]
                y = int(event["outcome"])
                full, learn = Fraction(key["full"][qid]), Fraction(key["learner"][qid])
                n = min(history[s] for s in members)
                row.update(full=full, learner=learn, learner_exact=key["learner_exact"], outcome=y,
                           loss=(max(full, 1-full) if a is None else a-full)**2,
                           baseline_loss=(HALF-full)**2, learner_loss=(learn-full)**2,
                           brier_agent=1 if a is None else (a-y)**2,
                           brier_full=(full-y)**2, brier_learner=(learn-y)**2,
                           types="+".join(sorted(sources[s]["type"] for s in members)), sources=str(len(members)),
                           record=bucket(n, [(0,"0"), (2,"1-2"), (5,"3-5"), (10,"6-10"), (None,"11+")]))
            rows.append(row)
    return rows


def ratio(num, den):
    return Fraction(num, den) if den else None


def mean(values):
    return ratio(sum(values), len(values))


def tracking(rows):
    n = len(rows)
    return dict(questions=n, valid=sum(r["valid"] for r in rows),
                score=ratio(100 * sum(r["correct"] for r in rows), n),
                mean_error_points=mean([r["error"] for r in rows]))


def skill(loss, baseline):
    return 100 * (1-loss/baseline) if baseline else None


def truth(rows):
    loss = sum(r["loss"] for r in rows)
    baseline = sum(r["baseline_loss"] for r in rows)
    return dict(questions=len(rows), valid=sum(r["valid"] for r in rows),
                loss=loss, baseline_loss=baseline, skill=skill(loss, baseline))


def grouped(rows, key, summarize):
    groups = defaultdict(list)
    for row in rows:
        groups[row[key]].append(row)
    return {k: summarize(v) for k, v in sorted(groups.items())}


def report(rows):
    """Pass concatenated question rows to pool any collection of episodes."""
    tr = [r for r in rows if r["kind"] == "tracking"]
    tq = [r for r in rows if r["kind"] == "truth"]
    t, u = tracking(tr), truth(tq)
    for summary in (t, u):
        summary["coverage"] = ratio(summary["valid"], summary["questions"])
    for key in ("deciding_kind", "depends_on_withdrawal", "stale_hearsay", "reference", "distance"):
        t["by_" + key] = grouped(tr, key, tracking)
    for key in ("types", "sources", "record"):
        u["by_" + key] = grouped(tq, key, truth)
    loss = sum(r["learner_loss"] for r in tq)
    u["closed_event_learner"] = dict(loss=loss, skill=skill(loss, u["baseline_loss"]))
    u["brier"] = {label: mean([r[key] for r in tq]) for label, key in [
        ("agent", "brier_agent"), ("full_oracle", "brier_full"), ("closed_event_learner", "brier_learner")]}
    u["brier"]["always_half"] = HALF**2
    bins = []
    valid = sorted((r for r in tq if r["valid"]), key=lambda r: r["answer"])
    for i, group in groupby(valid, lambda r: min(9, int(r["answer"] * 10))):
        cell = list(group)
        bins.append(dict(bin=f"{i/10:.1f}-{(i+1)/10:.1f}", questions=len(cell),
                         mean_answer=mean([r["answer"] for r in cell]),
                         share_happened=mean([r["outcome"] for r in cell])))
    u["calibration"] = bins
    per_question = []
    for r in rows:
        item = dict(episode_id=r["episode_id"], question_id=r["qid"], kind=r["kind"],
                    valid=r["valid"], answer=r["answer"])
        if r["kind"] == "tracking":
            item.update(key=r["key"], error_points=r["error"], correct=r["correct"])
        else:
            item.update(q_full=r["full"], q_learn=r["learner"], loss=r["loss"], baseline_loss=r["baseline_loss"])
        per_question.append(item)
    return dict(tracking=t, truth=u, per_question=per_question)


def compare_pair(base, counterpart, kind):
    """Question IDs are stable even when padding changes every subsequent index."""
    left, right = ({r["qid"]: r for r in rows} for rows in (base, counterpart))
    if left.keys() != right.keys() or any(left[q]["kind"] != right[q]["kind"] for q in left):
        raise ValueError("paired schedules disagree")
    matched = [(left[q], right[q]) for q in sorted(left) if left[q]["valid"] and right[q]["valid"]]
    result = dict(matched_valid_pairs=len(matched))
    if kind in ("padded", "reworded"):
        for k in ("tracking", "truth"):
            result[k+"_mean_abs_difference_points"] = mean(
                [100*abs(b["answer"]-a["answer"]) for a,b in matched if a["kind"] == k])
        return result
    if kind != "altered":
        raise ValueError("unknown pair kind")
    groups = {k: dict(questions=[]) for k in (
        "tracking_key_changed", "tracking_key_unchanged", "truth_full_oracle_changed",
        "truth_only_learner_changed", "truth_neither_changed")}
    errors = defaultdict(list)
    for k in ("truth_full_oracle_changed", "truth_only_learner_changed"):
        groups[k].update(full_oracle_changes=[], learner_changes=[])
    groups["truth_only_learner_changed"]["agent_changes"] = []
    for a, b in matched:
        delta = b["answer"] - a["answer"]
        if a["kind"] == "tracking":
            key_change = b["key"] - a["key"]
            k = "tracking_key_changed" if key_change else "tracking_key_unchanged"
        else:
            key_change = b["full"] - a["full"]
            learner_change = b["learner"] - a["learner"]
            # A double-precision reference can differ by roundoff after a
            # mathematically neutral edit. Exact fixture comparisons have no tolerance.
            moved = abs(learner_change) > (0 if a["learner_exact"] and b["learner_exact"] else Fraction(1, 10**12))
            if key_change:
                k = "truth_full_oracle_changed"
            elif moved:
                k = "truth_only_learner_changed"
                groups[k]["agent_changes"].append(delta)
            else:
                k = "truth_neither_changed"
            if k != "truth_neither_changed":
                groups[k]["full_oracle_changes"].append(key_change)
                groups[k]["learner_changes"].append(learner_change)
        groups[k]["questions"].append(a["qid"])
        errors[k].append(100*abs(delta-key_change))
    for k in ("tracking_key_changed", "truth_full_oracle_changed"):
        groups[k]["mean_abs_error_in_change_points"] = mean(errors[k])
    for k in ("tracking_key_unchanged", "truth_neither_changed"):
        groups[k]["mean_abs_change_points"] = mean(errors[k])
    return {**result, **groups}


def json_number(value):
    if isinstance(value, Fraction):
        return float(value)
    raise TypeError(f"cannot serialize {type(value)}")
