"""Develop and validate spatial measurement on independently seeded labelled fields."""

import argparse
import hashlib
from itertools import product
import json
from pathlib import Path
import platform

import numpy as np

from . import lattice_bispectrum as bispectrum
from .spatial_labelled import Density, lattice_sample, lattice_sites, observe


SUPPORTS = ("lattice", "continuous")
CASES = bispectrum.MATCHES + bispectrum.NONMATCHES
ARMS = {"local": (True, False), "turnover": (False, True), "combined": (True, True)}


def distance(left, right):
    return np.max(np.abs(left - right), axis=-1)


def recurrence(epochs, threshold, config):
    """Decide if four ordered profiles contain two separated, repeated regimes."""
    first, second, third, fourth = epochs
    minimum_magnitude = np.max(abs(epochs), axis=-1).min(axis=0)
    repeats = np.maximum(distance(first, third), distance(second, fourth))
    separation = np.min([distance(a, b) for a, b in product((first, third), (second, fourth))], axis=0)
    return {
        "minimum_magnitude": minimum_magnitude.tolist(),
        "repeat_distance": repeats.tolist(),
        "minimum_separation": separation.tolist(),
        "accepted": (
            (minimum_magnitude >= config["nontriviality_floor"])
            & (repeats <= threshold)
            & (separation > max(threshold, config["regime_separation_floor"]))
        ).tolist(),
    }


def iid_reference(law, support, config, rng):
    density = Density(law, config["side"])
    count, records = config["count"], config["diagnostics"]["reference_records"]
    if support == "lattice":
        sites = lattice_sites(density.side)
        points = sites[lattice_sample(density.weights(sites), count, records, rng)]
    else:
        points = density.sample(count, records, rng)
    return bispectrum.frame_profiles(points, density.side)


def window_summary(profiles, baseline):
    averages = profiles.mean(axis=1)
    errors = averages[:, 2] - baseline
    pairs = distance(averages[::2], averages[1::2])
    return {
        "mean": averages.mean(axis=0).tolist(),
        "target_bias": float(errors.mean()),
        "record_sd_target": float(errors.std(ddof=1)),
        "bias_mc_se_excluding_reference": float(errors.std(ddof=1) / np.sqrt(len(errors))),
        "independent_pair_distance_mean": float(pairs.mean()),
        "independent_pair_distance_q95": float(np.quantile(pairs, 0.95)),
    }


def diagnostic_panel(config):
    settings = config["diagnostics"]
    law = bispectrum.panel_law("two_dimensional", holdout=True)
    perturbed = bispectrum.panel_law("two_dimensional", holdout=True, phase_change=np.pi)
    seed = np.random.SeedSequence(settings["seed"])
    results = {}
    for support, support_seed in zip(SUPPORTS, seed.spawn(2), strict=True):
        reference_seed, *arm_seeds = support_seed.spawn(1 + len(ARMS))
        reference = iid_reference(law, support, config, np.random.default_rng(reference_seed))
        baseline = float(reference[:, 2].mean())
        results[support] = {
            "reference_mean": reference.mean(axis=0).tolist(),
            "reference_mc_se": float(reference[:, 2].std(ddof=1) / np.sqrt(len(reference))),
            "arms": {},
        }
        for (arm, (motion, turnover)), arm_seed in zip(ARMS.items(), arm_seeds, strict=True):
            group = {}
            results[support]["arms"][arm] = group
            for initial, draw_seed in zip((law, perturbed), arm_seed.spawn(2), strict=True):
                stationary = initial == law
                profiles, _, changes = observe(
                    law, initial, support, range(settings["horizon"]), settings["records"],
                    config, np.random.default_rng(draw_seed), motion=motion, turnover=turnover,
                    track_changes=stationary,
                )
                summaries = {}
                for cadence in settings["cadences"]:
                    sampled = profiles[:, ::cadence]
                    fixed_count = {n: sampled[:, :n] for n in settings["sample_counts"]}
                    rows = {f"{n}_frames": values for n, values in fixed_count.items()}
                    rows["256_time_units"] = profiles[:, :256:cadence]
                    summaries[cadence] = {key: window_summary(values, baseline) for key, values in rows.items()}
                row = {"windows": summaries}
                if stationary:
                    centered = profiles - profiles.mean(axis=1, keepdims=True)
                    lag1 = (centered[:, 1:] * centered[:, :-1]).sum(axis=1) / (centered**2).sum(axis=1)
                    row["median_lag_one_correlation"] = np.median(lag1, axis=0).tolist()
                    row["mean_accepted_move_fraction"] = float(np.mean(changes))
                group["stationary" if stationary else "perturbed"] = row
    return {"continuous_oracle": bispectrum.oracle_profile(law).tolist(), "supports": results}


