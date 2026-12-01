"""Validate complex Fourier endpoint identity on stationary synthetic fields."""

import argparse
import hashlib
import json
from itertools import product
from pathlib import Path

import numpy as np

from archetypal_dynamics import lattice_bispectrum as bispectrum
from archetypal_dynamics import lattice_support as support
from archetypal_dynamics.lattice_feasibility import write_result
from archetypal_dynamics.lattice_recurrence import SCENARIOS, SUPPORTS, boundary


def transform_pair(pair, symmetry):
    transformed = bispectrum.transform(np.asarray(pair), symmetry)
    return tuple(sorted(map(tuple, transformed)))


PAIRS = sorted({
    transform_pair(pair, symmetry)
    for pair in bispectrum.GENERATING_PAIRS
    for symmetry in bispectrum.SYMMETRIES
})
PERMUTATIONS = np.array([
    [PAIRS.index(transform_pair(pair, symmetry)) for pair in PAIRS]
    for symmetry in bispectrum.SYMMETRIES
])
TRIADS = [(a, b, (a[0] + b[0], a[1] + b[1])) for a, b in PAIRS]
FREQUENCIES = sorted({frequency for triad in TRIADS for frequency in triad})
TRIAD_INDICES = np.array([[FREQUENCIES.index(k) for k in triad] for triad in TRIADS])


def closure_profile(coefficients):
    a, b, total = coefficients[TRIAD_INDICES].T
    return a * b * total.conjugate()


def endpoint_profile(points):
    phases = (-2 * np.pi / support.SIDE) * (points @ np.asarray(FREQUENCIES).T)
    return closure_profile(np.exp(1j * phases).mean(axis=(0, 1)))


def shape_distance(early, late):
    return float(np.max(abs(early - late[PERMUTATIONS]), axis=1).min())


DEVELOPMENT_SEED = 28201701
HOLDOUT_SEED = 28201702
BLOCKS = 32
MIN_MATCH = 29
MAX_NONMATCH = 3
HISTORICAL_FREEZE = Path(
    "experiments/independent-excitable-lattice/support-disappearance-frozen.json"
)
HOLDOUT_FIELDS = {
    "axial": [[0.485, 0.175], None],
    "diagonal": [[0.495, 0.167], None],
    "two_dimensional": [[0.35, 0.39, 0.17, 0.06], [[1, 4], 0.53]],
}


def field_law(stratum, label, fresh):
    law = support.density_law(stratum, label, fresh=False)
    if not fresh or label == "0":
        return law
    amplitudes, nuisance = HOLDOUT_FIELDS[stratum]
    modes, phases = law.modes, law.phases
    if nuisance is not None:
        nuisance_mode, nuisance_phase = nuisance
        modes = (*modes[:-1], tuple(nuisance_mode))
        phases = (*phases[:-1], nuisance_phase)
    if label == "W":
        amplitudes = [amplitude / 2 for amplitude in amplitudes]
    return bispectrum.Law(modes, tuple(amplitudes), phases, law.velocity)


def score_block(job):
    records = {}
    for name, traces in support.point_records(*job, field_law):
        epochs = {}
        for label, points in traces.items():
            scores = support.scores(points)
            epochs[label] = [scores[epoch].mean(axis=0) for epoch in support.EPOCHS]
        first, _, last = support.EPOCHS
        early = {label: endpoint_profile(points[first]) for label, points in traces.items()}
        late = {label: endpoint_profile(points[last]) for label, points in traces.items()}
        records[name] = {}
        for path, (a, b, c) in support.PATHS.items():
            start, gap, end = epochs[a][0], epochs[b][1], epochs[c][2]
            records[name][path] = {
                "early_power": float(start[0]),
                "gap_power": float(gap[0]),
                "late_power": float(end[0]),
                "shape_distance": shape_distance(early[a], late[c]),
                "baseline_distance": support.vector_distance(start[1:], end[1:]),
            }
    return records


