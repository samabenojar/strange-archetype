"""Run the nominal small-torus pilot and its labelled serial-dependence screen."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json
from pathlib import Path
import struct
import subprocess

import numpy as np

from archetypal_dynamics import lattice_bispectrum as assay


MECHANISMS = ("lattice", "movers")
STARTS = ("uniform", "compact", "dispersed")
PILOT_SEED = 28181601
SCREEN_SEEDS = {184: 28181602, 92: 28181603}
FRAMES = 640


def decode_frames(data, side, mechanism, frame_count=FRAMES):
    frames = []
    offset = 0
    count_type = struct.Struct("=I")
    for _ in range(frame_count):
        count, = count_type.unpack_from(data, offset)
        offset += count_type.size
        record = np.frombuffer(data, dtype="=f8", count=3 * count, offset=offset).reshape(-1, 3)
        offset += record.nbytes
        identities = record[:, 0].astype(int)
        points = record[:, 1:]
        if len(set(identities)) != count or not np.all((points >= 0) & (points < side)):
            raise ValueError("Invalid identities or coordinates in pilot frame")
        if mechanism == "lattice":
            expected = identities[:, None] % side, identities[:, None] // side
            if not np.array_equal(points, np.concatenate(expected, axis=1)):
                raise ValueError("Lattice point identity does not match its site")
        elif not np.array_equal(identities, np.arange(461)):
            raise ValueError("Mover identities changed between frames")
        frames.append(record)
    if offset != len(data) or len(frames[0]) != 461:
        raise ValueError("Unexpected pilot frame data")
    return frames


def persistence(series):
    centered = series - np.mean(series)
    sum_squares = centered @ centered
    if sum_squares <= len(series) * 1e-24:
        return {"lag_one": None, "tau": None, "effective_frames": None}
    correlations = [
        float(centered[:-lag] @ centered[lag:] / sum_squares)
        for lag in range(1, min(32, len(series) - 1) + 1)
    ]
    first_nonpositive = next(
        (index for index, value in enumerate(correlations) if value <= 0), len(correlations)
    )
    tau = 1 + 2 * sum(correlations[:first_nonpositive])
    return {"lag_one": correlations[0], "tau": tau, "effective_frames": len(series) / tau}


def summarize_window(frames, count, side, priority):
    counts = np.array([len(frame) for frame in frames])
    available = int(np.sum(counts >= count))
    summary = {
        "available": available,
        "frames": len(frames),
        "native_min": int(counts.min()),
        "native_median": float(np.median(counts)),
        "native_max": int(counts.max()),
    }
    if available == len(frames):
        points = np.stack([
            frame[np.argsort(priority[frame[:, 0].astype(int)])[:count], 1:]
            for frame in frames
        ])
        summary["persistence"] = [
            persistence(coordinate) for coordinate in assay.frame_profiles(points, side).T
        ]
    return summary


def run_pilot_run(job):
    binary, freeze, mechanism, family, block, steps, seed, priority_seed = job
    data = subprocess.run(
        [str(binary), mechanism, family, str(seed), str(steps)], check=True, capture_output=True
    ).stdout
    side = freeze["side"]
    frames = decode_frames(data, side, mechanism)
    rng = np.random.default_rng(priority_seed)
    summaries = {}
    for count, config in freeze["configurations"].items():
        summaries[count] = [
            summarize_window(frames[start:stop], int(count), side, rng.random(side ** 2))
            | {"window": [start, stop]}
            for start, stop in config["pilot_windows"]
        ]
    return {
        "mechanism": mechanism, "start": family, "block": block, "steps_per_frame": steps,
        "seed": seed, "priority_seed": priority_seed,
        "counts": [len(frame) for frame in frames], "summaries": summaries,
    }


def run_pilot(binary, freeze, workers):
    primary = [
        (mechanism, family, block, 20)
        for block, family, mechanism in product(range(4), STARTS, MECHANISMS)
    ]
    diagnostic = [("movers", family, block, 40) for block, family in product(range(4), STARTS)]
    seeds = np.random.SeedSequence(PILOT_SEED).spawn(len(primary) + len(diagnostic))
    jobs = [
        (binary, freeze, *design, *map(int, seed.generate_state(2, dtype=np.uint64)))
        for design, seed in zip(primary + diagnostic, seeds, strict=True)
    ]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(run_pilot_run, jobs))


def retention_parameters(pilot, count):
    result = {}
    for mechanism in MECHANISMS:
        windows = [
            window
            for run in pilot
            if run["mechanism"] == mechanism and run["steps_per_frame"] == 20
            for window in run["summaries"][str(count)]
        ]
        if any("persistence" not in window for window in windows):
            return {"available": False, "reason": f"fixed count unavailable for {mechanism}"}
        times = [metric["tau"] for window in windows for metric in window["persistence"]]
        if any(time is None for time in times):
            return {"available": False, "reason": f"persistence unestimable for {mechanism}"}
        q90 = float(np.quantile(times, 0.90))
        tau = int(np.ceil(q90))
        result[mechanism] = {
            "pilot_tau_q90": q90, "surrogate_tau": tau, "retention": (tau - 1) / (tau + 1)
        }
    return {"available": True, "supports": result}


def dependent_profile(law, mechanism, sites, count, frames, side, retention, seed):
    rng = np.random.default_rng(seed)
    refresh = rng.random(frames - 1) >= retention
    profile_indices = np.cumsum(np.r_[False, refresh])
    profiles = assay.observation_profiles(
        law, mechanism == "lattice", sites, count, side, int(profile_indices[-1]) + 1, rng
    )
    return profiles[profile_indices].mean(axis=0)


def run_screen(pilot, freeze, count):
    parameters = retention_parameters(pilot, count)
    if not parameters["available"]:
        return parameters | {"passed": False}
    config = freeze["configurations"][str(count)]
    side = freeze["side"]
    sites = np.stack(np.meshgrid(np.arange(side), np.arange(side)), axis=-1).reshape(-1, 2)
    summary = {}
    distances = {}
    sequences = np.random.SeedSequence(SCREEN_SEEDS[count]).spawn(len(assay.STRATA))
    for stratum, sequence in zip(assay.STRATA, sequences, strict=True):
        base = assay.panel_law(stratum, holdout=True)
        quadrature = assay.panel_law(stratum, holdout=True, phase_change=np.pi / 2)
        reversal = assay.panel_law(stratum, holdout=True, phase_change=np.pi)
        cases = assay.MATCHES + assay.NONMATCHES
        samples = {case: [] for case in cases}
        designs = [(base, "lattice"), (base, "movers")] * 2
        designs += [(quadrature, "movers"), (reversal, "movers")]
        for block in sequence.spawn(freeze["holdout_blocks_per_stratum"]):
            profiles = [
                dependent_profile(
                    law, mechanism, sites, count, config["frames"], side,
                    parameters["supports"][mechanism]["retention"], seed,
                )
                for (law, mechanism), seed in zip(designs, block.spawn(len(designs)), strict=True)
            ]
            pairs = ((0, 2), (1, 3), (0, 1), (0, 4), (0, 5))
            for case, (left, right) in zip(cases, pairs, strict=True):
                samples[case].append(float(np.max(abs(profiles[left] - profiles[right]))))
        rows = {}
        for case, values in samples.items():
            accepted = sum(value <= config["threshold"] for value in values)
            passed = (
                accepted >= freeze["min_match_accepts"] if case in assay.MATCHES
                else accepted <= freeze["max_nonmatch_accepts"]
            )
            rows[case] = {"accepted": accepted, "passed": passed}
        summary[stratum] = rows
        distances[stratum] = samples
    return parameters | {
        "passed": all(row["passed"] for rows in summary.values() for row in rows.values()),
        "seed": SCREEN_SEEDS[count], "threshold": config["threshold"],
        "summary": summary, "distances": distances,
    }


def write_result(path, value):
    with path.open("x") as output:
        json.dump(value, output, indent=2, allow_nan=False)
        output.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--simulator", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    freeze = json.loads(args.config.read_text())
    args.out.mkdir()
    assay.verify_estimator(freeze["side"])
    pilot = run_pilot(args.simulator.resolve(), freeze, args.workers)
    write_result(args.out / "pilot.json", {"seed": PILOT_SEED, "runs": pilot})
    for count in map(int, freeze["configurations"]):
        result = run_screen(pilot, freeze, count)
        write_result(args.out / f"dependent-{count}.json", result)
        status = "pass" if result["passed"] else "fail"
        if not result["available"]:
            status = f"unavailable ({result['reason']})"
        print(f"{count} points: {status}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
