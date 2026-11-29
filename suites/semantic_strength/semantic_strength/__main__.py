"""Run from suites/semantic_strength with python -m semantic_strength --help."""

import argparse
import json
from pathlib import Path

from .draws import read_jsonl
from .replay import replay
from .score import score


def main():
    parser = argparse.ArgumentParser(description="Score recorded experiment 9 draws (offline).")
    parser.add_argument("--key", required=True, type=Path, help="extraction key.jsonl")
    parser.add_argument("--draws", required=True, type=Path, help="completed draws.jsonl")
    parser.add_argument("--journal", type=Path, help="resume recorded draws into this JSONL journal")
    parser.add_argument("--bootstrap-samples", type=int, default=0, help="paired family bootstrap resamples")
    parser.add_argument("--seed", type=int, default=0, help="bootstrap seed")
    args = parser.parse_args()
    try:
        with args.key.open(encoding="utf-8") as stream:
            key = read_jsonl(stream)
        with args.draws.open(encoding="utf-8") as stream:
            draws = read_jsonl(stream)
        report = {"runs": score(key, draws, bootstrap_samples=args.bootstrap_samples, seed=args.seed),
                  "provider_calls": 0}
        if args.journal:
            if args.journal.resolve() in {args.key.resolve(), args.draws.resolve()}:
                parser.error("choose a journal separate from the inputs")
            _, report["newly_recorded"] = replay(draws, args.journal)
        print(json.dumps(report, allow_nan=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
