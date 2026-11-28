"""Synthetic shape calibration for the independent excitable-lattice study."""

import argparse
from dataclasses import dataclass
from itertools import permutations, product
import json
from pathlib import Path

import numpy as np


GENERATING_PAIRS = (((2, 0), (2, 0)), ((2, 2), (2, 2)), ((2, 0), (0, 2)))
STRATA = ("axial", "diagonal", "two_dimensional")
MATCHES = ("lattice_match", "continuous_match", "cross_support_match")
NONMATCHES = ("quadrature", "reversal")
SYMMETRIES = tuple(product((False, True), (-1, 1), (-1, 1)))


def transform(vectors, symmetry):
    swap, sign_x, sign_y = symmetry
    axes = vectors[..., ::-1] if swap else vectors
    return axes * (sign_x, sign_y)


def orbit(pair):
    a, b = np.asarray(pair)
    triad = np.array([a, b, -a - b])
    return sorted({
        tuple(sorted(map(tuple, transform(triad, symmetry))))
        for symmetry in SYMMETRIES
    })


ORBITS = tuple(map(orbit, GENERATING_PAIRS))
FREQUENCIES = np.array(sorted({
    frequency for triads in ORBITS for triad in triads for frequency in triad
}))
FREQUENCY_INDEX = {tuple(k): index for index, k in enumerate(FREQUENCIES)}
TRIAD_INDICES = tuple(
    np.array([[FREQUENCY_INDEX[k] for k in triad] for triad in triads])
    for triads in ORBITS
)


def frame_profiles(points, side):
    count = points.shape[-2]
    if count < 3:
        raise ValueError("At least three observed points are required")
    phases = (-2 * np.pi / side) * (points @ FREQUENCIES.T)
    sums = np.exp(1j * phases).sum(axis=-2)
    denominator = count * (count - 1) * (count - 2)
    coordinates = []
    for indices in TRIAD_INDICES:
        triads = sums[..., indices]
        # Inclusion-exclusion on point indices, using the zero frequency sum.
        distinct = triads.prod(axis=-1).real - (abs(triads) ** 2).sum(axis=-1) + 2 * count
        coordinates.append(distinct.sum(axis=-1) / denominator)
    return np.stack(coordinates, axis=-1)


@dataclass(frozen=True)
class Law:
    modes: tuple
    amplitudes: tuple
    phases: tuple
    velocity: tuple


def panel_law(stratum, holdout, phase_change=0.0):
    velocity = (-0.37, 0.19) if holdout else (0.23, -0.31)
    if stratum == "two_dimensional":
        nuisance = (3, 1) if holdout else (1, 2)
        amplitudes = (0.36, 0.39, 0.16, 0.06) if holdout else (0.38, 0.37, 0.15, 0.06)
        phases = (0.0, 0.0, phase_change, -0.62 if holdout else 0.37)
        return Law(((2, 0), (0, 2), (2, 2), nuisance), amplitudes, phases, velocity)

    modes = ((2, 0), (4, 0)) if stratum == "axial" else ((2, 2), (4, 4))
    amplitudes = (0.49, 0.17) if holdout else (0.52, 0.15)
    return Law(modes, amplitudes, (0.0, phase_change), velocity)


def oracle_profile(law):
    coefficients = {}
    for (x, y), amplitude, phase in zip(law.modes, law.amplitudes, law.phases, strict=True):
        value = amplitude * np.exp(1j * phase) / 2
        coefficients[x, y] = value
        coefficients[-x, -y] = value.conjugate()
    return np.array([
        sum(np.prod([coefficients.get(k, 0) for k in triad]).real for triad in triads)
        for triads in ORBITS
    ])


