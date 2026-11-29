"""Run one fresh W8 reader through the server and publish its completed transcript."""

import argparse
import io
import json
import os
import subprocess
import sys
import tempfile
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

from .scoring import record_hash, reference_key
from .server import EpisodeSession, from_mapping, serve, transcript_answers

PRIVILEGED = {"key-reader": "tracking", "full-oracle": "full", "closed-event-learner": "learner"}
TEXT = ("last-number", "last-number-by-speaker")


def decimal_answer(value):
    value = Fraction(value)
    with localcontext() as ctx:
        ctx.prec = 40
        return format(Decimal(value.numerator)/Decimal(value.denominator), "f")


def adapter(episode, key, reader):
    if key["records_sha256"] != record_hash(episode):
        raise ValueError("reference key does not match episode")
    values = key[PRIVILEGED[reader]]
    return io.StringIO("".join(f'{q["question_id"]} {decimal_answer(values.get(q["question_id"], "1/2"))}\n'
                               for q in episode["questions"]))


def run_reference(episode, bank, briefing, target, reader=None, key=None, command=None):
    """Text readers receive only protocol lines; keyed readers use the evaluator adapter."""
    target = Path(target)
    if target.exists():
        raise FileExistsError(f"transcript already exists: {target}")
    if command is None and reader not in (*TEXT, *PRIVILEGED):
        raise ValueError("unknown reference reader")
    session = EpisodeSession(episode, bank, briefing)
    with tempfile.TemporaryDirectory(dir=target.parent) as folder:
        working = Path(folder) / "session.sqlite"
        if reader in PRIVILEGED:
            answers = adapter(episode, reference_key(episode) if key is None else key, reader)
            serve(session, working, answers, io.StringIO())
        else:
            argv = command or [sys.executable, "-B", "-m", "forecast_stream.number_readers", reader]
            with subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8") as agent:
                try:
                    serve(session, working, agent.stdout, agent.stdin)
                    agent.stdin.close()
                    if agent.wait():
                        raise ValueError("text reader exited unsuccessfully")
                finally:
                    if agent.poll() is None:
                        agent.kill()
        rows = transcript_answers(working, session)
        if len(rows) != len(episode["questions"]):
            raise ValueError(f"reference answered {len(rows)} of {len(episode['questions'])} questions")
        os.link(working, target)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mapping", type=Path, required=True)
    parser.add_argument("--episode", required=True)
    parser.add_argument("--transcript", type=Path, required=True)
    parser.add_argument("--briefing", type=Path)
    parser.add_argument("--key", type=Path)
    agent = parser.add_mutually_exclusive_group(required=True)
    agent.add_argument("--agent", choices=(*TEXT, *PRIVILEGED))
    agent.add_argument("--text-command", nargs=argparse.REMAINDER, help="reader executable and arguments (supply last)")
    args = parser.parse_args()
    if args.text_command == []:
        parser.error("expected a reader executable")
    try:
        episode, bank = from_mapping(args.mapping, args.episode)
        answers = run_reference(episode, bank, args.briefing.read_text() if args.briefing else None,
                                args.transcript, args.agent, json.loads(args.key.read_text()) if args.key else None,
                                args.text_command)
    except (BrokenPipeError, ValueError, OSError) as error:
        parser.error(str(error))
    print(f"{len(answers)} answers committed to {args.transcript}")


if __name__ == "__main__":
    main()