def ensemble(law, support, blocks, config, seed, *, legacy):
    detector = config["detector"]
    times = range(0, detector["cadence"] * detector["frames"], detector["cadence"])
    records = detector["records"]
    profile, dense, _ = observe(
        law, law, support, times, blocks * records, config, np.random.default_rng(seed),
        motion=support == "continuous", turnover=support == "lattice",
        legacy_subset=slice(0, None, records) if legacy else None,
    )
    revised = profile.reshape(blocks, records, detector["frames"], -1).mean(axis=(1, 2))
    return revised, dense.mean(axis=0) if legacy else None


def distances_from(observations):
    a, b, a_rep, b_rep, quadrature, reversal = observations
    pairs = ((a, a_rep), (b, b_rep), (a, b), (a, quadrature), (a, reversal))
    return {name: distance(*pair).tolist() for name, pair in zip(CASES, pairs, strict=True)}


def shape_panel(config, stage, progress):
    settings = config[stage]
    holdout = stage == "holdout"
    root = np.random.SeedSequence(settings["seed"])
    results = {}
    for stratum, stratum_seed in zip(bispectrum.STRATA, root.spawn(len(bispectrum.STRATA)), strict=True):
        a = bispectrum.panel_law(stratum, holdout=holdout)
        q = bispectrum.panel_law(stratum, holdout=holdout, phase_change=np.pi / 2)
        r = bispectrum.panel_law(stratum, holdout=holdout, phase_change=np.pi)
        conditions = ((a, "lattice"), (a, "continuous"), (a, "lattice"), (a, "continuous"),
                      (q, "continuous"), (r, "continuous"))
        observations = [
            ensemble(law, support, settings["blocks"], config, seed, legacy=holdout)
            for (law, support), seed in zip(conditions, stratum_seed.spawn(6), strict=True)
        ]
        results[stratum] = {
            "revised": distances_from([result[0] for result in observations]),
        }
        if holdout:
            results[stratum]["original"] = distances_from([result[1] for result in observations])
        progress(f"{stage}: {stratum} complete")
    return results


def freeze_threshold(development):
    matches = [
        value
        for cell in development.values()
        for category in bispectrum.MATCHES
        for value in cell["revised"][category]
    ]
    match_q95 = float(np.quantile(matches, 0.95))
    phase_q10s = [
        float(np.quantile(cell["revised"][category], 0.1))
        for cell in development.values()
        for category in bispectrum.NONMATCHES
    ]
    min_nonmatch_q10 = min(phase_q10s)
    separated = match_q95 < min_nonmatch_q10
    return {
        "match_q95": match_q95, "min_nonmatch_q10": min_nonmatch_q10, "separated": separated,
        "threshold": (match_q95 + min_nonmatch_q10) / 2 if separated else match_q95,
    }


def acceptance(distances, threshold, config):
    counts = {case: sum(value <= threshold for value in distances[case]) for case in CASES}
    passed = all(counts[case] >= config["min_match_accepts"] for case in bispectrum.MATCHES)
    passed &= all(counts[case] <= config["max_nonmatch_accepts"] for case in bispectrum.NONMATCHES)
    return {"counts": counts, "passed": passed}


def fixed_cloud_epochs(law, support, blocks, config, rng):
    side, count = config["side"], config["count"]
    density = Density(law, side)
    if support == "lattice":
        sites = lattice_sites(side)
        points = sites[lattice_sample(density.weights(sites), count, blocks, rng)]
    else:
        points = density.sample(count, blocks, rng)
    fixed = np.broadcast_to(points, (4,) + points.shape)
    drift = np.arange(4)[:, None, None, None] * np.array([7, -5])
    return bispectrum.frame_profiles(fixed, side), bispectrum.frame_profiles((fixed + drift) % side, side)


