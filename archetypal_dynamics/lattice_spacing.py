"""Measure the information gain from re-spacing the 92-point pilot frames."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import subprocess

import numpy as np

from archetypal_dynamics import lattice_bispectrum as assay
from archetypal_dynamics import lattice_feasibility as feasibility


SPACINGS = (1, 2, 4, 8, 16, 32, 64, 128)
START = 128
BUDGET = 16


def estimate_profile(coordinate, spacing, observations):
    centered = coordinate - coordinate.mean()
    variance = centered @ centered
    if variance <= len(coordinate) * 1e-24:
        raise ValueError("Flat pilot coordinate cannot estimate serial dependence")
    correlation = [
        float(centered[:-lag] @ centered[lag:] / variance)
        for lag in range(spacing, min(len(centered), observations * spacing), spacing)
    ]
    positive = next((i for i, value in enumerate(correlation) if value <= 0), len(correlation))
    tau = 1 + 2 * sum((1 - lag / observations) * value
                      for lag, value in enumerate(correlation[:positive], start=1))
    return {"lag_one": correlation[0], "effective_frames": observations / tau}


def analyze_run(job):
    binary, design, stop, spacings = job
    data = subprocess.run(
        [str(binary), design["mechanism"], design["start"], str(design["seed"]),
         str(design["steps_per_frame"]), str(stop)],
        check=True, capture_output=True,
    ).stdout
    frames = feasibility.decode_frames(data, 48, design["mechanism"], stop)[START:]
    # A single fixed priority over the diagnostic horizon keeps mover identities intact.
    priority = np.random.default_rng(design["priority_seed"]).random(48 ** 2)
    if min(map(len, frames)) < 92:
        raise ValueError("A pilot frame does not contain 92 observed points")
    points = np.stack([
        frame[np.argsort(priority[frame[:, 0].astype(int)])[:92], 1:]
        for frame in frames
    ])
    profiles = assay.frame_profiles(points, 48)
    estimates = {}
    for spacing in spacings:
        estimates[spacing] = {
            "fixed_budget": [estimate_profile(column, spacing, BUDGET) for column in profiles.T],
            "fixed_horizon": [
                estimate_profile(column, spacing, len(profiles[::spacing])) for column in profiles.T
            ],
        }
    return {key: design[key] for key in ("mechanism", "start", "block", "seed", "priority_seed")} | {
        "estimates": estimates, "min_native_count": min(map(len, frames))
    }


def summarize(runs, spacings):
    summary = {}
    for mechanism in feasibility.MECHANISMS:
        summary[mechanism] = {}
        for spacing in spacings:
            estimates = [run["estimates"][spacing] for run in runs if run["mechanism"] == mechanism]
            budget = [row for item in estimates for row in item["fixed_budget"]]
            horizon = [row for item in estimates for row in item["fixed_horizon"]]
            summary[mechanism][spacing] = {
                "lag_one_median": float(np.median([row["lag_one"] for row in budget])),
                "lag_one_q90": float(np.quantile([row["lag_one"] for row in budget], 0.90)),
                "fixed_budget_eff_median": float(np.median([row["effective_frames"] for row in budget])),
                "fixed_horizon_eff_median": float(np.median([row["effective_frames"] for row in horizon])),
            }
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", type=Path, required=True)
    parser.add_argument("--simulator", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--stop", type=int, default=2176)
    args = parser.parse_args()
    spacings = [spacing for spacing in SPACINGS if spacing * BUDGET <= args.stop - START]
    pilot = json.loads(args.pilot.read_text())["runs"]
    jobs = [(args.simulator.resolve(), run, args.stop, spacings) for run in pilot
            if run["steps_per_frame"] == 20]
    with ProcessPoolExecutor(max_workers=6) as pool:
        runs = list(pool.map(analyze_run, jobs))
    result = {
        "point_count": 92, "pilot_start": START, "pilot_stop": args.stop,
        "fixed_budget": BUDGET, "summary": summarize(runs, spacings), "runs": runs,
    }
    feasibility.write_result(args.out, result)


if __name__ == "__main__":
    main()
