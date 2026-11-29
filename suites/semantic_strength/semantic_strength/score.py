"""Extraction scores for complete five-draw runs. All errors are in percentage points."""

import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from itertools import combinations
from statistics import fmean, median

from .draws import METHOD_DRAWS, attempt_count, index_draws, planned_draws, read_jsonl
from .parser import parse_response

VARIANTS = {"base", "paraphrase", "irrelevant_context", "revision"}


def validate_key(keys):
    items = set()
    families = defaultdict(dict)
    for row in keys:
        item, family, variant = (row[k] for k in ("item_id", "family_id", "variant"))
        if item in items or variant in families[family]:
            raise ValueError(f"duplicate item or family variant: {item}")
        if row["tier"] not in {"A", "B"} or variant not in VARIANTS:
            raise ValueError(f"{item}: unknown tier or variant")
        if type(row["expected"]) not in (int, float) or not 0 <= row["expected"] <= 1:
            raise ValueError(f"{item}: expected probability outside [0, 1]")
        items.add(item)
        families[family][variant] = row
    if not families:
        raise ValueError("empty answer key")
    for family, variants in families.items():
        if variants.keys() != VARIANTS or len({r["tier"] for r in variants.values()}) != 1:
            raise ValueError(f"{family}: expected four distinct variants in one tier")
        for variant in ("paraphrase", "irrelevant_context"):
            if variants[variant]["expected"] != variants["base"]["expected"]:
                raise ValueError(f"{family}: target changes on {variant}")


def average(values):
    return fmean(values) if values else None


def metric_values(row, base, method):
    answer = row["answers"][method]
    if answer is None:
        return {}
    scores = {"extraction_error": 100 * abs(answer - row["expected"])}
    base_answer = base["answers"][method]
    if base_answer is None:
        return scores
    change = answer - base_answer
    if row["variant"] in {"paraphrase", "irrelevant_context"}:
        scores[row["variant"] + "_gap"] = 100 * abs(change)
    elif row["variant"] == "revision":
        target_change = row["expected"] - base["expected"]
        scores["revision_change_error"] = 100 * abs(change - target_change)
    return scores


def bootstrap_interval(family_values, samples, seed):
    """Percentile interval for the item-weighted mean; sample entire eligible families."""
    if not samples or len(family_values) < 2:
        return None
    groups = [(sum(values), len(values)) for _, values in sorted(family_values.items())]
    rng = random.Random(seed)
    means = []
    for _ in range(samples):
        sample = rng.choices(groups, k=len(groups))
        means.append(sum(total for total, _ in sample) / sum(n for _, n in sample))
    means.sort()
    return [means[math.ceil(samples * p) - 1] for p in (0.025, 0.975)]


def metric_summary(rows, metric, samples, seed):
    common = [r for r in rows if all(metric in r["scores"][m] for m in METHOD_DRAWS)]
    per_item = {}
    means = {}
    total_families = len({row["family_id"] for row in rows})
    for method in METHOD_DRAWS:
        values = {r["item_id"]: r["scores"][method].get(metric) for r in rows}
        available = [x for x in values.values() if x is not None]
        per_item[method] = values
        means[method] = {
            "n_usable": len(available), "mean_over_usable": average(available),
            "n_common": len(common), "mean_over_common": average([values[r["item_id"]] for r in common]),
        }
    comparisons = []
    for left, right in combinations(METHOD_DRAWS, 2):
        by_family = defaultdict(list)
        for row in common:
            diff = row["scores"][left][metric] - row["scores"][right][metric]
            by_family[row["family_id"]].append(diff)
        comparisons.append({
            "left": left, "right": right,
            "mean_difference_pp": average([v for values in by_family.values() for v in values]),
            "eligible_families": len(by_family), "total_families": total_families,
            "family_bootstrap_95_pp": bootstrap_interval(by_family, samples, seed),
        })
    return per_item, means, {"total": len(rows), "common_eligible": len(common), "comparisons": comparisons}