def verify_estimator(side):
    points = np.array([[0.2, 1.1], [2.0, 4.0], [3.7, 8.2], [5.4, 13.0]])
    point_orders = np.array(list(permutations(range(len(points)), 3)))
    explicit = []
    for triads in ORBITS:
        phases = [
            np.sum(points[point_orders] * triad, axis=(-1, -2))
            for triad in map(np.asarray, triads)
        ]
        explicit.append(np.exp((-2j * np.pi / side) * np.asarray(phases)).real.mean(axis=1).sum())
    profile = frame_profiles(points, side)
    np.testing.assert_allclose(profile, explicit, atol=1e-14, rtol=0)
    for symmetry in SYMMETRIES:
        moved = (transform(points, symmetry) + (17.32, 23.41)) % side
        np.testing.assert_allclose(frame_profiles(moved, side), profile, atol=1e-14, rtol=0)

    np.testing.assert_array_equal(oracle_profile(Law((), (), (), (0, 0))), 0)
    distances = {}
    for holdout in (False, True):
        stage = "holdout" if holdout else "development"
        distances[stage] = {}
        for coordinate, stratum in enumerate(STRATA):
            law = panel_law(stratum, holdout)
            a, b = law.amplitudes[:2]
            harmonic = b if len(law.modes) == 2 else law.amplitudes[2]
            b = a if len(law.modes) == 2 else b
            distances[stage][stratum] = {}
            for name, phase, factor in zip(NONMATCHES, (np.pi / 2, np.pi), (0.25, 0.5)):
                changed = panel_law(stratum, holdout, phase)
                difference = oracle_profile(law) - oracle_profile(changed)
                expected = np.zeros(len(ORBITS))
                expected[coordinate] = a * b * harmonic * factor
                np.testing.assert_allclose(difference, expected, atol=1e-14, rtol=0)
                distances[stage][stratum][name] = float(np.max(abs(difference)))

    amplitudes = (0.49, 0.17)
    modes = ((3, 0), (6, 0))
    base = Law(modes, amplitudes, (0, 0), (0, 0))
    changed = Law(modes, amplitudes, (0, np.pi), (0, 0))
    distances["out_of_band_reversal"] = float(np.max(abs(oracle_profile(base) - oracle_profile(changed))))
    return distances


def lattice_points(sites, probability, count, rng):
    # Shuffling sites before systematic PPS yields fixed size and known inclusion
    # probabilities, provided no site can span more than one unit interval.
    if np.any(probability < 0) or np.any(probability > 1):
        raise ValueError("Invalid lattice inclusion probability")
    order = rng.permuted(np.broadcast_to(np.arange(len(sites)), probability.shape), axis=1)
    cumulative = np.cumsum(np.take_along_axis(probability, order, axis=1), axis=1)
    crossings = np.floor(cumulative + rng.random((len(order), 1)))
    selected = np.diff(crossings, axis=1, prepend=0) == 1
    if np.any(selected.sum(axis=1) != count):
        raise RuntimeError("Systematic lattice sampling did not return the requested count")
    return sites[order[selected]].reshape(len(order), count, 2)


def continuous_points(modes, phases, amplitudes, side, count, rng):
    frames = len(phases)
    height = 1 + amplitudes.sum()
    points = np.empty((frames, count, 2))
    filled = np.zeros(frames, dtype=int)
    while np.any(filled < count):
        active = np.flatnonzero(filled < count)
        candidates = rng.uniform(0, side, size=(len(active), int(height * count) + 32, 2))
        density = 1 + np.cos(candidates @ modes.T + phases[active, None, :]) @ amplitudes
        accepted = rng.uniform(0, height, size=density.shape) < density
        rank = np.cumsum(accepted, axis=1) + filled[active, None]
        rows, columns = np.nonzero(accepted & (rank <= count))
        points[active[rows], rank[rows, columns] - 1] = candidates[rows, columns]
        filled[active] = np.minimum(count, filled[active] + accepted.sum(axis=1))
    return points


def observation_profiles(law, lattice, sites, count, side, frames, rng):
    frame = np.arange(frames)[:, None]
    modes = (2 * np.pi / side) * transform(np.array(law.modes), SYMMETRIES[rng.integers(len(SYMMETRIES))])
    origin = rng.uniform(0, side, size=2)
    phases = np.asarray(law.phases) - (origin + frame * law.velocity) @ modes.T
    amplitudes = np.asarray(law.amplitudes)
    if lattice:
        density = 1 + np.cos(sites @ modes.T + phases[:, None, :]) @ amplitudes
        points = lattice_points(sites, count * density / len(sites), count, rng)
    else:
        points = continuous_points(modes, phases, amplitudes, side, count, rng)
    return frame_profiles(points, side)


