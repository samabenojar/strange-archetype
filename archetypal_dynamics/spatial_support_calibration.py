"""Calibrate support attenuation and validate shape and connected recurrence."""

import argparse
from dataclasses import dataclass, replace
import hashlib
from itertools import product
import json
from pathlib import Path
import platform

import numpy as np

from . import lattice_bispectrum as bispectrum
from .spatial_labelled import Density, lattice_sample, lattice_sites, observe
from .spatial_measurement_revision import (
    SUPPORTS, acceptance, distances_from, ensemble, fixed_cloud_epochs, freeze_threshold, recurrence,
)


@dataclass(frozen=True)
class SupportCorrection:
    uniform_profile: np.ndarray
    gain: np.ndarray

    def apply(self, profile, support):
        if support == "lattice":
            return (profile - self.uniform_profile) * self.gain
        return profile


def shape_law(stratum, holdout, phase=0):
    if not holdout:
        return bispectrum.panel_law(stratum, holdout=False, phase_change=phase)
    if stratum == "two_dimensional":
        return bispectrum.Law(
            ((2, 0), (0, 2), (2, 2), (1, 3)), (0.37, 0.39, 0.16, 0.05),
            (0, 0, phase, 0.53), (0, 0),
        )
    if stratum == "axial":
        return bispectrum.Law(((2, 0), (4, 0), (1, 3)), (0.50, 0.16, 0.05),
                              (0, phase, 0.74), (0, 0))
    return bispectrum.Law(((2, 2), (4, 4), (3, 1)), (0.48, 0.18, 0.05),
                          (0, phase, -0.43), (0, 0))


def fit_support(config):
    settings = config["support_fit"]
    side = config["side"]
    sites = lattice_sites(side)
    uniform = bispectrum.frame_profiles(sites, side)
    cells = list(product(enumerate(bispectrum.STRATA), settings["amplitude_scales"], (0, np.pi / 2, np.pi)))
    root = np.random.SeedSequence(settings["seed"])
    training = []
    for ((coordinate, stratum), scale, phase), seed in zip(cells, root.spawn(len(cells)), strict=True):
        law = shape_law(stratum, holdout=False, phase=phase)
        law = replace(law, amplitudes=tuple(scale * np.asarray(law.amplitudes)))
        weights = Density(law, side).weights(sites)
        if np.any(weights <= 0):
            raise ValueError("Training intensity must be positive")
        selected = lattice_sample(weights, config["count"], settings["records_per_field"],
                                  np.random.default_rng(seed))
        profiles = bispectrum.frame_profiles(sites[selected], side)
        training.append({
            "coordinate": coordinate, "stratum": stratum, "scale": scale, "phase": phase,
            "mean": profiles.mean(axis=0).tolist(), "oracle": bispectrum.oracle_profile(law).tolist(),
            "mean_se": (profiles.std(axis=0, ddof=1) / np.sqrt(len(profiles))).tolist(),
        })
    gain = estimate_gain(training, uniform)
    low, high = settings["gain_bounds"]
    return {
        "uniform_profile": uniform.tolist(), "training": training, "gain": gain.tolist(),
        "passed": bool(np.all(np.isfinite(gain) & (gain >= low) & (gain <= high))),
    }


def estimate_gain(training, uniform):
    fitted = []
    for coordinate, offset in enumerate(uniform):
        rows = [row for row in training if row["coordinate"] == coordinate]
        observed = np.array([row["mean"][coordinate] - offset for row in rows])
        oracle = np.array([row["oracle"][coordinate] for row in rows])
        fitted.append(float((observed @ oracle) / (observed @ observed)))
    return np.asarray(fitted)


def correction_from(fit):
    return SupportCorrection(np.asarray(fit["uniform_profile"]), np.asarray(fit["gain"]))


def shape_panel(config, stage, correction, progress):
    settings = config[stage]
    root = np.random.SeedSequence(settings["seed"])
    results = {}
    for stratum, seed in zip(bispectrum.STRATA, root.spawn(len(bispectrum.STRATA)), strict=True):
        a, q, r = [shape_law(stratum, stage == "holdout", phase) for phase in (0, np.pi / 2, np.pi)]
        conditions = ((a, "lattice"), (a, "continuous"), (a, "lattice"), (a, "continuous"),
                      (q, "continuous"), (r, "continuous"))
        observations = [
            ensemble(law, support, settings["blocks"], config, sub_seed, legacy=False)[0]
            for (law, support), sub_seed in zip(conditions, seed.spawn(6), strict=True)
        ]
        calibrated = [
            correction.apply(values, support)
            for values, (_, support) in zip(observations, conditions, strict=True)
        ]
        results[stratum] = {
            "corrected": distances_from(calibrated), "uncorrected": distances_from(observations),
        }
        progress(f"{stage}: {stratum} complete")
    return results


def freeze_thresholds(development):
    return {
        detector: freeze_threshold({stratum: {"revised": row[detector]} for stratum, row in development.items()})
        for detector in ("corrected", "uncorrected")
    }


