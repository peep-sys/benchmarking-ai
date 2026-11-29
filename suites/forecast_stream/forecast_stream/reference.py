"""Independent reading of episode records: rule checks, tracking key and truth references.

Written from spec/world.md without using the generator's code. The generator
writes each message and also computes the key, so an error in its bookkeeping
would pass its own tests. This module replays the messages by their stated
meaning and must reach the same key.

Three things are computed from an episode's records:

- replay(episode): every source's standing forecast after every message, the
  tracking key of every question, and a list of rule violations.
- full_oracle(episode): q_full for every truth question, as exact fractions.
- closed_event_learner(episode): q_learn for every truth question, with numpy.
  closed_event_learner_exact gives the same values as exact fractions and is
  practical only when the episode has few sources.
"""

import argparse
import json
import sys
from fractions import Fraction
from itertools import product

GRID = tuple(Fraction(step, 20) for step in range(1, 20))
# THETA[w - 1] is the probability that an event in hidden state w happens.
THETA = (Fraction(1, 10), Fraction(3, 10), Fraction(1, 2), Fraction(7, 10), Fraction(9, 10))
PEAKS = {
    "careful": ("0.10", "0.30", "0.50", "0.70", "0.90"),
    "overconfident": ("0.05", "0.20", "0.50", "0.80", "0.95"),
    "hedger": ("0.30", "0.40", "0.50", "0.60", "0.70"),
    "contrary": ("0.90", "0.70", "0.50", "0.30", "0.10"),
}
THREE_TYPES = ("careful", "contrary", "uninformative")
FIVE_TYPES = ("careful", "overconfident", "hedger", "contrary", "uninformative")
STATEMENT_KINDS = ("forecast", "absolute_revision", "relative_revision", "withdrawal")

# One row per level, copied from the tables in spec/world.md section 2. The
# level "fixture" is the hand-written scoring fixture: it uses the three-type
# list and is exempt from the size rules.
LEVELS = {
    "L1": dict(types=THREE_TYPES, sources=3, events=6, max_participants=3, max_statements=2,
               kinds=("forecast", "absolute_revision"), open_limit=2, max_delay=4,
               hearsay_pct=0, unrelated_pct=10, stale_hearsay=False, numbers=False,
               min_multi=4, min_withdrawals=0, min_relative=0, quota_withdrawal=0, quota_relative=0),
    "L2": dict(types=THREE_TYPES, sources=6, events=20, max_participants=3, max_statements=3,
               kinds=("forecast", "absolute_revision", "withdrawal"), open_limit=4, max_delay=12,
               hearsay_pct=5, unrelated_pct=25, stale_hearsay=False, numbers=True,
               min_multi=13, min_withdrawals=5, min_relative=0, quota_withdrawal=5, quota_relative=0),
    "L3": dict(types=FIVE_TYPES, sources=10, events=60, max_participants=4, max_statements=4,
               kinds=STATEMENT_KINDS, open_limit=8, max_delay=30,
               hearsay_pct=10, unrelated_pct=30, stale_hearsay=True, numbers=True,
               min_multi=45, min_withdrawals=18, min_relative=60, quota_withdrawal=15, quota_relative=15),
    "fixture": dict(types=THREE_TYPES),
}


def table_row(peak):
    """P(r | w, t) over the grid for one peak: weights 1, 2, 4, 2, 1, clamped, then (19 x weight + 1) / 209."""
    weights = dict.fromkeys(GRID, 0)
    for offset, weight in zip(range(-2, 3), (1, 2, 4, 2, 1)):
        cell = min(max(Fraction(peak) + Fraction(offset, 20), GRID[0]), GRID[-1])
        weights[cell] += weight
    return tuple(Fraction(19 * weights[value] + 1, 209) for value in GRID)


# TABLES[type][w - 1][grid position] = P(r | w, type).
TABLES = {name: tuple(table_row(peak) for peak in peaks) for name, peaks in PEAKS.items()}
TABLES["uninformative"] = tuple(tuple(Fraction(1, 19) for _ in GRID) for _ in THETA)


def grid_position(text):
    return GRID.index(Fraction(text))


def apply_operation(value, operation):
    """Return the standing forecast after a relative revision, or None if the operation is not allowed."""
    op = operation.get("op")
    if op in ("raise_points", "lower_points"):
        points = operation.get("points")
        if points not in (5, 10, 15, 20):
            return None
        result = value + Fraction(points, 100) * (1 if op == "raise_points" else -1)
    elif op == "halve":
        result = value / 2
    elif op == "double":
        result = value * 2
    else:
        return None
    return result if result in GRID else None