def observe(law, lattice, sites, count, config, rng):
    profiles = observation_profiles(law, lattice, sites, count, config["side"], config["frames"], rng)
    return np.stack([profiles[:config["short_frames"]].mean(axis=0), profiles.mean(axis=0)])


def panel(config, holdout):
    stage = config["holdout" if holdout else "development"]
    axes = np.arange(config["side"])
    sites = np.stack(np.meshgrid(axes, axes), axis=-1).reshape(-1, 2)
    cells = list(product(config["counts"], STRATA))
    seeds = np.random.SeedSequence(stage["seed"]).spawn(len(cells))

    distances = {}
    for (count, stratum), seed in zip(cells, seeds, strict=True):
        cases = MATCHES + NONMATCHES
        blocks = {case: [] for case in cases}
        law = panel_law(stratum, holdout)
        quadrature = panel_law(stratum, holdout, np.pi / 2)
        reversal = panel_law(stratum, holdout, np.pi)
        for block in seed.spawn(stage["blocks"]):
            observations = (
                observe(field, lattice, sites, count, config, np.random.default_rng(observation_seed))
                for (field, lattice), observation_seed in zip(
                    [(law, True), (law, False), (law, True), (law, False),
                     (quadrature, False), (reversal, False)],
                    block.spawn(6), strict=True,
                )
            )
            lattice, continuous, lattice_rep, continuous_rep, shifted, reversed_phase = observations
            pairs = (
                (lattice, lattice_rep), (continuous, continuous_rep), (lattice, continuous),
                (lattice, shifted), (lattice, reversed_phase),
            )
            for case, (left, right) in zip(cases, pairs, strict=True):
                blocks[case].append(np.max(abs(left - right), axis=-1).tolist())
        distances.setdefault(count, {})[stratum] = blocks
    return distances


def freeze_thresholds(development):
    thresholds = {}
    for count, strata in development.items():
        matches = [
            pair[1] for blocks in strata.values() for case in MATCHES for pair in blocks[case]
        ]
        match_q95 = float(np.quantile(matches, 0.95))
        nonmatch_q10 = min(
            float(np.quantile(np.asarray(blocks[case])[:, 1], 0.10))
            for blocks in strata.values() for case in NONMATCHES
        )
        gap = nonmatch_q10 > match_q95
        thresholds[count] = {
            "threshold": (match_q95 + nonmatch_q10) / 2 if gap else match_q95,
            "match_q95": match_q95,
            "min_nonmatch_q10": nonmatch_q10,
            "gap": gap,
        }
    return thresholds


def assess_holdout(holdout, thresholds, config):
    summary = {}
    for count, strata in holdout.items():
        threshold = thresholds[count]["threshold"]
        summary[count] = {}
        for stratum, blocks in strata.items():
            summary[count][stratum] = {}
            for case, distances in blocks.items():
                accepted_short, accepted_full = (np.asarray(distances) <= threshold).sum(axis=0)
                if case in MATCHES:
                    passed = accepted_full >= config["min_match_accepts"]
                else:
                    passed = accepted_full <= config["max_nonmatch_accepts"]
                summary[count][stratum][case] = {
                    "accepted_short": int(accepted_short),
                    "accepted_full": int(accepted_full),
                    "passed": bool(passed),
                }
    return summary


def calibrate(config):
    oracle = verify_estimator(config["side"])
    development = panel(config, holdout=False)
    thresholds = freeze_thresholds(development)
    holdout = panel(config, holdout=True)
    summary = assess_holdout(holdout, thresholds, config)
    passed = all(item["gap"] for item in thresholds.values()) and all(
        row["passed"] for strata in summary.values() for cases in strata.values() for row in cases.values()
    )
    return {
        "config": config,
        "oracle_distances": oracle,
        "development": development,
        "thresholds": thresholds,
        "holdout": holdout,
        "holdout_summary": summary,
        "passed": passed,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    result = calibrate(config)
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
