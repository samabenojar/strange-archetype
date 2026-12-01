"""Estimate power and complex closure before averaging over time."""

import numpy as np

from archetypal_dynamics import lattice_endpoint_identity as identity
from archetypal_dynamics import lattice_support as support


def frame_sums(points, frequencies):
    phases = (-2 * np.pi / support.SIDE) * (points @ frequencies.T)
    return np.exp(1j * phases).sum(axis=1)


def frame_power(points):
    n = points.shape[1]
    sums = frame_sums(points, support.POWER_MODES)
    return (abs(sums) ** 2 - n).sum(axis=1) / (n * (n - 1))


def frame_closure(points):
    n = points.shape[1]
    sums = frame_sums(points, np.asarray(identity.FREQUENCIES))
    a, b, total = sums[:, identity.TRIAD_INDICES].transpose(2, 0, 1)
    # Inclusion–exclusion removes pairs and triples that reuse point indices.
    distinct = a * b * total.conjugate() - abs(a) ** 2 - abs(b) ** 2 - abs(total) ** 2 + 2 * n
    return distinct / (n * (n - 1) * (n - 2))


def scores(early, gap, late):
    power = frame_power(gap)
    early_closure, late_closure = map(frame_closure, (early, late))
    return {
        "gap_power": {str(n): float(power[:n].mean()) for n in (16, 32, 64)},
        "shape_distance": {
            str(n): identity.shape_distance(early_closure[:n].mean(axis=0), late_closure[:n].mean(axis=0))
            for n in (48, 96, 192)
        },
    }
