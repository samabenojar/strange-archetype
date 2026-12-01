"""Freeze, run, and summarize a held-out motion transfer benchmark."""

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
from itertools import product
import json
from math import comb, sqrt
from pathlib import Path

import numpy as np

from archetypal_dynamics import lattice_endpoint_identity as identity
from archetypal_dynamics import lattice_gap_absence as detector
from archetypal_dynamics import lattice_motion_benchmark as benchmark
from archetypal_dynamics import lattice_support as support
from archetypal_dynamics.lattice_feasibility import write_result

STUDY = detector.STUDY
DETECTOR_FREEZE = STUDY / "gap-absence-results/freeze.json"
PROTOCOL = STUDY / "motion-transfer-protocol.md"
HOLDOUT_SEED = 2026120102
TEST_SEED = 2026120101
RUNS_PER_CELL = 32
ALPHA = 0.05
METRICS = ("absence", "identity", "presence", "combined")


def detector_config():
    archived = json.loads(DETECTOR_FREEZE.read_text())
    if archived["design"] != "cross_frame" or any(
        archived[key] != value for key, value in detector.inputs().items()
    ):
        raise ValueError("The detector differs from the archived stationary freeze")
    return archived


def freeze_record():
    archived = detector_config()
    files = (Path(__file__), Path(benchmark.__file__), PROTOCOL, DETECTOR_FREEZE)
    return {
        "base_commit": "657d56ff8d87bd411c9789278b1d8241e864174e",
        "hashes": {str(path.resolve().relative_to(Path.cwd())): identity.digest(path) for path in files},
        "holdout_seed": HOLDOUT_SEED,
        "test_seed": TEST_SEED,
        "runs_per_cell": RUNS_PER_CELL,
        "speeds": benchmark.SPEEDS,
        "cases": [
            {"name": case.name, "primary": case.primary, "truth": truth(case)}
            for case in benchmark.CASES
        ],
        "supports": identity.SUPPORTS,
        "renderers": identity.SCENARIOS,
        "geometries": identity.bispectrum.STRATA,
        "detector": {key: archived[key] for key in (
            "design", "limits", "endpoint_frames", "gap_frames", "minimum_frame_lag",
            "min_match", "max_nonmatch",
        )},
        "inference": {"familywise_alpha": ALPHA, "minimum_correct": identity.MIN_MATCH},
    }


def truth(case):
    return {
        "absence": case.genuine_gap,
        "identity": case.same_identity,
        "combined": case.genuine_gap and case.same_identity,
    }


def measure(points):
    early, gap, late = (points[window] for window in benchmark.WINDOWS)
    power = support.scores(points)[:, 0]
    return {
        "early_power": float(power[benchmark.EARLY].mean()),
        "late_power": float(power[benchmark.LATE].mean()),
        "cross_frame": detector.cross_frame_power(gap),
        "within_frame": float(power[benchmark.GAP].mean()),
        "shape_distance": identity.shape_distance(
            identity.endpoint_profile(early), identity.endpoint_profile(late),
        ),
    }


def decisions(scores, limits, support_name):
    absence = scores["cross_frame"] <= limits["absence"]["threshold"]
    same = scores["shape_distance"] <= limits["end_shape"][support_name]["threshold"]
    presence = min(scores["early_power"], scores["late_power"]) >= limits["presence"]["threshold"]
    return {
        "absence": bool(absence), "identity": bool(same), "presence": bool(presence),
        "combined": bool(absence and same and presence),
    }


def coefficients(epoch, frequencies):
    modes = np.rint(epoch.modes / benchmark.RADIANS_PER_SITE).astype(int)
    mapping = {}
    for mode, amplitude, phase in zip(modes, epoch.amplitudes, epoch.phases.T, strict=True):
        values = (amplitude / 2) * np.exp(1j * phase)
        mapping[tuple(mode)] = values
        mapping[tuple(-mode)] = values.conjugate()
    zero = np.zeros(len(epoch.phases), dtype=complex)
    return np.stack([mapping.get(tuple(frequency), zero) for frequency in frequencies], axis=1)


