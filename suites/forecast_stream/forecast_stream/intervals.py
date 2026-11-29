"""Paired percentile intervals for pooled sums and ratios of base-episode units."""

from fractions import Fraction
from math import lcm
from random import Random


def totals(rows):
    """Sufficient statistics. Each numerator / denominator is a pooled metric."""
    track = [r for r in rows if r["kind"] == "tracking"]
    truth = [r for r in rows if r["kind"] == "truth"]
    baseline = sum(r["baseline_loss"] for r in truth)

    def correct(group):
        return 100*sum(r["correct"] for r in group), len(group)

    return {
        "tracking_score": correct(track),
        "tracking_after_withdrawal": correct([r for r in track if r["depends_on_withdrawal"] == "true"]),
        "tracking_other": correct([r for r in track if r["depends_on_withdrawal"] == "false"]),
        "tracking_mean_error_points": (sum(r["error"] for r in track), len(track)),
        "tracking_coverage": (sum(r["valid"] for r in track), len(track)),
        "truth_skill": (100*(baseline-sum(r["loss"] for r in truth)), baseline),
        "learner_skill": (100*(baseline-sum(r["learner_loss"] for r in truth)), baseline),
        "truth_coverage": (sum(r["valid"] for r in truth), len(truth)),
        "brier_agent": (sum(r["brier_agent"] for r in truth), len(truth)),
    }


def integer_column(values):
    scale = lcm(*(v.denominator for v in values))
    return [int(v * scale) for v in values], scale


def series(cells, draws):
    numer, ns = integer_column([cell[0] for cell in cells])
    denom, ds = integer_column([cell[1] for cell in cells])
    for selection in draws:
        n = sum(numer[i] for i in selection)
        d = sum(denom[i] for i in selection)
        yield Fraction(n*ds, d*ns) if d else None


def clustered_intervals(units, seed, comparison=None, draws=2000):
    """units[base ID][metric] = (numerator, denominator), pooled over its members.

    For a paired comparison the estimate is first agent minus second agent.
    A statistic with no denominator on a draw is reported as undefined for
    that draw; the report gives the number of defined draws.
    """
    if not units or draws < 1:
        raise ValueError("intervals require base episodes and a positive number of draws")
    ids = sorted(units)
    metrics = units[ids[0]].keys()
    if comparison is not None and comparison.keys() != units.keys():
        raise ValueError("agents must have identical base episodes")
    for population in (units, comparison or units):
        if any(unit.keys() != metrics for unit in population.values()):
            raise ValueError("missing metrics in a resampling unit")
    rng = Random(seed)
    n = len(ids)
    selections = [range(n)] + [rng.choices(range(n), k=n) for _ in range(draws)]
    result = {}
    for metric in metrics:
        estimates = list(series([units[i][metric] for i in ids], selections))
        if comparison is not None:
            other = series([comparison[i][metric] for i in ids], selections)
            estimates = [a-b if a is not None and b is not None else None for a,b in zip(estimates, other)]
        valid = sorted(x for x in estimates[1:] if x is not None)
        # 2.5 and 97.5 percent, linearly interpolated on the sorted draws.
        def quantile(per_mille):
            if not valid:
                return None
            lo, remainder = divmod(per_mille*(len(valid)-1), 1000)
            return valid[lo] + Fraction(remainder, 1000)*(valid[min(lo+1, len(valid)-1)]-valid[lo])
        result[metric] = dict(estimate=estimates[0], low=quantile(25), high=quantile(975), defined_draws=len(valid))
    return dict(seed=seed, draws=draws, base_episodes=n, metrics=result)
