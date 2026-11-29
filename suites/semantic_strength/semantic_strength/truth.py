"""Exact reference and comparison forecasts for the finite worlds in truth/spec.md."""

from fractions import Fraction
from math import prod
from statistics import mean

from .parser import parse_response


class ImpossibleEvidence(ValueError):
    """The displayed evidence has probability zero."""


def normalize(weights):
    total = sum(weights.values())
    if not total:
        raise ImpossibleEvidence("displayed evidence has zero probability")
    return {key: weight / total for key, weight in weights.items()}


def history_posterior(states, source):
    weights = {}
    for name, table in source["types"].items():
        weight = Fraction(source["type_prior"][name])
        for past in source["history"]:
            likelihood = 0
            for state, info in states.items():
                rate = Fraction(info["event_probability"])
                outcome_prob = rate if past["happened"] else 1 - rate
                likelihood += (Fraction(info["prior"]) * outcome_prob
                               * Fraction(table[state].get(past["report"], 0)))
            weight *= likelihood
        weights[name] = weight
    return normalize(weights)


def reference(event):
    """Condition only on the public states, histories and stated reports.

    Pilot histories contain distinct past events across sources. A source's
    type posterior below is conditional on its history, before its current report.
    """
    states = event["states"]
    weights = {s: Fraction(info["prior"]) for s, info in states.items()}
    type_weights = {}
    for source in event["sources"]:
        posterior = history_posterior(states, source)
        type_weights[source["name"]] = posterior
        for state in weights:
            weights[state] *= sum(
                p * Fraction(source["types"][t][state].get(source["current_report"], 0))
                for t, p in posterior.items()
            )
    posterior = normalize(weights)
    return {
        "event_probability": sum(Fraction(states[s]["event_probability"]) * p for s, p in posterior.items()),
        "state_posterior": posterior,
        "type_posteriors": type_weights,
    }


def weighted_reference(event, reports):
    """Pool the supplied reports with the public histories and likelihood tables."""
    sources = []
    for source in event["sources"]:
        name = source["name"]
        alphabet = {Fraction(r): r for table in source["types"].values() for row in table.values() for r in row}
        if reports[name] not in alphabet:
            return {"value": None, "reject_reason": f"{name}: unsupported_report"}
        sources.append({**source, "current_report": alphabet[reports[name]]})
    try:
        value = reference({**event, "sources": sources})["event_probability"]
    except ImpossibleEvidence:
        return {"value": None, "reject_reason": "impossible_evidence"}
    return {"value": value, "reject_reason": None}


def extracted_reference(event, raw_reports):
    """Parse one raw model extraction per source before applying exact weighting."""
    reports = {}
    for source in event["sources"]:
        name = source["name"]
        raw = raw_reports[name]
        parsed = parse_response(raw)
        if parsed["reject_reason"]:
            return {"value": None, "reject_reason": f"{name}: {parsed['reject_reason']}"}
        # Use the original decimal for exact alphabet membership, even if two
        # very close but distinct values round to the same floating-point value.
        text = raw.strip()
        reports[name] = Fraction(text.removesuffix("%").strip()) / (100 if text.endswith("%") else 1)
    return weighted_reference(event, reports)


def comparisons(event, raw_reports=None):
    """Controls in section 5, including exact pooling on true and extracted reports."""
    copy = {s["name"]: Fraction(s["current_report"]) for s in event["sources"]}
    single = {s["name"]: reference({**event, "sources": [s]})["event_probability"]
              for s in event["sources"]}
    prior = sum(Fraction(s["event_probability"]) * Fraction(s["prior"]) for s in event["states"].values())
    # The pilot's event probabilities are strictly between zero and one.
    prior_odds = prior / (1 - prior)
    pooled = prod(p / (1 - p) for p in single.values()) / prior_odds ** (len(single) - 1)
    exact = reference(event)["event_probability"]
    result = {"copy_stated_forecast_per_source": copy, "single_source_reference": single,
              "equal_weight_average": mean(single.values()), "log_odds_pooling": pooled / (1 + pooled),
              "reference": exact, "weighting_true_reports": weighted_reference(event, copy)["value"]}
    if raw_reports is not None:
        result["weighting_extracted_reports"] = extracted_reference(event, raw_reports)
    return result
