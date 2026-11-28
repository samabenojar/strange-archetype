"""Compute first-order inclusion effects for the conditional-distinct renderer."""

import argparse
from itertools import product
from pathlib import Path

import numpy as np

from archetypal_dynamics import lattice_bispectrum as assay
from archetypal_dynamics import lattice_support as study
from archetypal_dynamics.lattice_feasibility import write_result


def conditional_marginals(weights, count):
    if count < 0 or count > np.count_nonzero(weights > 0):
        raise ValueError("Requested count is impossible for these site weights")
    if count == 0:
        return np.zeros(len(weights))
    if count == len(weights):
        return np.ones(len(weights))
    # Scaling the odds leaves the conditional law invariant. Keep the
    # unconditional expected count near count to avoid a tiny normalizer.
    odds = weights * count / (1 - count / len(weights))
    occupancy = odds / (1 + odds)
    size = len(weights)
    prefix = np.zeros((size + 1, count + 1))
    prefix[0, 0] = 1
    for site, probability in enumerate(occupancy):
        prefix[site + 1] = prefix[site] * (1 - probability)
        prefix[site + 1, 1:] += prefix[site, :-1] * probability
    suffix = np.zeros(count + 1)
    suffix[0] = 1
    inclusions = np.empty(size)
    for site in range(size - 1, -1, -1):
        probability = occupancy[site]
        inclusions[site] = probability * (prefix[site, :count] @ suffix[count - 1::-1])
        suffix[1:] = suffix[1:] * (1 - probability) + suffix[:-1] * probability
        suffix[0] *= 1 - probability
    return inclusions / prefix[-1, count]


def population_profile(probabilities):
    modes = np.vstack((study.POWER_MODES, assay.FREQUENCIES))
    phase = (-2 * np.pi / study.SIDE) * study.SITES @ modes.T
    coefficients = probabilities @ np.exp(1j * phase)
    power = np.sum(abs(coefficients[:len(study.POWER_MODES)]) ** 2)
    shape_coefficients = coefficients[len(study.POWER_MODES):]
    shape = [float(shape_coefficients[triads].prod(axis=-1).real.sum()) for triads in assay.TRIAD_INDICES]
    return np.array([power, *shape])


def evaluate():
    phases = list(product(np.arange(4) / 4, repeat=2))
    results = {}
    for coordinate, stratum in enumerate(assay.STRATA, start=1):
        law = study.density_law(stratum, "A", fresh=True)
        modes = (2 * np.pi / study.SIDE) * np.array(law.modes)
        baseline = assay.oracle_profile(law)
        shifts = []
        for origin in phases:
            weights = study.weights(modes, np.asarray(law.phases) - np.asarray(origin) @ modes.T,
                                    np.asarray(law.amplitudes))
            inclusion = conditional_marginals(weights, study.COUNT)
            np.testing.assert_allclose(inclusion.sum(), study.COUNT, rtol=1e-12)
            grid_profile = population_profile(weights)
            np.testing.assert_allclose(grid_profile[1:], baseline, atol=1e-14, rtol=0)
            shifts.append(population_profile(inclusion / study.COUNT) - grid_profile)
        mean = np.mean(shifts, axis=0)
        results[stratum] = {
            "marginal_only_power_shift": float(mean[0]),
            "marginal_only_active_shift": float(mean[coordinate]),
            "marginal_only_mean_profile_shift": mean.tolist(),
            "fractional_origins": len(phases),
        }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    write_result(args.out, evaluate())


if __name__ == "__main__":
    main()
