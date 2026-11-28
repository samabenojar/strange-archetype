"""Run the prespecified spatial-mechanism feasibility pilot."""

import argparse
import hashlib
from itertools import product
import json
from pathlib import Path
import platform

import numpy as np

from . import lattice_bispectrum as bispectrum
from .spatial_mechanisms import lattice_observations, mover_observations


def dependence(values, settings):
    values = np.asarray(values, dtype=float)
    empty = {
        "autocorrelation": dict.fromkeys(map(str, settings["lags"])),
        "variance_inflation": None,
        "effective_frames": None,
    }
    if not np.all(np.isfinite(values)) or np.ptp(values) <= 1e-14:
        return empty
    centered = values - values.mean()
    total = centered @ centered
    batch_means = values.reshape(settings["batches"], -1).mean(axis=1)
    inflation = float(
        (len(values) / len(batch_means)) * batch_means.var(ddof=1) / values.var(ddof=1)
    )
    return {
        "autocorrelation": {
            str(lag): float((centered[lag:] @ centered[:-lag]) / total)
            for lag in settings["lags"]
        },
        "variance_inflation": inflation,
        "effective_frames": len(values) / max(1, inflation),
    }


def describe_profiles(values, config):
    return [dependence(column, config["dependence"]) for column in values.T]


def profile_rows(points, side):
    return [
        bispectrum.frame_profiles(frame, side).tolist() if len(frame) >= 3 else [None] * 3
        for frame in points
    ]


def mechanism_run(mechanism, seed, config, *, refine=False):
    rng = np.random.default_rng(seed)
    side, duration = config["side"], config["duration"]
    settings = config[mechanism]
    population = round(config["initial_fraction"] * side**2)
    if mechanism == "lattice":
        observations = lattice_observations(side, population, duration, settings, rng)
        identities, points = zip(*observations, strict=True)
        priority_size = side**2
        speed = None
    else:
        observations = mover_observations(side, population, duration, settings, rng, refine=refine)
        points, speed = zip(*observations, strict=True)
        identities = (np.arange(population),) * duration
        priority_size = population

    priority_seed = seed.spawn(1)[0]
    priority = np.random.default_rng(priority_seed).permutation(priority_size)
    counts = np.array([len(frame) for frame in points])
    native = profile_rows(points, side)
    windows = []
    for budget in config["measurement"]:
        count, frames = budget["count"], budget["frames"]
        for start in range(config["start"], duration - frames + 1, frames):
            stop = start + frames
            eligible = counts[start:stop] >= count
            window = {
                "start": start,
                "stop": stop,
                "count": count,
                "frames": frames,
                "native_count_min": int(counts[start:stop].min()),
                "native_count_max": int(counts[start:stop].max()),
                "frames_meeting_count": int(eligible.sum()),
                "count_eligible": bool(eligible.all()),
                "count_dependence": dependence(counts[start:stop], config["dependence"]),
                "native_dependence": describe_profiles(np.array(native[start:stop], dtype=float), config),
            }
            if window["count_eligible"]:
                selected = [
                    np.argsort(priority[ids])[:count] for ids in identities[start:stop]
                ]
                clouds = np.stack([
                    frame[index] for frame, index in zip(points[start:stop], selected, strict=True)
                ])
                reduced = bispectrum.frame_profiles(clouds, side)
                members = [
                    ids[index] for ids, index in zip(identities[start:stop], selected, strict=True)
                ]
                retained = [
                    len(np.intersect1d(first, second)) / count
                    for first, second in zip(members[:-1], members[1:], strict=True)
                ]
                window.update(
                    thinned_profile=reduced.tolist(),
                    thinned_mean=reduced.mean(axis=0).tolist(),
                    thinned_dependence=describe_profiles(reduced, config),
                    mean_consecutive_identity_retention=float(np.mean(retained)),
                )
            windows.append(window)
    return {
        "seed_spawn_key": seed.spawn_key,
        "priority_spawn_key": priority_seed.spawn_key,
        "step_size": settings["dt"] / (2 if refine else 1) if speed is not None else None,
        "counts": counts.tolist(),
        "native_profile": native,
        "mean_speed": speed,
        "windows": windows,
    }


def stress_observation(law, lattice, sites, count, frames, side, retention, rng):
    mode = bispectrum.transform(np.asarray(law.modes), bispectrum.SYMMETRIES[rng.integers(8)])
    modes = (2 * np.pi / side) * mode
    origin = rng.uniform(0, side, 2)
    phase = np.asarray(law.phases) - origin @ modes.T
    amplitudes = np.asarray(law.amplitudes)
    drift = np.arange(frames)[:, None] * law.velocity
    if lattice:
        refresh = np.r_[True, rng.random(frames - 1) >= retention]
        density = 1 + np.cos(sites @ modes.T + phase) @ amplitudes
        probabilities = np.broadcast_to(density * count / len(sites), (refresh.sum(), len(sites)))
        clouds = bispectrum.lattice_points(sites, probabilities, count, rng)
        points = (clouds[np.cumsum(refresh) - 1] + np.rint(drift)[:, None]) % side
    else:
        phases = np.broadcast_to(phase, (frames, len(phase)))
        points = bispectrum.continuous_points(modes, phases, amplitudes, side, count, rng)
        refresh = rng.random((frames - 1, count)) >= retention
        for frame, redraw in enumerate(refresh, start=1):
            points[frame, ~redraw] = points[frame - 1, ~redraw]
        points = (points + drift[:, None]) % side
    return bispectrum.frame_profiles(points, side)


