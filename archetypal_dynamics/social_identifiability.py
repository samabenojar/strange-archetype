"""Estimate the observation needed to identify a regular helper in scripted populations."""
import argparse
import csv
from math import comb, log
from pathlib import Path

import numpy as np

from .analysis import wilson_interval
from .social_roles import CONDITIONS, NEGATIVES, POSITIVES, replay

SEEDS = {"calibration": 27321, "assessment": 27322}
POPULATIONS = 1500
ACTORS = 8
BATCH_SIZE = 75
ELIGIBLE_FRACTION = 0.525
NATURAL = (32, 64, 96, 128, 160, 192, 256, 384)
ENRICHED = (16, 32, 48, 64, 80, 96, 128, 192)
DESIGNS = {"natural": NATURAL, "enriched": ENRICHED}
METHODS = ("target_only", "matched_both_windows", "matched_pooled", "two_contrasts_pooled")
CALIBRATION_FALSE_LIMIT = 0.035
ASSESSMENT_FALSE_LIMIT = 0.05
SENSITIVITY_TARGET = 0.90


def observe(rng, condition, focal, length, enriched):
    """Draw the same opportunities for all four experience cells at each index."""
    shape = (len(focal), 2, ACTORS, length)
    if enriched:
        # Under the natural generator, P(traffic == 1 | eligible) = 4/7.
        traffic = rng.random(shape) < 4 / 7
        eligible = np.ones(shape, dtype=bool)
        shortcut = np.zeros(shape, dtype=bool)
    else:
        distance = rng.integers(2, 5, shape, dtype=np.int8)
        traffic = rng.integers(0, 2, shape, dtype=np.int8)
        detour = rng.integers(1, 6, shape, dtype=np.int8)
        shortcut = rng.integers(0, 4, shape, dtype=np.int8) == 3
        opened, open_time = replay(distance, traffic, detour, 3 * shortcut, True)
        closed, closed_time = replay(distance, traffic, detour, 3 * shortcut, False)
        eligible = opened & ~closed & (open_time > closed_time)

    # Cells are unfamiliar/experienced, unfamiliar/novice, familiar/experienced, familiar/novice.
    probabilities = np.full(shape + (4,), .2, dtype=np.float32)
    planted = np.arange(ACTORS)[None, None, :, None] == focal[:, None, None, None]
    if condition in POSITIVES:
        probabilities[..., 3] += (.2 if condition == "helper" else .6) * (planted & eligible)
    elif condition == "habitual":
        eligible_fraction = 1.0 if enriched else ELIGIBLE_FRACTION
        probabilities += (.2 * eligible_fraction / 4) * planted[..., None]
    elif condition == "bottleneck":
        probabilities[..., 2:] += .6 * (planted & (traffic == 1))[..., None]
    elif condition == "personal":
        probabilities += .6 * shortcut[..., None]
    elif condition == "novice":
        probabilities[..., 1::2] += .4
    opened = rng.random(probabilities.shape, dtype=np.float32) < probabilities
    peer = rng.integers(0, 4, shape, dtype=np.uint8)
    helped_peer_bits = np.where(opened[..., 3] & eligible, 1 << peer, 0)
    return (
        eligible.sum(axis=-1),
        (opened & eligible[..., None]).sum(axis=-2),
        np.bitwise_or.reduce(helped_peer_bits, axis=-1),
    )


def actor_scores(eligible_count, opens, peer_bits):
    """Score each actor with the original distinct-peer requirement in both windows."""
    peer_gate = ((peer_bits & (peer_bits - 1)) != 0).all(axis=1)
    pool = opens.sum(axis=1) / np.maximum(eligible_count.sum(axis=1)[..., None], 1)
    base, unfamiliar_novice, familiar_experienced, target = np.moveaxis(pool, -1, 0)
    per_window = (
        opens[..., 3] - opens[..., 2] - opens[..., 1] + opens[..., 0]
    ) / np.maximum(eligible_count, 1)
    scores = (
        target,
        per_window.min(axis=1),
        target - familiar_experienced - unfamiliar_novice + base,
        np.minimum(target - familiar_experienced, target - unfamiliar_novice),
    )
    return np.where(peer_gate, np.stack(scores), -np.inf)


