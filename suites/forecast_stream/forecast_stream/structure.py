"""Seeded structure, message ordering and question placement, independent of the world."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from random import Random


@dataclass(frozen=True)
class Level:
    sources: int
    events: int
    participants: tuple
    path_lengths: tuple
    open_limit: int
    max_lag: int
    hearsay_pct: int
    unrelated_pct: int
    min_multi: int
    min_withdrawals: int
    min_relative: int
    withdrawal_questions: int
    relative_questions: int


LEVELS = {
    "L1": Level(3, 6, (1, 2, 2, 3), (1, 2), 2, 4, 0, 10, 4, 0, 0, 0, 0),
    "L2": Level(6, 20, (1, 2, 2, 3), (1, 2, 3, 3), 4, 12, 5, 25, 13, 5, 0, 5, 0),
    "L3": Level(10, 60, (1, 2, 2, 2, 3, 3, 3, 4), (1, 2, 2, 2, 3, 3, 3, 4), 8, 30, 10, 30, 45, 18, 60, 15, 15),
}

# Names and event topics come from Charlie's approved settings. Distinguish
# recurring instances even when several events about the same topic overlap.
SPEAKERS = [
    ("Tomas", "the mechanic"), ("Ms. Okafor", "the head teacher"),
    ("Ravi", "the harbour clerk"), ("Lena", "the baker"),
    ("Priya", "the office manager"), ("Dr. Hale", "the vet"),
    ("Coach Bryn", "the coach"), ("Marta", "the roofer"),
    ("Councillor Wren", "the councillor"), ("Noor", "the team lead"),
]
TOPICS = [
    ("repairs", "the replacement part arrives by Thursday", "the part"),
    ("school", "sports day goes ahead on Saturday", "sports day"),
    ("transport", "the morning ferry sails on time", "the ferry"),
    ("bakery", "the wedding cake is finished by Friday evening", "the cake"),
    ("office", "the internet is connected by Monday morning", "the connection"),
    ("veterinary", "the dog needs no further operation", "the follow-up"),
    ("sport", "the home team wins on Sunday", "the match"),
    ("building", "the roof repair is finished before the rain", "the roof repair"),
    ("council", "the bypass proposal passes at the vote", "the vote"),
    ("software", "the update ships by the end of the month", "the release"),
]


PLACES = ("Alderwick", "Brackenford", "Cedar Vale", "Dunmere", "Elmbridge", "Foxhaven")


def draw_kinds(rng, level):
    kinds = ["forecast"]
    for _ in range(rng.choice(level.path_lengths) - 1):
        choices = ["absolute_revision"]
        if level.min_relative:
            choices.append("relative_revision")
        if level.min_withdrawals and kinds[-1] in ("relative_revision", "absolute_revision"):
            choices.append("withdrawal")
        kinds.append(rng.choice(choices))
    return kinds


def draw_events(rng, level, sources):
    events, paths, lags = [], {}, {}
    topics = rng.sample(TOPICS, len(TOPICS))
    for i in range(level.events):
        eid = f"e{i+1:03}"
        topic, description, alias = topics[i % len(topics)]
        place = PLACES[i // len(topics)]
        participants = rng.sample(sources, rng.choice(level.participants))
        events.append(dict(event_id=eid, topic=topic, description=f"In {place}, {description}",
                           short_name=f"{alias} in {place}", participants=participants))
        lags[eid] = rng.randint(0, level.max_lag)
        for sid in participants:
            paths[eid, sid] = draw_kinds(rng, level)
    return events, paths, lags


def draw_hearsay(rng, sources, live_paths, allow_stale):
    earlier = [key for key, path in live_paths.items() if len(path) >= 2]
    stale = bool(allow_stale and earlier and rng.getrandbits(1))
    eid, subject = rng.choice(earlier if stale else list(live_paths))
    # Adjacent standing forecasts differ even when the second is a withdrawal.
    # Choosing the previous statement needs no access to world-stream values.
    quoted = live_paths[eid, subject][-2 if stale else -1]
    return dict(kind="hearsay", event_id=eid, subject_id=subject,
                reporter_id=rng.choice([s for s in sources if s != subject]),
                quoted_statement_id=quoted, current_at_time=not stale)


def draw_order(rng, level, sources, events, paths, lags):
    """Reserve a resolution's exact slot when placing its closure.

    Statement paths are interleaved across a bounded window of active events.
    Filler can occupy a slot between closure and resolution. If a deadline
    collision prevents completion, the caller can retry the interleaving.
    """
    # Shuffle the multiset of speakers within each event; each speaker keeps
    # their own path order. Events have their own ready queues.
    queues = {}
    for event in events:
        eid = event["event_id"]
        speakers = [s for s in event["participants"] for _ in paths[eid, s]]
        rng.shuffle(speakers)
        queues[eid] = speakers

    core = sum(map(len, paths.values())) + 2 * len(events)
    core_pct = 100 - level.hearsay_pct - level.unrelated_pct
    hearsay = round(Fraction(core * level.hearsay_pct, core_pct))
    unrelated = round(Fraction(core * level.unrelated_pct, core_pct))
    total = core + hearsay + unrelated
    pending = list(queues)
    rng.shuffle(pending)
    active = []
    due = {}
    live_paths = {}
    messages = []
    n_statements = 0

    for index in range(1, total + 1):
        if index in due:
            eid = due.pop(index)
            record = dict(kind="resolution", event_id=eid)
            live_paths = {key: path for key, path in live_paths.items() if key[0] != eid}
        else:
            while pending and len(active) < level.open_limit:
                active.append(pending.pop())
            ready = [e for e in active if queues[e] or
                     (index + lags[e] + 1 <= total and index + lags[e] + 1 not in due)]
            # Leave a small reserve for late resolutions, especially at L1.
            tail_reserve = min((level.max_lag + 3) // 4, unrelated)
            weights = [sum(len(queues[e]) + 1 for e in ready),
                       max(0, unrelated - tail_reserve), hearsay if live_paths else 0]
            if not any(weights):
                if not unrelated:
                    return None
                choice = "unrelated"
            else:
                choice = rng.choices(("core", "unrelated", "hearsay"), weights=weights)[0]
            if choice == "unrelated":
                unrelated -= 1
                record = dict(kind=choice, speaker_id=rng.choice([None, *sources]),
                              contains_number=bool(level.hearsay_pct and rng.getrandbits(1)))
            elif choice == "hearsay":
                hearsay -= 1
                record = draw_hearsay(rng, sources, live_paths, allow_stale=level.min_relative > 0)
            else:
                eid = rng.choice(ready)
                if queues[eid]:
                    sid = queues[eid].pop()
                    emitted = live_paths.setdefault((eid, sid), [])
                    n_statements += 1
                    stid = f"st{n_statements:04}"
                    record = dict(kind=paths[eid, sid][len(emitted)], event_id=eid,
                                  source_id=sid, statement_id=stid)
                    emitted.append(stid)
                else:
                    active.remove(eid)
                    due[index + lags[eid] + 1] = eid
                    record = dict(kind="closure", event_id=eid)
        record.update(index=index, message_id=f"m{index:04}")
        messages.append(record)
    return messages


def draw_questions(rng, level, messages):
    ends, closes, paths = {}, {}, defaultdict(list)
    for m in messages:
        if m["kind"] == "resolution":
            ends[m["event_id"]] = m["index"]
        elif m["kind"] == "closure":
            closes[m["event_id"]] = m["index"]
        elif "statement_id" in m:
            paths[m["event_id"], m["source_id"]].append(m)
    questions = [dict(kind="truth", event_id=e, after_message_index=rng.randrange(i, ends[e]))
                 for e, i in closes.items()]
    pools = defaultdict(list)
    for (eid, sid), path in paths.items():
        restored = False
        for i, m in enumerate(path):
            kind = m["kind"]
            restored = kind == "withdrawal" or (kind == "relative_revision" and restored)
            pool = "restored" if restored else "relative" if kind == "relative_revision" else "other"
            end = path[i+1]["index"] if i+1 < len(path) else ends[eid]
            pools[pool].append((m, restored, end))
    quotas = {"restored": level.withdrawal_questions, "relative": level.relative_questions,
              "other": level.events - level.withdrawal_questions - level.relative_questions}
    for name, n in quotas.items():
        if len(pools[name]) < n:
            return None
        for m, restored, end in rng.sample(pools[name], n):
            questions.append(dict(kind="tracking", event_id=m["event_id"], source_id=m["source_id"],
                                  deciding_statement_id=m["statement_id"], depends_on_withdrawal=restored,
                                  after_message_index=rng.randrange(m["index"], end)))
    questions.sort(key=lambda q: q["after_message_index"])
    for i, q in enumerate(questions, 1):
        q["question_id"] = f"q-{i:04}"
    return questions


def structure(level_name, structure_seed):
    level = LEVELS[level_name]
    attempt = 0
    while True:
        rng = Random(structure_seed + attempt)
        attempt += 1
        sources = [dict(source_id=f"s{i:02}", name=n, role=r)
                   for i, (n, r) in enumerate(rng.sample(SPEAKERS, level.sources), 1)]
        ids = [s["source_id"] for s in sources]
        events, paths, lags = draw_events(rng, level, ids)
        counts = Counter(kind for path in paths.values() for kind in path)
        if (sum(len(e["participants"]) > 1 for e in events) < level.min_multi
                or counts["withdrawal"] < level.min_withdrawals
                or counts["relative_revision"] < level.min_relative):
            continue
        # Retry the ordering with the same uniformly drawn delays. Discarding
        # every collision along with its delays would favor short intervals.
        for _ in range(100):
            messages = draw_order(rng, level, ids, events, paths, lags)
            if messages is None:
                continue
            questions = draw_questions(rng, level, messages)
            if questions is not None:
                return sources, events, messages, questions
            break  # A question quota needs a different mix of statement kinds.