def oracle(trajectory):
    early, gap, late = trajectory.epochs
    gap_coeff = coefficients(gap, support.POWER_MODES)
    left, right = detector.FRAME_PAIRS
    cross = (gap_coeff[left] * gap_coeff[right].conjugate()).real.sum(axis=1)
    within = (abs(gap_coeff) ** 2).sum(axis=1)
    early_coeff, late_coeff = (coefficients(epoch, identity.FREQUENCIES) for epoch in (early, late))
    e_coherent, l_coherent = map(
        lambda coeff: identity.closure_profile(coeff.mean(axis=0)), (early_coeff, late_coeff),
    )
    e_instant, l_instant = (
        np.mean([identity.closure_profile(row) for row in coeff], axis=0)
        for coeff in (early_coeff, late_coeff)
    )
    return {
        "gap_cross": float(cross.mean()),
        "gap_within": float(within.mean()),
        "coherent_shape": identity.shape_distance(e_coherent, l_coherent),
        "instantaneous_shape": identity.shape_distance(e_instant, l_instant),
        "early_coherent_peak": float(max(abs(e_coherent))),
        "late_coherent_peak": float(max(abs(l_coherent))),
        "early_instantaneous_peak": float(max(abs(e_instant))),
        "late_instantaneous_peak": float(max(abs(l_instant))),
    }


def run_trajectory(job):
    case, geometry, scenario, name, seed, limits = job
    plant_seed, observation_seed = seed.spawn(2)
    trajectory = benchmark.plant(case, geometry, np.random.default_rng(plant_seed))
    points = benchmark.observe(trajectory, name, scenario, observation_seed)
    scores = measure(points)
    early, gap, late = trajectory.epochs
    phase_step = float((early.phases[-1, 0] - early.phases[0, 0]) / (len(early.phases) - 1))
    gap_phase_turns = (
        (gap.phases[-1, 0] - gap.phases[0, 0]) / (2 * np.pi) if not case.genuine_gap else None
    )
    endpoint_phase_offset = None
    if trajectory.late_geometry == geometry and case.path != "wavelength":
        phase_difference = late.phases[:, 0].mean() - early.phases[:, 0].mean()
        endpoint_phase_offset = float((phase_difference + np.pi) % (2 * np.pi) - np.pi)
    return {
        "case": case.name, "geometry": geometry, "late_geometry": trajectory.late_geometry,
        "renderer": scenario, "support": name, "seed_spawn_key": seed.spawn_key,
        "truth": truth(case), "calls": decisions(scores, limits, name),
        "scores": scores, "oracle": oracle(trajectory),
        "speed": trajectory.speed, "velocity": trajectory.velocity.tolist(),
        "direction": trajectory.direction, "early_phase_radians_per_frame": phase_step,
        "gap_phase_turns": gap_phase_turns, "endpoint_phase_offset_radians": endpoint_phase_offset,
        "gap_displacement": float(np.linalg.norm(gap.offsets[-1] - gap.offsets[0])),
        "endpoint_displacement": float(np.linalg.norm(late.offsets.mean(axis=0) - early.offsets.mean(axis=0))),
    }


def cells():
    return product(benchmark.CASES, identity.bispectrum.STRATA, identity.SCENARIOS, identity.SUPPORTS)


def jobs(limits):
    design = list(cells())
    streams = np.random.SeedSequence(HOLDOUT_SEED).spawn(len(design))
    for cell, stream in zip(design, streams, strict=True):
        for seed in stream.spawn(RUNS_PER_CELL):
            yield (*cell, seed, limits)


def wilson(successes, total):
    z = 1.959963984540054
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    radius = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return [max(0.0, center - radius), min(1.0, center + radius)]


def lower_tail(correct, n):
    target = identity.MIN_MATCH / RUNS_PER_CELL
    return sum(comb(n, i) * target ** i * (1 - target) ** (n - i) for i in range(correct + 1))