def stress_panel(config):
    settings = config["synthetic"]
    side = config["side"]
    sites = np.indices((side, side)).reshape(2, -1).T
    cells = list(product(config["measurement"], settings["retention"], bispectrum.STRATA))
    seeds = np.random.SeedSequence(settings["seed"]).spawn(len(cells))
    results = {}
    for (budget, retention, stratum), seed in zip(cells, seeds, strict=True):
        count, frames = budget["count"], budget["frames"]
        distances = {case: [] for case in bispectrum.MATCHES + bispectrum.NONMATCHES}
        baseline_dependence = {"lattice": [], "movers": []}
        baseline_law = bispectrum.panel_law(stratum, holdout=True)
        quadrature = bispectrum.panel_law(stratum, holdout=True, phase_change=np.pi / 2)
        reversal = bispectrum.panel_law(stratum, holdout=True, phase_change=np.pi)
        designs = (
            (baseline_law, True), (baseline_law, False),
            (baseline_law, True), (baseline_law, False),
            (quadrature, False), (reversal, False),
        )
        for block in seed.spawn(settings["blocks"]):
            observations = [
                stress_observation(law, lattice, sites, count, frames, side, retention,
                                   np.random.default_rng(observation_seed))
                for (law, lattice), observation_seed in zip(designs, block.spawn(6), strict=True)
            ]
            for support, values in zip(baseline_dependence, observations[:2], strict=True):
                baseline_dependence[support].append(describe_profiles(values, config))
            lattice, continuous, lattice_rep, continuous_rep, shifted, reversed_phase = [
                observation.mean(axis=0) for observation in observations
            ]
            pairs = (
                (lattice, lattice_rep), (continuous, continuous_rep), (lattice, continuous),
                (lattice, shifted), (lattice, reversed_phase),
            )
            for case, (left, right) in zip(distances, pairs, strict=True):
                distances[case].append(float(np.max(abs(left - right))))
        accepts = {
            case: sum(distance <= budget["threshold"] for distance in values)
            for case, values in distances.items()
        }
        passed = all(accepts[case] >= settings["min_match_accepts"] for case in bispectrum.MATCHES)
        passed &= all(accepts[case] <= settings["max_nonmatch_accepts"] for case in bispectrum.NONMATCHES)
        results.setdefault(count, {}).setdefault(retention, {})[stratum] = {
            "seed_spawn_key": seed.spawn_key,
            "accepts": accepts,
            "passed": passed,
            "distances": distances,
            "baseline_dependence": baseline_dependence,
        }
    return results


def check_gates(config, mechanisms, stress, speed_difference):
    count_pass = True
    coverage_pass = True
    for support, runs in mechanisms.items():
        for run in runs:
            for window in run["windows"]:
                if not window["count_eligible"]:
                    count_pass = False
                    coverage_pass = False
                    window["dependence_covered"] = False
                    continue
                baselines = [
                    row
                    for stratum in stress[window["count"]][0.9].values()
                    for row in stratum["baseline_dependence"][support]
                ]
                limits = []
                for coordinate in zip(*baselines, strict=True):
                    finite = [
                        row["variance_inflation"] for row in coordinate
                        if row["variance_inflation"] is not None
                    ]
                    limits.append(float(np.quantile(finite, 0.9)) if finite else None)
                covered = all(
                    limit is not None and observed["variance_inflation"] is not None
                    and observed["variance_inflation"] <= limit
                    for observed, limit in zip(window["thinned_dependence"], limits, strict=True)
                )
                window["stress_inflation_limits"] = limits
                window["dependence_covered"] = covered
                coverage_pass &= covered
    synthetic_pass = all(
        row["passed"]
        for budget in stress.values()
        for retention in config["synthetic"]["required_retention"]
        for row in budget[retention].values()
    )
    return {
        "estimator_verification": True,
        "count_eligibility": count_pass,
        "temporal_dependence_coverage": coverage_pass,
        "synthetic_holdout": synthetic_pass,
        "mover_refinement": speed_difference <= config["refinement_max_mean_speed_difference"],
    }


def run(config):
    oracle = bispectrum.verify_estimator(config["side"])
    mechanisms = {
        mechanism: [
            mechanism_run(mechanism, seed, config)
            for seed in np.random.SeedSequence(config[mechanism]["seed"]).spawn(config["runs_per_mechanism"])
        ]
        for mechanism in ("lattice", "movers")
    }
    refinement_seed = np.random.SeedSequence(config["movers"]["seed"]).spawn(1)[0]
    refinement = mechanism_run("movers", refinement_seed, config, refine=True)
    start = config["start"]
    speed_difference = float(abs(
        np.mean(refinement["mean_speed"][start:])
        - np.mean(mechanisms["movers"][0]["mean_speed"][start:])
    ))
    stress = stress_panel(config)
    gates = check_gates(config, mechanisms, stress, speed_difference)
    if all(gates.values()):
        recommendation = "proceed to protocol freeze"
    elif not gates["mover_refinement"]:
        recommendation = "revise integration and reassess"
    else:
        recommendation = "revise measurement"
    return {
        "environment": {"python": platform.python_version(), "numpy": np.__version__},
        "config": config,
        "oracle_distances": oracle,
        "mechanisms": mechanisms,
        "mover_refinement": refinement,
        "refinement_mean_speed_difference": speed_difference,
        "synthetic_stress": stress,
        "gates": gates,
        "recommendation": recommendation,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("--out already exists")
    config_bytes = args.config.read_bytes()
    results = run(json.loads(config_bytes))
    results["config_sha256"] = hashlib.sha256(config_bytes).hexdigest()
    with args.out.open("x") as stream:
        json.dump(results, stream, separators=(",", ":"), allow_nan=False)
        stream.write("\n")
    print(json.dumps({"gates": results["gates"], "recommendation": results["recommendation"]}, indent=2))


if __name__ == "__main__":
    main()