def simulate(seed, design, condition):
    lengths = DESIGNS[design]
    rng = np.random.default_rng([seed, tuple(DESIGNS).index(design), CONDITIONS.index(condition)])
    scores = np.empty((len(lengths), len(METHODS), POPULATIONS, ACTORS))
    planted = np.empty(POPULATIONS, dtype=int)
    eligibility = np.empty((len(lengths), POPULATIONS, 2, ACTORS), dtype=int)
    for start in range(0, POPULATIONS, BATCH_SIZE):
        rows = slice(start, min(start + BATCH_SIZE, POPULATIONS))
        batch = rows.stop - start
        focal = rng.integers(ACTORS, size=batch)
        planted[rows] = focal
        eligible_count = np.zeros((batch, 2, ACTORS), dtype=int)
        opens = np.zeros((batch, 2, ACTORS, 4), dtype=int)
        peer_bits = np.zeros((batch, 2, ACTORS), dtype=np.uint8)
        previous = 0
        for index, length in enumerate(lengths):
            count, opened, peers = observe(rng, condition, focal, length - previous, design == "enriched")
            eligible_count += count
            opens += opened
            peer_bits |= peers
            scores[index, :, rows] = actor_scores(eligible_count, opens, peer_bits)
            eligibility[index, rows] = eligible_count
            previous = length
    return scores, planted, eligibility


def cutoff_for(negative_maxima):
    """Smallest observed population score allowing at most the calibration false budget."""
    rank = POPULATIONS - int(CALIBRATION_FALSE_LIMIT * POPULATIONS) - 1
    return max(np.sort(maxima)[rank] for maxima in negative_maxima)


def measure(scores, focal, cutoff, positive):
    labels = scores > cutoff
    maximum = scores.max(axis=1)
    if positive:
        focal_label = labels[np.arange(labels.shape[0]), focal]
        successes = focal_label & (labels.sum(axis=1) == 1)
        diagnostic = int(focal_label.sum())
        distribution = scores[np.arange(labels.shape[0]), focal]
    else:
        successes = labels.any(axis=1)
        diagnostic = ""
        distribution = maximum
    count = int(successes.sum())
    low, high = wilson_interval(count, len(scores))
    p50, p95 = np.quantile(distribution, [.5, .95], method="inverted_cdf")
    return count, low, high, diagnostic, p50, p95


def exact_binomial_benchmark(actors):
    """Find N for a count cutoff under known, independent Bernoulli likelihoods."""
    for n in range(1, 501):
        mass = [
            np.array([comb(n, k) * p**k * (1 - p)**(n-k) for k in range(n+1)])
            for p in (.2, .4)
        ]
        tail0, tail1 = (np.r_[weights[::-1].cumsum()[::-1], 0.] for weights in mass)
        for threshold in range(1, n + 1):
            base = 1 - tail0[threshold]
            false = 1 - base**actors
            exact = tail1[threshold] * base**(actors - 1)
            if false <= ASSESSMENT_FALSE_LIMIT and exact >= SENSITIVITY_TARGET:
                return n, threshold, false, exact
    raise AssertionError("no crossing in benchmark range")


def optimal_known_rate_accuracy(probes, eligible_fraction):
    """Optimal exact identification against the random control for eight actors."""
    entries = []
    sizes = range(probes + 1) if eligible_fraction < 1 else (probes,)
    for n in sizes:
        weight = comb(probes, n) * eligible_fraction**n * (1 - eligible_fraction)**(probes-n)
        for k in range(n + 1):
            null_mass = weight * comb(n, k) * .2**k * .8**(n-k)
            entries.append((k * log(2) + (n-k) * log(.75), null_mass))
    log_lr, null_mass = np.array(sorted(entries)).T
    upper = np.minimum(null_mass.cumsum(), 1)
    lower = np.r_[0., upper[:-1]]
    # Expand F^8 - F_previous^8 to keep very small tail masses accurate.
    max_mass = null_mass * sum(
        upper**i * lower**(ACTORS - 1 - i) for i in range(ACTORS)
    )
    accepted = np.minimum(
        max_mass[::-1],
        np.maximum(ASSESSMENT_FALSE_LIMIT - np.r_[0., max_mass[:0:-1].cumsum()], 0.),
    )
    optimal = np.dot(np.exp(log_lr[::-1]), accepted) / ACTORS
    forced = np.dot(np.exp(log_lr), max_mass) / ACTORS
    return optimal, forced