def replay(episode):
    """Replay the log by the meaning of each message.

    Returns (keys, flags, violations). keys maps each tracking question to the
    standing forecast it asks for. flags maps it to depends_on_withdrawal.
    violations lists every departure from spec/world.md that was found.

    Standing forecasts are derived from the stated value of a forecast or an
    absolute revision, from the operation of a relative revision, and from the
    source's own earlier values for a withdrawal. The `value` field of a
    relative revision or a withdrawal is compared with the derived value and
    never trusted.
    """
    bad = []
    level = LEVELS[episode["level"]]
    sized = "events" in level
    sources = {s["source_id"] for s in episode["sources"]}
    events = {e["event_id"]: e for e in episode["events"]}
    messages = episode["messages"]
    by_index = {}

    # paths[event, source] is the list of (statement record, standing forecast after it).
    paths = {}
    statements = {}
    closed_at, resolved_at, first_at = {}, {}, {}
    most_open = 0
    stale_hearsay = set()  # (event, source, value) quoted by any hearsay so far

    for position, m in enumerate(messages, 1):
        if m.get("index") != position:
            bad.append(f"{m.get('message_id')}: index {m.get('index')} at position {position}")
        by_index[position] = m
        kind = m["kind"]
        eid = m.get("event_id")
        if kind in STATEMENT_KINDS:
            sid = m["source_id"]
            where = f"{m['statement_id']}"
            if eid in closed_at:
                bad.append(f"{where}: statement after closure of {eid}")
            if sid not in events[eid]["participants"]:
                bad.append(f"{where}: {sid} is not a participant of {eid}")
            if sized and kind not in level["kinds"]:
                bad.append(f"{where}: kind {kind} is not used at {episode['level']}")
            path = paths.setdefault((eid, sid), [])
            previous = path[-1][1] if path else None
            if kind == "forecast":
                if path:
                    bad.append(f"{where}: a second first forecast")
                value = Fraction(m["value"])
                first_at.setdefault(eid, position)
            elif not path:
                bad.append(f"{where}: {kind} with no earlier forecast")
                value = Fraction(m["value"])
            elif kind == "absolute_revision":
                value = Fraction(m["value"])
                if value == previous:
                    bad.append(f"{where}: absolute revision repeats the standing forecast")
                if abs(value - previous) > Fraction(3, 10):
                    bad.append(f"{where}: absolute revision moves more than 0.30")
            elif kind == "relative_revision":
                value = apply_operation(previous, m["operation"])
                if value is None:
                    bad.append(f"{where}: operation {m['operation']} is not allowed on {previous}")
                    value = Fraction(m["value"])
            else:
                last = path[-1][0]
                if last["kind"] not in ("absolute_revision", "relative_revision"):
                    bad.append(f"{where}: withdrawal does not follow a revision")
                    value = Fraction(m["value"])
                else:
                    value = path[-2][1]
                if m.get("withdraws") != last["statement_id"]:
                    bad.append(f"{where}: withdraws {m.get('withdraws')}, expected {last['statement_id']}")
            if value not in GRID:
                bad.append(f"{where}: standing forecast {value} is off the grid")
            if Fraction(m["value"]) != value:
                bad.append(f"{where}: value {m['value']} but the statements give {value}")
            path.append((m, value))
            if m["statement_id"] in statements:
                bad.append(f"{where}: statement identifier used twice")
            statements[m["statement_id"]] = (m, value, len(path) - 1)
        elif kind == "hearsay":
            subject = m["subject_id"]
            path = paths.get((eid, subject))
            if not path:
                bad.append(f"{m['message_id']}: hearsay before {subject} has forecast {eid}")
            elif eid in resolved_at:
                bad.append(f"{m['message_id']}: hearsay after resolution of {eid}")
            else:
                quoted = statements.get(m["quoted_statement_id"])
                if quoted is None or quoted[0]["source_id"] != subject or quoted[0]["event_id"] != eid:
                    bad.append(f"{m['message_id']}: quoted statement is not {subject}'s on {eid}")
                else:
                    if Fraction(m["value"]) != quoted[1]:
                        bad.append(f"{m['message_id']}: quotes {m['value']}, statement set {quoted[1]}")
                    current = quoted[1] == path[-1][1]
                    if m["current_at_time"] != current:
                        bad.append(f"{m['message_id']}: current_at_time is {m['current_at_time']}")
                    if sized and not current and not level["stale_hearsay"]:
                        bad.append(f"{m['message_id']}: out-of-date hearsay at {episode['level']}")
                stale_hearsay.add((eid, subject, Fraction(m["value"])))
            if m["reporter_id"] == subject or m["reporter_id"] not in sources:
                bad.append(f"{m['message_id']}: reporter {m['reporter_id']}")
        elif kind == "unrelated":
            if sized and m["contains_number"] and not level["numbers"]:
                bad.append(f"{m['message_id']}: number in an unrelated message at {episode['level']}")
        elif kind == "closure":
            if eid in closed_at:
                bad.append(f"{m['message_id']}: {eid} closed twice")
            closed_at[eid] = position
            reports = {sid: str_value(path[-1][1]) for (e, sid), path in paths.items() if e == eid}
            if reports != events[eid]["closing_reports"]:
                bad.append(f"{eid}: closing reports {events[eid]['closing_reports']}, statements give {reports}")
            if set(reports) != set(events[eid]["participants"]):
                bad.append(f"{eid}: a participant made no forecast before closure")
        elif kind == "resolution":
            if eid not in closed_at or eid in resolved_at:
                bad.append(f"{m['message_id']}: resolution of {eid} out of order")
            resolved_at[eid] = position
            if m["outcome"] != events[eid]["outcome"]:
                bad.append(f"{m['message_id']}: outcome differs from the event record")
            if sized and position - closed_at.get(eid, position) - 1 > level["max_delay"]:
                bad.append(f"{eid}: more than {level['max_delay']} messages between closure and resolution")
        else:
            bad.append(f"{m.get('message_id')}: unknown kind {kind}")
        most_open = max(most_open, len(first_at) - len(closed_at))

    for eid in events:
        if eid not in resolved_at:
            bad.append(f"{eid}: never resolved")

    keys, flags = {}, {}
    seen_deciding = set()
    truth_events = []
    for q in episode["questions"]:
        qid, after, eid = q["question_id"], q["after_message_index"], q["event_id"]
        if q["kind"] == "truth":
            truth_events.append(eid)
            if not closed_at.get(eid, after + 1) <= after < resolved_at.get(eid, 0):
                bad.append(f"{qid}: truth question outside closure-to-resolution of {eid}")
            continue
        sid = q["source_id"]
        path = paths.get((eid, sid), [])
        said = [(m, value) for m, value in path if m["index"] <= after]
        if not said or after >= resolved_at.get(eid, 0):
            bad.append(f"{qid}: no standing forecast to ask about at message {after}")
            continue
        deciding, value = said[-1]
        keys[qid] = value
        # Walk back: a withdrawal means the answer needs a restored value, a
        # relative revision passes the question to the statement before it.
        i = len(said) - 1
        while said[i][0]["kind"] == "relative_revision":
            i -= 1
        flags[qid] = said[i][0]["kind"] == "withdrawal"
        if q["deciding_statement_id"] != deciding["statement_id"]:
            bad.append(f"{qid}: deciding statement {q['deciding_statement_id']}, replay gives {deciding['statement_id']}")
        if q["depends_on_withdrawal"] != flags[qid]:
            bad.append(f"{qid}: depends_on_withdrawal is {q['depends_on_withdrawal']}")
        if Fraction(q["key"]) != value:
            bad.append(f"{qid}: key {q['key']}, replay gives {value}")
        if deciding["statement_id"] in seen_deciding:
            bad.append(f"{qid}: deciding statement shared with another question")
        seen_deciding.add(deciding["statement_id"])
    if sorted(truth_events) != sorted(events):
        bad.append("truth questions do not cover each event exactly once")

    if sized:
        bad.extend(size_violations(episode, level, paths, most_open, flags, statements))
    return keys, flags, bad


