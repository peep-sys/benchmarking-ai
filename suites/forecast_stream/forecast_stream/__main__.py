"""Command-line entry point for the evaluator-side development generator."""

import argparse
import json

from .generator import counts, generate
from .structure import LEVELS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    gen = commands.add_parser("generate", help="write private episode records or aggregate counts to stdout")
    gen.add_argument("--level", required=True, choices=LEVELS)
    gen.add_argument("--seed", required=True, type=int)
    gen.add_argument("--counterpart", choices=["reworded", "padded", "altered", "altered_early"])
    gen.add_argument("--counts", action="store_true")
    args = parser.parse_args()
    try:
        episode = generate(args.level, args.seed, args.counterpart)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(counts(episode) if args.counts else episode, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