def summarize(rows, samples, seed):
    populations = {
        "extraction_error": rows,
        "paraphrase_gap": [r for r in rows if r["variant"] == "paraphrase"],
        "irrelevant_context_gap": [r for r in rows if r["variant"] == "irrelevant_context"],
        "revision_change_error": [r for r in rows if r["variant"] == "revision"],
    }
    summary = {"metric_means": {}, "paired_differences": {},
               "extraction_error": {}, "invariance_gap": {}, "revision_change_error": {}}
    values = {}
    means = summary["metric_means"]
    for name, population in populations.items():
        values[name], means[name], summary["paired_differences"][name] = metric_summary(
            population, name, samples, seed)

    # Preserve the case-level tables consumed by the original fixture.
    total_families = len(populations["revision_change_error"])
    for method in METHOD_DRAWS:
        ext = means["extraction_error"][method]
        summary["extraction_error"][method] = {
            "per_item": values["extraction_error"][method],
            "n_answered": ext["n_usable"], "mean_over_answered": ext["mean_over_usable"],
            "n_common": ext["n_common"], "mean_over_common": ext["mean_over_common"],
        }
        summary["invariance_gap"][method] = {
            "per_item": values["paraphrase_gap"][method] | values["irrelevant_context_gap"][method],
            "usable_families": {v: means[v + "_gap"][method]["n_usable"]
                                for v in ("paraphrase", "irrelevant_context")},
            "total_families": total_families,
        }
        summary["revision_change_error"][method] = {
            "per_item": values["revision_change_error"][method],
            "usable_families": means["revision_change_error"][method]["n_usable"],
            "total_families": total_families,
        }
    summary["answers"] = {m: {r["item_id"]: r["answers"][m] for r in rows} for m in METHOD_DRAWS}
    summary["coverage"] = {m: {"answered": summary["extraction_error"][m]["n_answered"],
                                "total": len(rows)} for m in METHOD_DRAWS}
    summary["common_items"] = [r["item_id"] for r in rows if None not in r["answers"].values()]
    return summary


def score(keys, draws, *, bootstrap_samples=0, seed=0):
    """Score all model/config runs against one key. Reject missing or unexpected draws."""
    keys = list(keys)
    validate_key(keys)
    if type(bootstrap_samples) is not int or bootstrap_samples < 0:
        raise ValueError("bootstrap_samples must be a nonnegative integer")
    indexed = index_draws(draws)
    runs = defaultdict(dict)
    for draw, record in indexed.items():
        runs[draw.model, draw.config_id][draw] = record
    if not runs:
        raise ValueError("no draws to score")
    results = []
    for (model, config_id), records in sorted(runs.items()):
        schedule = planned_draws([k["item_id"] for k in keys], model, config_id)
        missing = set(schedule) - records.keys()
        extra = records.keys() - set(schedule)
        if missing or extra:
            raise ValueError(f"{model}/{config_id}: {len(missing)} missing and {len(extra)} unexpected draws")
        answers = defaultdict(dict)
        rejections = Counter()
        rejected_draws = {}
        for draw, record in records.items():
            parsed = parse_response(record["raw_text"])
            answers[draw.item_id][draw.wording, draw.replicate] = parsed["value"]
            if parsed["reject_reason"]:
                rejected_draws[draw.draw_id] = parsed["reject_reason"]
                rejections[parsed["reject_reason"]] += 1
        rows = []
        for key in keys:
            estimates = {}
            for method, slots in METHOD_DRAWS.items():
                values = [answers[key["item_id"]][slot] for slot in slots]
                estimates[method] = None if None in values else median(values)
            rows.append({**key, "answers": estimates})
        bases = {r["family_id"]: r for r in rows if r["variant"] == "base"}
        for row in rows:
            row["scores"] = {m: metric_values(row, bases[row["family_id"]], m) for m in METHOD_DRAWS}
        results.append({
            **summarize(rows, bootstrap_samples, seed),
            "model": model, "config_id": config_id,
            "method_draws": {m: [list(slot) for slot in slots] for m, slots in METHOD_DRAWS.items()},
            "by_tier": {t: summarize([r for r in rows if r["tier"] == t], bootstrap_samples, seed)
                        for t in sorted({r["tier"] for r in rows})},
            "total_draw_count": len(records), "valid_draw_count": len(records) - len(rejected_draws),
            "reject_counts": dict(rejections), "rejected_draws": rejected_draws,
            "invalid_rate": len(rejected_draws) / len(records),
            "cost": {"actual_calls": sum(map(attempt_count, records.values())),
                     "calls_if_run_alone": {m: len(rows) * len(slots) for m, slots in METHOD_DRAWS.items()}},
        })
    return results

def score_files(draws_path, key_path, *, bootstrap_samples=0, seed=0):
    """Return the report for a single model/config from two JSONL files."""
    with Path(draws_path).open(encoding="utf-8") as stream:
        draws = read_jsonl(stream)
    with Path(key_path).open(encoding="utf-8") as stream:
        keys = read_jsonl(stream)
    runs = score(keys, draws, bootstrap_samples=bootstrap_samples, seed=seed)
    if len(runs) != 1:
        raise ValueError("score_files expects a single model/config run")
    return runs[0]
