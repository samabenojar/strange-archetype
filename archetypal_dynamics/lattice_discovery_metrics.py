"""Translation invariant scores and conditional nulls for Experiment 003."""

from math import comb

import numpy as np


def spatial_overlaps(fields, distance):
    """Count occupied edges once per undirected edge."""
    return sum((fields & np.roll(fields, distance, axis=axis)).sum(axis=(-2, -1))
               for axis in (-2, -1))


def spatial_null(counts, sites):
    """Exact conditional mean and variance of the occupied-edge fraction."""
    counts = np.asarray(counts, dtype=np.longdouble)
    probability = np.ones_like(counts)
    probabilities = []
    for j in range(4):
        probability *= (counts - j).clip(min=0) / (sites - j)
        probabilities.append(probability.copy())
    _, p2, p3, p4 = probabilities
    edges = 2 * sites
    shared = 6 * sites
    disjoint = comb(edges, 2) - shared
    variance = (
        edges * p2 * (1 - p2)
        + 2 * shared * (p3 - p2**2)
        + 2 * disjoint * (p4 - p2**2)
    ) / edges**2
    return p2, variance.clip(min=0)


def evaluate(fields, config, rng, measurement=None):
    """Score all discovery measurements or just the frozen confirmation one."""
    frames, side, _ = fields.shape
    sites = side**2
    windows = config["sampling"]["windows"]
    width = frames // windows
    counts = fields.sum(axis=(1, 2)).reshape(windows, width)
    prevalence = counts / sites
    alpha = 1 - config["recognition"]["null_quantile"]
    scores = {}

    distances = [d for d in config["spatial_displacements"]
                 if measurement in (None, f"spatial:{d}")]
    if distances:
        means, variances = spatial_null(counts, sites)
        null_mean = (means - prevalence**2).mean()
        cutoff = max(0.0, float(null_mean + np.sqrt((1 / alpha - 1) * variances.sum()) / frames))
        for distance in distances:
            overlaps = spatial_overlaps(fields, distance).reshape(windows, width)
            values = (overlaps / (2 * sites) - prevalence**2).mean(axis=1)
            score = float(values.mean())
            scores[f"spatial:{distance}"] = {
                "score": score, "windows": values.tolist(), "cutoff": cutoff,
                "recognized": bool(score > cutoff),
            }

    lags = [lag for lag in config["temporal_lags"] if measurement in (None, f"temporal:{lag}")]
    if lags:
        redraws = config["recognition"]["null_redraws"]
        # Integer units preserve ties in the permutation comparison.
        centered = counts * width - counts.sum(axis=1, keepdims=True)
        shuffled = rng.permuted(np.broadcast_to(centered, (redraws, *centered.shape)), axis=-1)
        for lag in lags:
            products = (centered[:, :-lag] * centered[:, lag:]).sum(axis=-1)
            observed = int(products.sum())
            null = np.abs((shuffled[..., :-lag] * shuffled[..., lag:]).sum(axis=(-2, -1)))
            index = int(np.ceil((redraws + 1) * (1 - alpha))) - 1
            cutoff = int(np.partition(null, index)[index])
            scale = (width * sites)**2 * (width - lag)
            scores[f"temporal:{lag}"] = {
                "score": observed / (windows * scale), "windows": (products / scale).tolist(),
                "cutoff": cutoff / (windows * scale), "recognized": bool(abs(observed) > cutoff),
            }
    return scores


def binomial_tail(k, n, p):
    return sum(comb(n, j) * p**j * (1 - p)**(n - j) for j in range(k, n + 1))


def lower_bound(k, n, alpha):
    if k == 0:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(54):
        midpoint = (lo + hi) / 2
        if binomial_tail(k, n, midpoint) < alpha:
            lo = midpoint
        else:
            hi = midpoint
    return (lo + hi) / 2


def select_candidate(records, config):
    names = list(records[0]["scores"])
    families = tuple(config["starts"])
    n = config["discovery"]["runs_per_family"]
    minimum = config["recognition"]["discovery_minimum_per_family"]
    null_probability = 1 - config["recognition"]["null_quantile"]
    counts = {
        name: {family: sum(r["scores"][name]["recognized"] for r in records
                           if r["family"] == family) for family in families}
        for name in names
    }
    tests = sorted((binomial_tail(k, n, null_probability), name, family)
                   for name, by_family in counts.items() for family, k in by_family.items())
    adjusted = {name: {} for name in names}
    previous = 0.0
    for index, (p, name, family) in enumerate(tests):
        previous = max(previous, min(1.0, p * (len(tests) - index)))
        adjusted[name][family] = previous
    eligible = [name for name in names if min(counts[name].values()) >= minimum
                and max(adjusted[name].values()) <= config["significance"]]
    candidate = None
    if eligible:
        name = max(eligible, key=lambda key: min(counts[key].values()))
        signs = [1 if r["scores"][name]["score"] > 0 else -1 for r in records
                 if r["scores"][name]["recognized"]]
        candidate = {"measurement": name, "sign": 1 if sum(signs) >= 0 else -1}
    return {"candidate": candidate, "counts": counts, "holm_p": adjusted}
