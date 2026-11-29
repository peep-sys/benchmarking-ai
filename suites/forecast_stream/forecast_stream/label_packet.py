"""Build W5 blind items and a separately held answer key from development seeds."""

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from random import Random

from .generator import generate
from .renderer import FORMATS, frame_bank, render


def eligible_formats(family):
    if family in ("forecast", "absolute_revision", "hearsay"):
        return FORMATS
    if family == "relative_revision":
        return ("operation", "operation_words")
    if family == "unrelated_number":
        return ("integer", "integer_words")
    return (None,)


def packets(bank, seed):
    rng = Random(seed)
    wanted = {(frame, fmt) for family, frames in bank.items() for frame, _ in frames
              for fmt in eligible_formats(family)}
    examples, population = {}, []
    for offset in range(100):
        for level in ("L1", "L2", "L3"):
            episode = generate(level, seed + offset)
            sources = {s["source_id"]: s["name"] for s in episode["sources"]}
            events = {e["event_id"]: e["description"] for e in episode["events"]}
            history, intros = defaultdict(list), {}
            for m, row in zip(episode["messages"], render(episode, bank), strict=True):
                eid = m.get("event_id")
                current = (m["index"], row["text"])
                if m.get("source_id") and level == "L3":
                    intros.setdefault(m["source_id"], current)
                # Earlier statements on this event resolve revisions, withdrawals
                # and short names. Other-event introductions identify roles.
                context = sorted(set(history[eid] + list(intros.values())) - {current}) if eid else []
                public = dict(context=[s for _, s in context], message=row["text"])
                sid = m.get("source_id") or m.get("reporter_id") or m.get("speaker_id")
                key = dict(speaker=sources.get(sid), event=events.get(eid), kind=m["kind"],
                           value=m.get("value"), quoted_source=sources.get(m.get("subject_id")),
                           outcome=m.get("outcome"), operation=m.get("operation"))
                item = public, key
                examples.setdefault((row["frame"], row["number_format"]), item)
                if offset < 3:
                    population.append(item)
                if eid:
                    history[eid].append(current)
        if offset >= 2 and examples.keys() >= wanted:
            break
    else:
        raise ValueError("frame and format coverage incomplete")
    items = [examples[k] for k in sorted(wanted)] + rng.sample(population, 100)
    rng.shuffle(items)
    return items


def write_packet(folder, keyfile, private=None, seed=409):
    bank = frame_bank(private)
    items = packets(bank, seed)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    public, secret = [], []
    for i, (item, key) in enumerate(items, 1):
        qid = f"item-{i:04}"
        public.append(json.dumps(dict(item_id=qid, **item), ensure_ascii=False))
        secret.append(json.dumps(dict(item_id=qid, **key), ensure_ascii=False))
    data = ("\n".join(secret) + "\n").encode()
    Path(keyfile).write_bytes(data)
    (folder / "items.jsonl").write_text("\n".join(public) + "\n")
    (folder / "records.sha256").write_text(hashlib.sha256(data).hexdigest() + "\n")
    return len(items)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--items-dir", type=Path, required=True)
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--private-frames", type=Path)
    args = parser.parse_args()
    print(write_packet(args.items_dir, args.key, args.private_frames))