def rates(rows):
    return {
        metric: {"calls": calls, "n": len(rows), "wilson95": wilson(calls, len(rows))}
        for metric in METRICS
        for calls in [sum(row["calls"][metric] for row in rows)]
    }


def summarize(rows):
    by_cell, by_case, by_direction = defaultdict(list), defaultdict(list), defaultdict(list)
    for row in rows:
        by_cell[(row["case"], row["geometry"], row["renderer"], row["support"])].append(row)
        by_case[row["case"]].append(row)
        by_direction[(row["case"], row["geometry"], row["direction"])].append(row)

    cell_results = {}
    tests = []
    complete = True
    for case, geometry, renderer, name in cells():
        key = (case.name, geometry, renderer, name)
        samples = by_cell.pop(key, [])
        expected = truth(case)
        if len(samples) != RUNS_PER_CELL:
            complete = False
        if not samples:
            continue
        if any(row["truth"] != expected for row in samples):
            raise ValueError(f"Inconsistent planted truth in {key}")
        result = {"rates": rates(samples), "truth": expected, "primary": case.primary}
        cell_results["/".join(key)] = result
        if case.primary:
            required = ("absence", "combined", "identity") if case.genuine_gap else ("absence", "combined")
            for metric in required:
                correct = sum(row["calls"][metric] == expected[metric] for row in samples)
                tests.append({
                    "cell": "/".join(key), "metric": metric, "correct": correct,
                    "empirical_pass": correct >= identity.MIN_MATCH and len(samples) == RUNS_PER_CELL,
                    "p_lower_tail": lower_tail(correct, len(samples)),
                })

    if by_cell or len({tuple(row["seed_spawn_key"]) for row in rows}) != len(rows):
        raise ValueError("Unexpected cell or duplicate trajectory seed")
    if complete:
        for test in tests:
            test["confirmed_violation"] = test["p_lower_tail"] <= ALPHA / len(tests)
    if not complete:
        decision = "inconclusive"
    elif any(test["confirmed_violation"] for test in tests):
        decision = "fails"
    elif all(test["empirical_pass"] for test in tests):
        decision = "passes"
    else:
        decision = "inconclusive"
    return {
        "decision": decision, "complete": complete, "runs": len(rows),
        "cells": cell_results, "tests": tests,
        "cases": {case: rates(samples) for case, samples in by_case.items()},
        "directions": {"/".join(key): rates(samples) for key, samples in by_direction.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("freeze", "holdout"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--freeze", type=Path)
    parser.add_argument("--workers", type=int, default=5)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("--out must be a fresh path")
    freeze = freeze_record()
    if args.stage == "freeze":
        write_result(args.out, freeze)
        return
    if args.freeze is None or json.loads(args.freeze.read_text()) != json.loads(json.dumps(freeze)):
        parser.error("--freeze must match the current benchmark and original detector")
    args.out.mkdir(parents=True)
    limits = freeze["detector"]["limits"]
    # Retain a valid JSONL prefix even if a run is interrupted. Publish the summary
    # only after scoring the entire allocation.
    rows = []
    with (args.out / "runs.jsonl.gz").open("xb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as stream:
            with ProcessPoolExecutor(max_workers=args.workers) as pool:
                for row in pool.map(run_trajectory, jobs(limits), chunksize=2):
                    stream.write(json.dumps(row, allow_nan=False).encode() + b"\n")
                    rows.append(row)
                    if len(rows) % (12 * RUNS_PER_CELL) == 0:
                        stream.flush()
                        print(f"Scored {len(rows)} trajectories", flush=True)
    summary = summarize(rows)
    summary["freeze_sha256"] = identity.digest(args.freeze)
    summary["runs_sha256"] = identity.digest(args.out / "runs.jsonl.gz")
    write_result(args.out / "summary.json", summary)
    print(f"Transfer {summary['decision']} ({summary['runs']} trajectories)", flush=True)


if __name__ == "__main__":
    main()