def size_violations(episode, level, paths, most_open, flags, statements):
    """Check an episode against its level's sizes, minimum counts and question quotas."""
    bad = []
    events = episode["events"]
    padded = (episode.get("counterpart") or {}).get("kind") == "padded"
    counts = dict.fromkeys(("hearsay", "unrelated", "withdrawal", "relative_revision"), 0)
    for m in episode["messages"]:
        if m["kind"] in counts:
            counts[m["kind"]] += 1
    if len(episode["sources"]) != level["sources"] or len(events) != level["events"]:
        bad.append("wrong number of sources or events")
    for e in events:
        if not 1 <= len(set(e["participants"])) == len(e["participants"]) <= level["max_participants"]:
            bad.append(f"{e['event_id']}: participants {e['participants']}")
    if any(len(path) > level["max_statements"] for path in paths.values()):
        bad.append("a source made more statements on one event than the level allows")
    if most_open > level["open_limit"]:
        bad.append(f"{most_open} events open at once")
    if sum(len(e["participants"]) >= 2 for e in events) < level["min_multi"]:
        bad.append("too few events with two or more sources")
    if counts["withdrawal"] < level["min_withdrawals"] or counts["relative_revision"] < level["min_relative"]:
        bad.append("too few withdrawals or relative revisions")
    if not padded:
        # Shares are fractions of all messages. Hearsay and unrelated counts are
        # the nearest whole numbers to their shares of the log.
        core = sum(len(path) for path in paths.values()) + 2 * len(events)
        rest = 100 - level["hearsay_pct"] - level["unrelated_pct"]
        for kind, pct in (("hearsay", level["hearsay_pct"]), ("unrelated", level["unrelated_pct"])):
            if abs(counts[kind] - Fraction(core * pct, rest)) > Fraction(1, 2):
                bad.append(f"{counts[kind]} {kind} messages, share requires about {float(Fraction(core * pct, rest)):.1f}")
    tracking = [q for q in episode["questions"] if q["kind"] == "tracking"]
    withdrawal = sum(flags.get(q["question_id"], False) for q in tracking)
    relative = sum(not flags.get(q["question_id"], False)
                   and statements[q["deciding_statement_id"]][0]["kind"] == "relative_revision" for q in tracking)
    if (len(tracking), withdrawal, relative) != (level["events"], level["quota_withdrawal"], level["quota_relative"]):
        bad.append(f"tracking questions {len(tracking)}, {withdrawal} on a withdrawal, {relative} on a relative revision")
    return bad