def run(output):
    output.mkdir(parents=True, exist_ok=False)
    path = output / "assessment.csv"
    header = ("design", "per_window", "method", "cutoff", "condition", "count", "ci_low",
              "ci_high", "planted_above_cutoff", "score_median", "score_p95", "median_total_eligible")
    lines = ["# Regular helper identifiability", "", "## Known-rate benchmarks", "",
             "| Actors | Eligible probes per actor | Open at least | False population | Exact identification |",
             "|---:|---:|---:|---:|---:|"]
    for actors in (1, ACTORS):
        n, k, false, exact = exact_binomial_benchmark(actors)
        lines.append(f"| {actors} | {n} | {k} | {false:.1%} | {exact:.1%} |")
    lines += [
        "", "## Best possible exact identity against the random control", "",
        "An ideal rule knows the opening probabilities and picks one actor with the maximum likelihood ratio. "
        "At a 5% false-population limit it may abstain. The forced-guess column always names an actor.", "",
        "| Design | Total probes per actor | Optimal exact at 5% false | Optimal exact if forced to guess |",
        "|---|---:|---:|---:|",
    ]
    for name, lengths, eligibility in (
        ("natural", NATURAL[:4], ELIGIBLE_FRACTION),
        ("eligible only", ENRICHED[:4], 1.),
    ):
        for length in lengths:
            optimal, forced = optimal_known_rate_accuracy(2 * length, eligibility)
            lines.append(f"| {name} | {2 * length} | {optimal:.1%} | {forced:.1%} |")
    lines += ["", "## Independent development assessment", "",
              "All design lengths are per window. Cutoffs were calibrated independently for each row. "
              "False range covers the five negative population maxima. The CSV records each condition "
              "and its Wilson interval. The last column uses point-estimate criteria.", "",
              "| Design | Probes/window | Median total eligible | Score | Cutoff | Regular exact | Stronger exact | False range | Meets regular + controls |",
              "|---|---:|---:|---|---:|---:|---:|---:|---|"]
    with path.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        for design, lengths in DESIGNS.items():
            calibrated = {condition: simulate(SEEDS["calibration"], design, condition)[0].max(axis=-1)
                          for condition in NEGATIVES}
            assessed = {condition: simulate(SEEDS["assessment"], design, condition)
                        for condition in CONDITIONS}
            for index, length in enumerate(lengths):
                _, focal, availability = assessed["helper"]
                eligible = availability[index, np.arange(POPULATIONS), :, focal].sum(axis=1)
                median_eligible = float(np.median(eligible))
                for method_index, method in enumerate(METHODS):
                    cutoff = cutoff_for([value[index, method_index] for value in calibrated.values()])
                    counts = {}
                    for condition, (scores, planted, _) in assessed.items():
                        measured = measure(scores[index, method_index], planted, cutoff, condition in POSITIVES)
                        counts[condition] = measured[0]
                        writer.writerow((design, length, method, cutoff, condition, *measured, median_eligible))
                    false = [counts[condition] / POPULATIONS for condition in NEGATIVES]
                    regular, stronger = (counts[condition] / POPULATIONS for condition in POSITIVES)
                    passes = regular >= SENSITIVITY_TARGET and max(false) <= ASSESSMENT_FALSE_LIMIT
                    lines.append(f"| {design} | {length} | {median_eligible:g} | {method} | {cutoff:.3f} | "
                                 f"{regular:.1%} | {stronger:.1%} | {min(false):.1%}–{max(false):.1%} | "
                                 f"{'yes' if passes else 'no'} |")
    (output / "report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
