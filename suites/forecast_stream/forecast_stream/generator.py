"""Generate evaluator records, including deterministic counterparts, for W3."""

import hashlib
from collections import Counter, defaultdict
from random import Random

from .structure import LEVELS, structure
from .world import PEAKS, closing_report, draw_neighbor, fill_path, probability


def seed_for(level, seed, purpose):
    label = f"forecast-stream-schema-1/{level}/{seed}/{purpose}"
    return int.from_bytes(hashlib.sha256(label.encode()).digest(), "big")


def path_index(messages):
    paths = defaultdict(list)
    for m in messages:
        if "statement_id" in m:
            paths[m["event_id"], m["source_id"]].append(m)
    return paths


def populate(episode, rng):
    paths = path_index(episode["messages"])
    if episode["level"] == "L3":
        types = [*PEAKS, "uninformative"]
    else:
        types = ["careful", "contrary", "uninformative"]
    kinds = {}
    for source in episode["sources"]:
        kind = rng.choice(types)
        source["type"] = kind
        kinds[source["source_id"]] = kind
    for event in episode["events"]:
        state = rng.randint(1, 5)
        event["state"] = state
        event["closing_reports"] = {}
        for sid in event["participants"]:
            final = closing_report(rng, kinds[sid], state)
            event["closing_reports"][sid] = probability(final)
            fill_path(rng, paths[event["event_id"], sid], final)
        event["outcome"] = rng.randrange(10) < 2 * state - 1


def materialize_keys(episode):
    """Dereference the statements chosen by structure, after all value edits."""
    statements = {m["statement_id"]: m for m in episode["messages"] if "statement_id" in m}
    outcomes = {e["event_id"]: e["outcome"] for e in episode["events"]}
    for m in episode["messages"]:
        if m["kind"] == "hearsay":
            m["value"] = statements[m["quoted_statement_id"]]["value"]
        elif m["kind"] == "resolution":
            m["outcome"] = outcomes[m["event_id"]]
    for q in episode["questions"]:
        if q["kind"] == "tracking":
            q["key"] = statements[q["deciding_statement_id"]]["value"]