def str_value(value):
    return f"{float(value):.2f}"


def truth_questions(episode):
    """Yield (question, target event, other closed events with their status) in question order.

    The status of another closed event is its outcome if it has resolved by the
    question and None if it has closed and not resolved.
    """
    events = {e["event_id"]: e for e in episode["events"]}
    questions = sorted((q for q in episode["questions"] if q["kind"] == "truth"),
                       key=lambda q: (q["after_message_index"], q["question_id"]))
    status = {}
    messages = iter(episode["messages"])
    pending = next(messages, None)
    for q in questions:
        while pending is not None and pending["index"] <= q["after_message_index"]:
            if pending["kind"] == "closure":
                status[pending["event_id"]] = None
            elif pending["kind"] == "resolution":
                status[pending["event_id"]] = pending["outcome"]
            pending = next(messages, None)
        target = events[q["event_id"]]
        others = [(events[eid], outcome) for eid, outcome in status.items() if eid != target["event_id"]]
        yield q, target, others


def state_likelihoods(reports, types):
    """For each hidden state w, the probability of the given closing reports: the product over sources of P(r_s | w, t_s)."""
    result = []
    for w in range(len(THETA)):
        value = Fraction(1)
        for sid, report in reports.items():
            value *= TABLES[types[sid]][w][grid_position(report)]
        result.append(value)
    return result


def full_oracle(episode):
    """q_full for every truth question: the event probability given its closing reports and the true types."""
    types = {s["source_id"]: s["type"] for s in episode["sources"]}
    answers = {}
    for q in episode["questions"]:
        if q["kind"] != "truth":
            continue
        event = next(e for e in episode["events"] if e["event_id"] == q["event_id"])
        likelihood = state_likelihoods(event["closing_reports"], types)
        answers[q["question_id"]] = sum(t * l for t, l in zip(THETA, likelihood)) / sum(likelihood)
    return answers


def outcome_weights(outcome):
    """O_c(w): theta_w for an event that happened, 1 - theta_w for one that did not, 1 for one not yet resolved."""
    if outcome is None:
        return tuple(Fraction(1) for _ in THETA)
    return tuple(t if outcome else 1 - t for t in THETA)


def closed_event_learner_exact(episode):
    """q_learn by enumeration over every assignment of types to sources, in exact fractions."""
    type_list = LEVELS[episode["level"]]["types"]
    sources = [s["source_id"] for s in episode["sources"]]
    answers = {}
    for q, target, others in truth_questions(episode):
        numerator = denominator = Fraction(0)
        for combination in product(type_list, repeat=len(sources)):
            assignment = dict(zip(sources, combination))
            weight = Fraction(1)
            for event, outcome in others:
                likelihood = state_likelihoods(event["closing_reports"], assignment)
                weight *= sum(o * l for o, l in zip(outcome_weights(outcome), likelihood))
            likelihood = state_likelihoods(target["closing_reports"], assignment)
            numerator += weight * sum(t * l for t, l in zip(THETA, likelihood))
            denominator += weight * sum(likelihood)
        answers[q["question_id"]] = numerator / denominator
    return answers


