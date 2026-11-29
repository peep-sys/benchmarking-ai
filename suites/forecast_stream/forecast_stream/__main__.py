"""Generate, serve and score forecast stream episodes."""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from .generator import counts, generate
from .pooled import pool
from .scoring import compare_pair, json_number, question_rows, reference_key, report
from .server import EpisodeSession, from_mapping, serve, transcript_answers
from .structure import LEVELS


def read_json(path):
    return json.loads(Path(path).read_text())


def evaluator(parser):
    parser.add_argument("--mapping", required=True, help="evaluator JSON mapping opaque IDs to generation parameters")
    parser.add_argument("--episode", required=True)
    parser.add_argument("--briefing", type=Path, help="Charlie's briefing file; defaults to the W1 draft")


def scored_input(episode, bank, session, transcript, key):
    return question_rows(episode, transcript_answers(transcript, session), read_json(key) if key else None, bank)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    gen = commands.add_parser("generate", help="write evaluator records or counts")
    gen.add_argument("--level", required=True, choices=LEVELS)
    gen.add_argument("--seed", required=True, type=int)
    gen.add_argument("--counterpart", choices=["reworded", "padded", "altered", "altered_early"])
    gen.add_argument("--counts", action="store_true")
    server = commands.add_parser("serve", help="serve one text-only session or resume its transcript")
    evaluator(server)
    server.add_argument("--transcript", type=Path, required=True)
    refs = commands.add_parser("references", help="prepare evaluator references for standard-library scoring")
    evaluator(refs)
    scorer = commands.add_parser("score", help="score a complete or interrupted session")
    evaluator(scorer)
    scorer.add_argument("--transcript", required=True)
    scorer.add_argument("--key", help="prepared references; otherwise compute them")
    pair = commands.add_parser("pair", help="compare a base and counterpart by stable question ID")
    evaluator(pair)
    pair.add_argument("--transcript", required=True, help="counterpart transcript")
    pair.add_argument("--base-transcript", required=True)
    pair.add_argument("--key")
    pair.add_argument("--base-key")
    pooled = commands.add_parser("pool", help="pool a level and bootstrap whole base-episode families")
    pooled.add_argument("--mapping", required=True)
    pooled.add_argument("--manifest", required=True)
    pooled.add_argument("--seed", type=int, required=True, help="bootstrap seed")
    pooled.add_argument("--briefing", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "generate":
            episode = generate(args.level, args.seed, args.counterpart)
            result = counts(episode) if args.counts else episode
        elif args.command == "pool":
            briefing = args.briefing.read_text() if args.briefing else None
            result = pool(args.mapping, args.manifest, args.seed, briefing)
        else:
            episode, bank = from_mapping(args.mapping, args.episode)
            briefing = args.briefing.read_text() if args.briefing else None
            session = EpisodeSession(episode, bank, briefing)
            if args.command == "serve":
                serve(session, args.transcript, sys.stdin, sys.stdout)
                return
            if args.command == "references":
                result = reference_key(episode)
            else:
                rows = scored_input(episode, bank, session, args.transcript, args.key)
                if args.command == "score":
                    result = report(rows)
                else:
                    counterpart = episode["counterpart"]
                    if not counterpart:
                        raise ValueError("pair requires a counterpart episode")
                    base, base_bank = from_mapping(args.mapping, counterpart["base_episode_id"])
                    if base["counterpart"] or base["level"] != episode["level"]:
                        raise ValueError("invalid base mapping")
                    base_session = EpisodeSession(base, base_bank, briefing)
                    base_rows = scored_input(base, base_bank, base_session, args.base_transcript, args.base_key)
                    result = compare_pair(base_rows, rows, counterpart["kind"])
    except (KeyError, ValueError, OSError, sqlite3.Error) as error:
        parser.error(str(error))
    print(json.dumps(result, default=json_number, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
