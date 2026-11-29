"""Discrete source likelihoods and backwards statement paths (world spec §§3–4)."""

from collections import defaultdict

# Internal values count steps of five percentage points.
GRID = range(1, 20)
PEAKS = {
    "careful": (2, 6, 10, 14, 18),
    "overconfident": (1, 4, 10, 16, 19),
    "hedger": (6, 8, 10, 12, 14),
    "contrary": (18, 14, 10, 6, 2),
}


def probability(step):
    return f"0.{5 * step:02}"


def likelihood_weights(peak):
    row = [1] * len(GRID)
    for offset, weight in zip(range(-2, 3), (1, 2, 4, 2, 1)):
        cell = min(19, max(1, peak + offset))
        row[cell - 1] += 19 * weight
    return row


def closing_report(rng, kind, state):
    if kind == "uninformative":
        return rng.choice(GRID)
    ticket = rng.randrange(209)
    for step, weight in zip(GRID, likelihood_weights(PEAKS[kind][state - 1])):
        ticket -= weight
        if ticket < 0:
            return step
    raise AssertionError("likelihood row must sum to 209")


def relative_transitions():
    forward, backward = defaultdict(list), defaultdict(list)
    for start in GRID:
        choices = [(start + d, {"op": "raise_points", "points": d * 5}) for d in range(1, 5)]
        choices.extend((start - d, {"op": "lower_points", "points": d * 5}) for d in range(1, 5))
        if start % 2 == 0:
            choices.append((start // 2, {"op": "halve"}))
        choices.append((start * 2, {"op": "double"}))
        for end, op in choices:
            if end in GRID:
                forward[start].append((end, op))
                backward[end].append((start, op))
    return forward, backward


SUCCESSORS, PREDECESSORS = relative_transitions()


def draw_neighbor(rng, kind, value, *, forward):
    if kind == "relative_revision":
        neighbors = SUCCESSORS if forward else PREDECESSORS
        step, operation = rng.choice(neighbors[value])
        return step, operation.copy()
    choices = [u for u in GRID if 0 < abs(u - value) <= 6]
    return rng.choice(choices), None


def fill_path(rng, path, closing):
    """Mutate the records in path order, conditioning on the final report."""
    i = len(path) - 1
    value = closing
    while i:
        record = path[i]
        record["value"] = probability(value)
        if record["kind"] == "withdrawal":
            revision = path[i - 1]
            interim, op = draw_neighbor(rng, revision["kind"], value, forward=True)
            revision["value"] = probability(interim)
            if op:
                revision["operation"] = op
            record["withdraws"] = revision["statement_id"]
            i -= 2
        else:
            value, op = draw_neighbor(rng, record["kind"], value, forward=False)
            if op:
                record["operation"] = op
            i -= 1
    path[0]["value"] = probability(value)