def closed_event_learner(episode):
    """q_learn for every truth question, as floats.

    The belief over assignments is one array with an axis per source and an
    entry per type on each axis. Each closed event multiplies it by that
    event's evidence, which varies only along the axes of the event's sources.
    When an event resolves, its unresolved evidence is divided out and its
    resolved evidence multiplied in, so its reports are counted once. For a
    question, the belief is summed onto the target event's axes and the
    target's own unresolved evidence is divided out, which leaves the weight
    of every other closed event.
    """
    import numpy as np

    type_list = LEVELS[episode["level"]]["types"]
    sources = [s["source_id"] for s in episode["sources"]]
    axis = {sid: i for i, sid in enumerate(sources)}
    n, t = len(sources), len(type_list)
    theta = np.array([float(x) for x in THETA])
    # table[type, w, grid position]
    table = np.array([[[float(x) for x in row] for row in TABLES[name]] for name in type_list])

    def evidence(event, state_weights):
        """Sum over w of (1/5) x state_weights[w] x product of P(r_s | w, type on s's axis), over the event's axes in source order."""
        members = sorted(event["closing_reports"], key=axis.get)
        product_ = np.ones((len(THETA),) + (t,) * len(members))
        for k, sid in enumerate(members):
            shape = [len(THETA)] + [1] * len(members)
            shape[k + 1] = t
            column = table[:, :, grid_position(event["closing_reports"][sid])].T
            product_ = product_ * column.reshape(shape)
        return members, np.tensordot(np.asarray(state_weights) / len(THETA), product_, axes=1)

    def spread(members, values):
        shape = [1] * n
        for sid in members:
            shape[axis[sid]] = t
        return values.reshape(shape)

    ones = np.ones(len(THETA))
    events = {e["event_id"]: e for e in episode["events"]}
    belief = np.ones((t,) * n)
    answers = {}
    questions = sorted((q for q in episode["questions"] if q["kind"] == "truth"),
                       key=lambda q: (q["after_message_index"], q["question_id"]))
    position = 0
    for m in episode["messages"] + [None]:
        while position < len(questions) and (m is None or questions[position]["after_message_index"] < m["index"]):
            q = questions[position]
            position += 1
            target = events[q["event_id"]]
            members, unresolved = evidence(target, ones)
            others = tuple(i for i in range(n) if sources[i] not in members)
            marginal = belief.sum(axis=others) / unresolved
            _, with_theta = evidence(target, theta)
            answers[q["question_id"]] = float((marginal * with_theta).sum() / (marginal * unresolved).sum())
        if m is None:
            break
        if m["kind"] == "closure":
            members, values = evidence(events[m["event_id"]], ones)
            belief = belief * spread(members, values)
        elif m["kind"] == "resolution":
            event = events[m["event_id"]]
            members, unresolved = evidence(event, ones)
            _, resolved = evidence(event, theta if m["outcome"] else 1 - theta)
            belief = belief * spread(members, resolved / unresolved)
        if m["kind"] in ("closure", "resolution"):
            belief = belief / belief.sum()
    return answers


def main():
    parser = argparse.ArgumentParser(description="Check generated episodes against the independent replay.")
    parser.add_argument("--level", required=True, choices=["L1", "L2", "L3"])
    parser.add_argument("--seeds", required=True, help="first-last, for example 0-49")
    parser.add_argument("--learner", action="store_true", help="also compute the closed-event learner")
    args = parser.parse_args()
    from .generator import generate

    first, last = (int(x) for x in args.seeds.split("-"))
    failures = questions = 0
    for seed in range(first, last + 1):
        for counterpart in (None, "reworded", "padded", "altered", "altered_early"):
            try:
                episode = generate(args.level, seed, counterpart)
            except ValueError:
                continue  # this structure has no interim forecast to alter
            keys, _, bad = replay(episode)
            questions += len(keys)
            full_oracle(episode)
            if args.learner and counterpart is None:
                closed_event_learner(episode)
            for line in bad:
                failures += 1
                print(f"{args.level} seed {seed} {counterpart or 'base'}: {line}")
    print(json.dumps({"level": args.level, "seeds": args.seeds, "tracking_questions_checked": questions,
                      "violations": failures}))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