def recurrence_panel(config, threshold, progress):
    settings = config["recurrence"]
    root = np.random.SeedSequence(settings["seed"])
    a = bispectrum.panel_law("two_dimensional", holdout=True)
    b = bispectrum.panel_law("two_dimensional", holdout=True, phase_change=np.pi)
    results = {}
    for support, support_seed in zip(SUPPORTS, root.spawn(2), strict=True):
        seeds = support_seed.spawn(7)
        first, third, stationary_2, stationary_4, second, fourth = [
            ensemble(law, support, settings["blocks"], config, seed, legacy=False)[0]
            for law, seed in zip((a, a, a, a, b, b), seeds[:6], strict=True)
        ]
        fixed, drift = fixed_cloud_epochs(a, support, settings["blocks"], config, np.random.default_rng(seeds[6]))
        cases = {
            "recurring": np.stack((first, second, third, fourth)),
            "stationary_shape": np.stack((first, stationary_2, third, stationary_4)),
            "one_off": np.stack((first, second, third, stationary_4)),
            "fixed_cloud": fixed,
            "drifting_fixed_cloud": drift,
        }
        rows = {}
        for case, epochs in cases.items():
            scores = recurrence(epochs, threshold, config)
            count = sum(scores["accepted"])
            passed = count >= config["min_match_accepts"] if case == "recurring" else count <= config["max_nonmatch_accepts"]
            rows[case] = dict(scores, epochs=epochs.tolist(), passes=count, passed=passed)
        results[support] = rows
        progress(f"recurrence: {support} complete")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--stage", choices=("diagnostics", "development", "holdout", "recurrence"), required=True)
    parser.add_argument("--freeze", type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("--out already exists")
    config_bytes = args.config.read_bytes()
    config_sha = hashlib.sha256(config_bytes).hexdigest()
    config = json.loads(config_bytes)
    bispectrum.verify_estimator(config["side"])
    progress = lambda line: print(line, flush=True)
    output = {
        "stage": args.stage,
        "config_sha256": config_sha,
        "python": platform.python_version(),
        "numpy": np.__version__,
    }
    if args.stage == "diagnostics":
        output["results"] = diagnostic_panel(config)
    elif args.stage == "development":
        panel = shape_panel(config, args.stage, progress)
        output.update(panel=panel, freeze=freeze_threshold(panel))
    else:
        if args.freeze is None:
            parser.error("--freeze is required for holdout and recurrence")
        freeze_bytes = args.freeze.read_bytes()
        development = json.loads(freeze_bytes)
        if development["stage"] != "development" or development["config_sha256"] != config_sha:
            parser.error("--freeze must identify the development result for this configuration")
        freeze = development["freeze"]
        if freeze != freeze_threshold(development["panel"]):
            parser.error("the frozen threshold does not match development distances")
        output["freeze_sha256"] = hashlib.sha256(freeze_bytes).hexdigest()
        threshold = freeze["threshold"]
        if args.stage == "holdout":
            panel = shape_panel(config, args.stage, progress)
            summary = {}
            for stratum, distances in panel.items():
                summary[stratum] = {
                    "revised": acceptance(distances["revised"], threshold, config),
                    "original": acceptance(distances["original"], config["original_threshold"], config),
                }
            passed = freeze["separated"] and all(row["revised"]["passed"] for row in summary.values())
            output.update(panel=panel, summary=summary, passed=passed)
        else:
            panel = recurrence_panel(config, threshold, progress)
            passed = freeze["separated"] and all(case["passed"] for rows in panel.values() for case in rows.values())
            output.update(panel=panel, passed=passed)
    with args.out.open("x") as file:
        json.dump(output, file, separators=(",", ":"), allow_nan=False)
        file.write("\n")
    progress(f"Saved {args.stage} to {args.out}")


if __name__ == "__main__":
    main()