def pad(episode, rng):
    """Insert extra unrelated lines; shared IDs and resolution delays survive."""
    messages = episode["messages"]
    closed = set()
    slots = []
    for m in messages:
        if not closed:
            slots.append(m["index"])
        if m["kind"] == "closure":
            closed.add(m["event_id"])
        elif m["kind"] == "resolution":
            closed.remove(m["event_id"])
    additions = Counter(rng.choices(slots, k=max(1, len(messages) // 10)))
    new_messages = []
    positions = {}
    counter = 0
    sources = [None, *(s["source_id"] for s in episode["sources"])]
    for m in messages:
        old = m["index"]
        for _ in range(additions[old]):
            counter += 1
            new_messages.append(dict(kind="unrelated", index=len(new_messages) + 1,
                                     message_id=f"p{counter:04}", speaker_id=rng.choice(sources),
                                     contains_number=episode["level"] != "L1" and bool(rng.getrandbits(1))))
        m["index"] = positions[old] = len(new_messages) + 1
        new_messages.append(m)
    episode["messages"] = new_messages
    for q in episode["questions"]:
        q["after_message_index"] = positions[q["after_message_index"]]


def grid_step(text):
    return int(text[2:]) // 5


def alter_early(episode, structure_rng, world_rng):
    """Redraw an interim forecast under its original conditional path law."""
    choices = []
    for path in path_index(episode["messages"]).values():
        for i, m in enumerate(path):
            if m["kind"] == "withdrawal":
                # The withdrawn revision can be drawn again independently.
                choices.append((path[i-1], path[i-1], path[i-2], True))
        if len(path) >= 2 and (len(path) == 2 or path[2]["kind"] != "withdrawal"):
            # The initial value is a predecessor of the preserved second value.
            choices.append((path[0], path[1], path[1], False))
    if not choices:
        raise ValueError("this structure has no interim forecast to alter")
    target, revision, anchor, forward = structure_rng.choice(choices)
    new, op = draw_neighbor(world_rng, revision["kind"], grid_step(anchor["value"]), forward=forward)
    changed = probability(new) != target["value"]
    if changed:
        target["value"] = probability(new)
        if op:
            revision["operation"] = op
    return target["statement_id"], changed


def alter_closing(episode, structure_rng, world_rng):
    paths = path_index(episode["messages"])
    eid, sid = structure_rng.choice(list(paths))
    event = next(e for e in episode["events"] if e["event_id"] == eid)
    source = next(s for s in episode["sources"] if s["source_id"] == sid)
    new = closing_report(world_rng, source["type"], event["state"])
    changed = probability(new) != event["closing_reports"][sid]
    if changed:
        fill_path(world_rng, paths[eid, sid], new)
        event["closing_reports"][sid] = probability(new)
    return paths[eid, sid][-1]["statement_id"], changed


def generate(level, seed, counterpart=None, *, episode_id=None, base_episode_id=None):
    """Return one complete evaluator-side episode. Inputs contain no model data.

    Counterparts may be reworded, padded, altered (closing), or altered_early
    (an interim edit if available). Both edits use schema kind 'altered'.
    Evaluation callers can supply opaque IDs from their private mapping.
    """
    if level not in LEVELS or type(seed) is not int:
        raise ValueError("expected L1, L2 or L3 and an integer seed")
    if counterpart not in (None, "reworded", "padded", "altered", "altered_early"):
        raise ValueError(f"unknown counterpart: {counterpart}")
    base_id = base_episode_id or f"{seed_for(level, seed, 'base-id'):064x}"[:24]
    if counterpart is None:
        public_id = episode_id or base_id
    else:
        public_id = episode_id or f"{seed_for(level, seed, counterpart + '-id'):064x}"[:24]
        if public_id == base_id:
            raise ValueError("a counterpart needs its own episode ID")
    sources, events, messages, questions = structure(level, seed_for(level, seed, "structure"))
    episode = dict(schema=1, episode_id=public_id, level=level, counterpart=None,
                   sources=sources, events=events, messages=messages, questions=questions)
    populate(episode, Random(seed_for(level, seed, "world")))
    if counterpart:
        kind = "altered" if counterpart == "altered_early" else counterpart
        metadata = {"kind": kind, "base_episode_id": base_id}
        episode["counterpart"] = metadata
        structure_rng = Random(seed_for(level, seed, counterpart + "-structure"))
        if kind == "padded":
            pad(episode, structure_rng)
        elif kind == "altered":
            edit = alter_early if counterpart == "altered_early" else alter_closing
            world_rng = Random(seed_for(level, seed, counterpart + "-world"))
            metadata["changed_statement_id"], metadata["changed"] = edit(episode, structure_rng, world_rng)
        # Reworded episodes diverge at rendering (W4); semantic records agree.
    materialize_keys(episode)
    return episode


def counts(episode):
    """Report observed W3 structure and question coverage at the visible cutoff."""
    statement_kinds = ("forecast", "absolute_revision", "relative_revision", "withdrawal")
    kinds = Counter(dict.fromkeys((*statement_kinds, "hearsay", "unrelated", "closure", "resolution"), 0))
    deciding_kinds = Counter(dict.fromkeys(statement_kinds, 0))
    distances = Counter()
    history = Counter()
    heard = set()
    statements = {}
    questions = defaultdict(list)
    for q in episode["questions"]:
        questions[q["after_message_index"]].append(q)
    participants = {e["event_id"]: e["participants"] for e in episode["events"]}
    restored = with_hearsay = all_history = any_history = 0
    for m in episode["messages"]:
        kinds[m["kind"]] += 1
        if "statement_id" in m:
            statements[m["statement_id"]] = m
        elif m["kind"] == "resolution":
            history.update(participants[m["event_id"]])
        elif m["kind"] == "hearsay":
            heard.add((m["event_id"], m["subject_id"]))
        for q in questions[m["index"]]:
            if q["kind"] == "tracking":
                deciding = statements[q["deciding_statement_id"]]
                deciding_kinds[deciding["kind"]] += 1
                distances[m["index"] - deciding["index"]] += 1
                restored += q["depends_on_withdrawal"]
                with_hearsay += (q["event_id"], q["source_id"]) in heard
            else:
                records = [history[s] for s in participants[q["event_id"]]]
                all_history += all(records)
                any_history += any(records)
    return {
        "messages": len(episode["messages"]), "message_kinds": dict(sorted(kinds.items())),
        "multi_source_events": sum(len(p) >= 2 for p in participants.values()),
        "questions": dict(Counter(q["kind"] for q in episode["questions"])),
        "tracking_deciding_kinds": dict(sorted(deciding_kinds.items())),
        "tracking_distance_in_messages": dict(sorted(distances.items())),
        "tracking_depends_on_withdrawal": restored, "tracking_with_hearsay": with_hearsay,
        "truth_all_sources_have_history": all_history, "truth_any_source_has_history": any_history,
    }
