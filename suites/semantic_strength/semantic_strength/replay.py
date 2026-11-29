"""Resume a draw schedule using an append-only JSONL journal."""

import fcntl
import json
import os
from contextlib import contextmanager
from pathlib import Path

from .draws import index_draws, read_jsonl, validate_record


@contextmanager
def open_journal(path):
    with Path(path).open("a+b") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        stream.seek(0)
        data = stream.read()
        if data and not data.endswith(b"\n"):
            # Recover an incomplete final append. A complete record in an
            # imported log might simply lack the terminating newline.
            start = data.rfind(b"\n") + 1
            try:
                json.loads(data[start:])
            except (ValueError, UnicodeDecodeError):
                stream.truncate(start)
            else:
                stream.write(b"\n")
            stream.flush()
        stream.seek(0)
        yield stream, index_draws(read_jsonl(stream))


def complete(schedule, stream, completed, obtain):
    count = 0
    for draw in schedule:
        if draw in completed:
            continue
        record = obtain(draw)
        if validate_record(record) != draw:
            raise ValueError(f"received another draw while awaiting {draw.draw_id}")
        stream.write((json.dumps(record, allow_nan=False) + "\n").encode("utf-8"))
        stream.flush()
        os.fsync(stream.fileno())
        completed[draw] = record
        count += 1
    return [completed[draw] for draw in schedule], count


def resume(schedule, journal, obtain):
    """Call obtain(Draw) per missing draw. Return ordered records and new draw count.

    Exceptions stop the run. Earlier completions, including rejected model text,
    survive restarts. Each caller holds the journal lock while collecting draws.
    """
    schedule = list(schedule)
    if len(schedule) != len(set(schedule)):
        raise ValueError("duplicate draw in schedule")
    with open_journal(journal) as (stream, completed):
        return complete(schedule, stream, completed, obtain)


def replay(records, journal):
    """Fill a journal from recorded responses, with zero provider calls."""
    source = index_draws(records)
    with open_journal(journal) as (stream, completed):
        for draw in source.keys() & completed.keys():
            if completed[draw] != source[draw]:
                raise ValueError(f"journal conflicts with recording: {draw.draw_id}")
        return complete(source, stream, completed, source.__getitem__)