def calibrate(cells):
    return {
        name: boundary(
            [[row[name]["A0A"]["shape_distance"] for row in rows] for rows in cells.values()],
            [[row[name][path]["shape_distance"] for row in rows]
             for rows in cells.values() for path in ("A0B", "A0C")],
        )
        for name in SUPPORTS
    }


def assess(cells, limits, historical):
    combined = support.assess(
        cells, {**historical, "end_shape": limits}, MIN_MATCH, MAX_NONMATCH
    )
    baseline = support.assess(
        cells, historical, MIN_MATCH, MAX_NONMATCH, distance_key="baseline_distance"
    )
    endpoint_passes = []
    combined_passes = []
    for cell in combined.values():
        for paths in cell.values():
            for path, result in paths.items():
                if path in ("A0A", "A0B", "A0C"):
                    count = result["end_shape"]
                    passed = count >= MIN_MATCH if path == "A0A" else count <= MAX_NONMATCH
                    result["endpoint_passed"] = passed
                    endpoint_passes.append(passed)
                combined_passes.append(result["passed"])
    return {
        "endpoint_passed": all(endpoint_passes),
        "combined_passed": all(combined_passes),
        "summary": combined,
        "baseline": baseline,
    }


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def study_metadata():
    return {
        "baseline_commit": "c7a3c83",
        "development_seed": DEVELOPMENT_SEED,
        "holdout_seed": HOLDOUT_SEED,
        "blocks": BLOCKS,
        "min_match": MIN_MATCH,
        "max_nonmatch": MAX_NONMATCH,
        "holdout_fields": HOLDOUT_FIELDS,
        "historical_freeze_sha256": digest(HISTORICAL_FREEZE),
        "source_sha256": {
            filename.name: digest(filename)
            for filename in (
                Path(__file__), Path(support.__file__), Path(bispectrum.__file__),
                Path(support.previous.__file__),
            )
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("development", "freeze", "holdout"))
    parser.add_argument("--development", type=Path)
    parser.add_argument("--freeze", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("--out must be a fresh path")
    historical = json.loads(HISTORICAL_FREEZE.read_text())["limits"]
    metadata = study_metadata()
    if args.stage == "development":
        cells = support.panel(DEVELOPMENT_SEED, BLOCKS, False, args.workers, score_block)
        limits = calibrate(cells)
        write_result(args.out, {
            "metadata": metadata, "cells": cells, "limits": limits,
            **assess(cells, limits, historical),
        })
        for name, limit in limits.items():
            print(f"{name} development gap: {limit['gap']:.8f}")
        return
    if args.development is None:
        parser.error("--development is required")
    development = json.loads(args.development.read_text())
    if development.get("metadata") != metadata:
        parser.error("development data must match the current study inputs and source hashes")
    cells = development["cells"]
    expected = {f"{scenario}/{stratum}" for scenario, stratum in product(SCENARIOS, bispectrum.STRATA)}
    if cells.keys() != expected or any(len(rows) != BLOCKS for rows in cells.values()):
        parser.error("development data must contain 32 blocks for each declared cell")
    limits = calibrate(cells)
    if not all(limit["gap"] > 0 for limit in limits.values()):
        parser.error("both development gaps must be positive")
    frozen = {**metadata, "development_sha256": digest(args.development), "limits": limits}
    if args.stage == "freeze":
        write_result(args.out, frozen)
        return
    if args.freeze is None or json.loads(args.freeze.read_text()) != frozen:
        parser.error("--freeze must match the recorded inputs and development thresholds")
    cells = support.panel(frozen["holdout_seed"], frozen["blocks"], True, args.workers, score_block)
    results = assess(cells, frozen["limits"], historical)
    write_result(args.out, {"cells": cells, **results})
    print(f"Endpoint passed: {results['endpoint_passed']}")
    print(f"Combined passed: {results['combined_passed']}")


if __name__ == "__main__":
    main()
