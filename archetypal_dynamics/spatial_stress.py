"""Develop and validate a connected labelled spatial stress benchmark."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from itertools import product
import json
import os
from pathlib import Path
import platform
import tarfile

import numpy as np

from . import lattice_bispectrum as bispectrum
from . import spatial_coverage as coverage
from . import spatial_labelled as labelled
from . import spatial_mechanisms as mechanisms
from . import spatial_support_calibration as calibration
from .spatial_measurement_revision import acceptance, distances_from

ROOT = Path("experiments/spatial-mechanism-feasibility")
CONFIG = ROOT / "connected-stress/config.json"
SUPPORTS = ("lattice", "continuous")
CASES = {"recurring": (0, 1, 0, 1), "stationary_shape": (0, 0, 0, 0),
         "one_off": (0, 1, 0, 0), "fixed_cloud": (0, 0, 0, 0),
         "drifting_fixed_cloud": (0, 0, 0, 0)}
LAGS = {"lags": [1, 2, 4, 8, 16, 32], "batches": 8}


@dataclass(frozen=True)
class ScaledIntensity:
    density: labelled.Density
    scales: np.ndarray

    @property
    def side(self):
        return self.density.side

    def weights(self, points):
        return 1 + self.scales[:, None] * (self.density.weights(points) - 1)

    def sample(self, count, records, rng):
        points = self.density.sample(count, records, rng)
        use_uniform = rng.random((records, count)) >= self.scales[:, None]
        points[use_uniform] = rng.uniform(0, self.side, (use_uniform.sum(), 2))
        return points


def observe(laws, support, times, records, config, rng, step, fixed=None):
    count, side = config["count"], config["side"]
    epoch_length = config["wash_in"] + config["frames"] * config["cadence"]
    fields = [labelled.Density(law, side) for law in laws]
    if support == "continuous":
        scales = rng.uniform(config["min_intensity"], 1, (len(fields), records))
        for epoch in range(1, len(fields)):
            carry = rng.random(records) < config["intensity_carry"]
            scales[epoch, carry] = scales[epoch - 1, carry]
        fields = [ScaledIntensity(field, scale) for field, scale in zip(fields, scales, strict=True)]
    initial = fields[0]
    wanted = times.ravel()
    schedule = {epoch * epoch_length - 1: field for epoch, field in enumerate(fields[1:], 1)}
    duration = int(wanted[-1]) + 1
    if fixed:
        if support == "lattice":
            sites = labelled.lattice_sites(side)
            points = sites[labelled.lattice_sample(initial.weights(sites), count, records, rng)]
        else:
            points = initial.sample(count, records, rng)
        shift = np.stack((wanted, 2 * wanted), axis=1) if fixed == "drifting_fixed_cloud" else np.zeros((len(wanted), 2))
        return (points[:, None] + shift[None, :, None]) % side
    if support == "lattice":
        states = labelled.lattice_steps(initial, initial, count, records, duration, 0,
                                        config["turnover_attempt"], rng, schedule=schedule)
    else:
        states = labelled.continuous_steps(initial, initial, count, records, duration, step,
                                           0, rng, schedule=schedule)
    coordinates = np.empty((records, len(wanted), count, 2))
    indices = {time: index for index, time in enumerate(wanted)}
    for time, (points, _, sites) in enumerate(states):
        if time in indices:
            coordinates[:, indices[time]] = points if sites is None else sites[points]
    return coordinates


def archive(path, **arrays):
    temporary = path.with_suffix(".partial.npz")
    np.savez_compressed(temporary, **arrays)
    os.replace(temporary, path)


def trajectory_window(profiles):
    epochs = [coverage.epoch_summary(epoch, LAGS) for epoch in profiles]
    return {"epochs": epochs, "maxima": coverage.trajectory_maxima(epochs)}


def metrics(profiles):
    means = profiles.mean(axis=2)
    centered = profiles - means[:, :, None]
    batch_means = centered.reshape(len(profiles), 4, 8, 8, 3).mean(axis=3)
    noise = batch_means.var(axis=2, ddof=1)
    inflation = 8 * noise / centered.var(axis=2, ddof=1)
    return {
        "median_within_inflation": np.median(inflation, axis=(0, 1)).tolist(),
        "median_within_sd": np.median(centered.std(axis=2, ddof=1), axis=(0, 1)).tolist(),
        "median_epoch_mean_range": np.median(np.ptp(means, axis=1), axis=0).tolist(),
        "median_epoch_variance_to_batch_prediction": np.median(
            means.var(axis=1, ddof=1) / (noise.mean(axis=1) / 8), axis=0
        ).tolist(),
    }


def profile_array(rows):
    return np.asarray([[epoch["profiles"] for epoch in row["epochs"]] for row in rows])


def read_development(pilot_dir, original):
    raw_reference = coverage.read_json(pilot_dir / "pilot-reference.json")["rows"]
    diagnosis = {}
    pilot_movers = {}
    for cadence in (8, 16, 32):
        schedule = f"frames-{cadence}"
        mover_rows = [coverage.read_json(path)["result"]["schedules"][schedule]
                      for path in sorted((pilot_dir / "pilot-mechanisms").glob("movers-*.json"))]
        assert len(mover_rows) == 12
        pilot_movers[cadence] = mover_rows
        diagnosis[schedule] = {
            "movers": metrics(profile_array(mover_rows)),
            "continuous": metrics(profile_array([row[schedule] for row in raw_reference["continuous"]])),
        }
    with tarfile.open(original) as saved:
        original_rows = []
        for member in sorted(saved.getnames()):
            if Path(member).name.startswith("mechanisms-movers-"):
                original_rows.append(json.load(saved.extractfile(member))["result"])
    assert len(original_rows) == 32
    diagnosis["earlier_movers"] = metrics(profile_array(original_rows))
    return diagnosis, pilot_movers[8], original_rows


def label_job(path, identity, config, times, support, laws, seed, step, records, fixed, reference):
    output = path.with_suffix(".json")
    if output.exists():
        completed = coverage.read_json(output)
        if completed["identity"] != identity or not path.exists():
            raise ValueError(f"Incompatible checkpoint {output}")
        return completed["result"]
    coords = observe(laws, support, times, records, config, np.random.default_rng(seed), step, fixed)
    scores = bispectrum.frame_profiles(coords, config["side"]).reshape(records, *times.shape, 3)
    if reference:
        result = [trajectory_window(row) for row in scores]
    else:
        result = scores.mean(axis=(0, 2)).tolist()
    archive(path, times=times, coordinates=coords.reshape(records, *times.shape, config["count"], 2),
            profiles=scores)
    coverage.write_json(output, {"identity": identity, "result": result})
    return result


def labels(out, identity, config, times, cells, seed, step, records, workers, reference=False):
    streams = np.random.SeedSequence(seed).spawn(len(cells))
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = []
        for (name, support, laws, fixed), stream in zip(cells, streams, strict=True):
            metadata = dict(identity, job=name, seed=seed, spawn_key=list(stream.spawn_key), motion=step)
            futures.append(pool.submit(label_job, out / f"{name}.npz", metadata, config, times,
                                       support, laws, stream, step, records, fixed, reference))
        return [future.result() for future in futures]


def reference(out, identity, config, times, support, seed, step, workers):
    cells = [(f"{support}-{stratum}-{batch}", support,
              (calibration.shape_law(stratum, True),) * 4, None)
             for stratum, batch in product(bispectrum.STRATA, range(4))]
    rows = sum(labels(out, identity, config, times, cells, seed, step, 16, workers, reference=True), [])
    maxima = np.asarray([row["maxima"] for row in rows], dtype=float)
    if not np.isfinite(maxima).all():
        raise ValueError("Undefined labelled reference")
    return {"limits": np.quantile(maxima, .9, axis=0).tolist(), **metrics(profile_array(rows))}


def develop(out, identity, config, times, workers, pilot_dir, original):
    diagnosis, recent, earlier = read_development(pilot_dir, original)
    candidates = []
    for index, step in enumerate(config["motion_steps"]):
        row = reference(out / f"motion-{index}", identity, config, times, "continuous",
                        config["seeds"]["development"] + index, step, workers)
        row["pilot"] = coverage.coverage_decision(recent, row["limits"], 9)
        row["earlier"] = coverage.coverage_decision(earlier, row["limits"], 24)
        candidates.append(dict(row, step=step))
        print(f"Development motion {step}: {row['pilot']['covered']} / {row['earlier']['covered']}", flush=True)
    qualified = [row for row in candidates if row["pilot"]["passed"] and row["earlier"]["passed"]]
    selected = qualified[0] if qualified else max(candidates, key=lambda row: (
        min(row["pilot"]["covered"]) / 12 + min(row["earlier"]["covered"]) / 32, row["step"]
    ))
    return {"identity": identity, "diagnosis": diagnosis, "candidates": candidates,
            "motion": selected["step"], "development_covered": bool(qualified)}


def validate(out, identity, config, times, workers, motion, frozen):
    correction = calibration.correction_from(frozen["fit"])
    threshold = frozen["thresholds"]["corrected"]["threshold"]
    blocks = range(32)
    conditions = (("lattice", 0), ("continuous", 0), ("lattice", 0),
                  ("continuous", 0), ("continuous", np.pi / 2), ("continuous", np.pi))
    cells = [(f"{stratum}-{condition}-{block}", support,
              (calibration.shape_law(stratum, True, phase),), None)
             for stratum in bispectrum.STRATA
             for condition, (support, phase) in enumerate(conditions) for block in blocks]
    values = np.asarray(labels(out / "shape", identity, config, times[:1], cells,
                               config["seeds"]["shape"], motion, 32, workers)).reshape(3, 6, 32, 3)
    shape = {}
    for stratum, rows in zip(bispectrum.STRATA, values, strict=True):
        corrected = [correction.apply(row, support) for row, (support, _) in zip(rows, conditions, strict=True)]
        distances = distances_from(corrected)
        shape[stratum] = {"distances": distances, **acceptance(distances, threshold, config)}
    coverage.write_json(out / "shape.json", shape)
    print("Completed all labelled shape groups", flush=True)
    phases = (calibration.shape_law("two_dimensional", True), calibration.shape_law("two_dimensional", True, np.pi))
    cells = [(f"{support}-{case}-{block}", support, tuple(phases[p] for p in sequence),
              case if case.endswith("fixed_cloud") else None)
             for support in SUPPORTS for case, sequence in CASES.items() for block in blocks]
    values = np.asarray(labels(out / "recurrence", identity, config, times, cells,
                               config["seeds"]["recurrence"], motion, 32, workers)).reshape(2, len(CASES), 32, 4, 3)
    recurrence = {
        support: {case: calibration.recurrence_row(case, np.moveaxis(correction.apply(row, support), 0, 1),
                                                    threshold, config)
                  for case, row in zip(CASES, rows, strict=True)}
        for support, rows in zip(SUPPORTS, values, strict=True)
    }
    return {"identity": identity, "motion": motion, "threshold": threshold, "shape": shape,
            "recurrence": recurrence, "passed": all(row["passed"] for row in shape.values())
            and all(row["passed"] for cases in recurrence.values() for row in cases.values())}


def measure(path, identity, config, pilot, times, mechanism, seed):
    output = path.with_suffix(".json")
    if output.exists():
        previous = coverage.read_json(output)
        if previous["identity"] != identity or not path.exists():
            raise ValueError(f"Incompatible checkpoint {output}")
        return previous["result"]
    rng = np.random.default_rng(seed)
    priority_rng = np.random.default_rng(seed.spawn(1)[0])
    side = config["side"]
    count = config["count"]
    duration = 4 * (config["wash_in"] + config["frames"] * config["cadence"])
    population = round(pilot["initial_fraction"] * side**2)
    if mechanism == "lattice":
        observations = mechanisms.lattice_observations(side, population, duration, pilot[mechanism], rng)
        priority = priority_rng.permutation(side**2)
    else:
        ids = np.arange(population)
        observations = ((ids, points) for points, _ in
                        mechanisms.mover_observations(side, population, duration, pilot[mechanism], rng))
        priority = priority_rng.permutation(population)
    native_counts = []
    coordinates = np.full((times.size, count, 2), np.nan)
    selected_ids = np.full((times.size, count), -1, dtype=int)
    indexes = {time: index for index, time in enumerate(times.ravel())}
    for time, (ids, points) in enumerate(observations):
        native_counts.append(len(ids))
        if time in indexes and len(ids) >= count:
            chosen = np.argsort(priority[ids])[:count]
            coordinates[indexes[time]] = points[chosen]
            selected_ids[indexes[time]] = ids[chosen]
    if len(native_counts) != duration:
        raise ValueError("Wrong trajectory duration")
    valid = np.asarray(native_counts)[times.ravel()] >= count
    scores = np.full((times.size, 3), np.nan)
    if valid.any():
        scores[valid] = bispectrum.frame_profiles(coordinates[valid], side)
    if not np.isfinite(scores[valid]).all():
        raise ValueError("Nonfinite profile on a count-eligible frame")
    result = trajectory_window(scores.reshape(*times.shape, 3))
    archive(path, times=times, native_counts=native_counts, coordinates=coordinates,
            selected_ids=selected_ids, profiles=scores)
    coverage.write_json(output, {"identity": identity, "result": result})
    return result


def fresh(out, identity, config, pilot, times, workers, limits):
    location = out / "mechanisms"
    location.mkdir(exist_ok=True)
    cells = list(product(("lattice", "movers"), range(32)))
    seed = config["seeds"]["mechanisms"]
    streams = np.random.SeedSequence(seed).spawn(len(cells))
    groups = {"lattice": [], "movers": []}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs = [(name, pool.submit(measure, location / f"{name}-{index:02d}.npz",
                                   dict(identity, seed=seed, spawn_key=list(stream.spawn_key)),
                                   config, pilot, times, name, stream))
                for (name, index), stream in zip(cells, streams, strict=True)]
        for name, job in jobs:
            groups[name].append(job.result())
    decisions = {name: coverage.coverage_decision(rows, limits[support]["limits"], 24)
                 for (name, rows), support in zip(groups.items(), SUPPORTS, strict=True)}
    return {"identity": identity, "decisions": decisions, "passed": all(row["passed"] for row in decisions.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("development", "labelled", "reference", "mechanisms"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--pilot-archive", type=Path)
    parser.add_argument("--original-archive", type=Path)
    args = parser.parse_args()
    config = coverage.read_json(CONFIG)
    frozen_path = ROOT / "support-calibration/development.json"
    pilot_path = ROOT / "config.json"
    identity = {"config": coverage.sha256(CONFIG), "protocol": coverage.sha256(CONFIG.with_name("protocol.md")),
                "sources": dict(coverage.source_hashes(), stress=coverage.sha256(Path(__file__))),
                "fit": coverage.sha256(frozen_path), "pilot": coverage.sha256(pilot_path),
                "numpy": np.__version__, "python": platform.python_version()}
    pilot = coverage.read_json(pilot_path)
    bispectrum.verify_estimator(config["side"])
    times = coverage.observation_times(4, config["wash_in"], config["frames"], config["cadence"])
    out = args.out
    out.mkdir(parents=True, exist_ok=True)

    def prior(stage, expected_identity):
        path = out / f"{stage}.json"
        row = coverage.read_json(path)
        if row["identity"] != expected_identity:
            parser.error(f"Incompatible {stage} artifact")
        return row, coverage.sha256(path)

    if args.stage == "development":
        if args.pilot_archive is None or args.original_archive is None:
            parser.error("Development requires both archives")
        result = develop(out, identity, config, times, args.workers, args.pilot_archive, args.original_archive)
    else:
        selected, digest = prior("development", identity)
        identity = dict(identity, development=digest)
        motion = selected["motion"]
        if args.stage == "labelled":
            result = validate(out, identity, config, times, args.workers, motion, coverage.read_json(frozen_path))
        else:
            validation, digest = prior("labelled", identity)
            if not validation["passed"]:
                parser.error("Revised labelled validation failed")
            identity = dict(identity, labelled=digest)
            if args.stage == "reference":
                limits = {support: reference(out / "fresh-reference", identity, config, times, support,
                                             config["seeds"][support], motion, args.workers) for support in SUPPORTS}
                result = {"identity": identity, "limits": limits}
            else:
                frozen, digest = prior("reference", identity)
                result = fresh(out, dict(identity, reference=digest), config, pilot, times, args.workers,
                               frozen["limits"])
    coverage.write_json(out / f"{args.stage}.json", result)
    print(f"{args.stage} complete", flush=True)


if __name__ == "__main__":
    main()