def connected_epochs(laws, support, blocks, config, seed):
    detector = config["detector"]
    wash_in = config["recurrence"]["wash_in"]
    frames, cadence, records = detector["frames"], detector["cadence"], detector["records"]
    epoch_length = wash_in + frames * cadence
    times = [
        epoch * epoch_length + wash_in + frame * cadence
        for epoch in range(len(laws)) for frame in range(frames)
    ]
    schedule = {
        epoch * epoch_length: field for epoch, field in enumerate(laws[1:], start=1)
        if field != laws[epoch - 1]
    }
    profiles, _, _ = observe(
        laws[0], laws[0], support, times, blocks * records, config, np.random.default_rng(seed),
        motion=support == "continuous", turnover=support == "lattice", schedule=schedule,
    )
    return profiles.reshape(blocks, records, len(laws), frames, -1).mean(axis=1)


def recurrence_panel(config, correction, threshold, progress):
    settings = config["recurrence"]
    blocks = settings["blocks"]
    root = np.random.SeedSequence(settings["seed"])
    a = shape_law("two_dimensional", holdout=True)
    b = shape_law("two_dimensional", holdout=True, phase=np.pi)
    schedules = {"recurring": (a, b, a, b), "stationary_shape": (a, a, a, a), "one_off": (a, b, a, a)}
    results = {}
    for support, support_seed in zip(SUPPORTS, root.spawn(len(SUPPORTS)), strict=True):
        *trajectory_seeds, sentinel_seed = support_seed.spawn(len(schedules) + 1)
        rows = {}
        for (case, laws), seed in zip(schedules.items(), trajectory_seeds, strict=True):
            time_series = correction.apply(connected_epochs(laws, support, blocks, config, seed), support)
            epochs = np.moveaxis(time_series.mean(axis=2), 0, 1)
            rows[case] = recurrence_row(case, epochs, threshold, config)
            rows[case]["early_mean"] = time_series[:, :, :time_series.shape[2] // 2].mean(axis=(0, 2)).tolist()
            rows[case]["late_mean"] = time_series[:, :, time_series.shape[2] // 2:].mean(axis=(0, 2)).tolist()
            progress(f"recurrence: {support} {case} complete")
        fixed, drift = fixed_cloud_epochs(a, support, blocks, config, np.random.default_rng(sentinel_seed))
        for case, epochs in (("fixed_cloud", fixed), ("drifting_fixed_cloud", drift)):
            rows[case] = recurrence_row(case, correction.apply(epochs, support), threshold, config)
        results[support] = rows
    return results


def recurrence_row(case, epochs, threshold, config):
    row = recurrence(epochs, threshold, config)
    count = sum(row["accepted"])
    passed = count >= config["min_match_accepts"] if case == "recurring" else count <= config["max_nonmatch_accepts"]
    return dict(row, epochs=epochs.tolist(), passes=count, passed=passed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--stage", choices=("development", "holdout", "recurrence"), required=True)
    parser.add_argument("--freeze", type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("--out already exists")
    config_bytes = args.config.read_bytes()
    config_sha = hashlib.sha256(config_bytes).hexdigest()
    config = json.loads(config_bytes)
    bispectrum.verify_estimator(config["side"])
    progress = lambda line: print(line, flush=True)
    output = {"stage": args.stage, "config_sha256": config_sha, "python": platform.python_version(),
              "numpy": np.__version__}
    if args.stage == "development":
        fit = fit_support(config)
        progress(f"Support fit: {fit['gain']}")
        panel = shape_panel(config, "development", correction_from(fit), progress)
        output.update(fit=fit, panel=panel, thresholds=freeze_thresholds(panel))
    else:
        if args.freeze is None:
            parser.error("--freeze is required for validation")
        freeze_bytes = args.freeze.read_bytes()
        frozen = json.loads(freeze_bytes)
        if frozen["stage"] != "development" or frozen["config_sha256"] != config_sha:
            parser.error("--freeze must identify the development result for this configuration")
        fit = frozen["fit"]
        thresholds = frozen["thresholds"]
        correction = correction_from(fit)
        if not np.allclose(correction.gain, estimate_gain(fit["training"], correction.uniform_profile), rtol=1e-14, atol=0):
            parser.error("the frozen gain does not match the training fields")
        if thresholds != freeze_thresholds(frozen["panel"]):
            parser.error("the thresholds do not match the development distances")
        output["freeze_sha256"] = hashlib.sha256(freeze_bytes).hexdigest()
        development_passed = fit["passed"] and thresholds["corrected"]["separated"]
        if args.stage == "holdout":
            panel = shape_panel(config, "holdout", correction, progress)
            summary = {
                stratum: {
                    detector: acceptance(distances, thresholds[detector]["threshold"], config)
                    for detector, distances in row.items()
                }
                for stratum, row in panel.items()
            }
            passed = development_passed and all(row["corrected"]["passed"] for row in summary.values())
            output.update(panel=panel, summary=summary, passed=passed)
        else:
            panel = recurrence_panel(config, correction, thresholds["corrected"]["threshold"], progress)
            passed = development_passed and all(case["passed"] for rows in panel.values() for case in rows.values())
            output.update(panel=panel, passed=passed)
    with args.out.open("x") as file:
        json.dump(output, file, separators=(",", ":"), allow_nan=False)
        file.write("\n")
    progress(f"Saved {args.stage} to {args.out}")


if __name__ == "__main__":
    main()
