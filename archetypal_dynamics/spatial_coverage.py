"""Test count and dependence coverage on independent mechanism trajectories."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
from itertools import product
import json
import os
from pathlib import Path
import platform
from tempfile import NamedTemporaryFile

import numpy as np

from . import lattice_bispectrum as bispectrum
from . import spatial_feasibility, spatial_labelled, spatial_mechanisms, spatial_support_calibration
from .spatial_measurement_revision import SUPPORTS


def observation_times(epochs, wash_in, frames, cadence):
    starts = np.arange(epochs) * (wash_in + frames * cadence) + wash_in
    return starts[:, None] + np.arange(frames) * cadence


def epoch_summary(profiles, settings):
    profiles = np.asarray(profiles, dtype=float)
    eligible = bool(np.isfinite(profiles).all())
    return {
        "count_eligible": eligible,
        "profiles": [[None if not np.isfinite(value) else float(value) for value in row]
                     for row in profiles],
        "mean": profiles.mean(axis=0).tolist() if eligible else None,
        "dependence": (spatial_feasibility.describe_profiles(profiles, {"dependence": settings})
                       if eligible else None),
    }


def trajectory_maxima(epochs):
    if any(epoch["dependence"] is None for epoch in epochs):
        return [None] * 3
    columns = zip(*(epoch["dependence"] for epoch in epochs), strict=True)
    maxima = []
    for column in columns:
        values = [row["variance_inflation"] for row in column]
        maxima.append(max(values) if all(value is not None for value in values) else None)
    return maxima


def measure_trajectory(observations, priority, times, count, side, settings, duration):
    scheduled = set(times.ravel())
    counts = []
    selections = {}
    for time, (ids, points) in enumerate(observations):
        counts.append(len(ids))
        if time in scheduled and len(ids) >= count:
            selected = np.argsort(priority[ids])[:count]
            selections[time] = (ids[selected], points[selected])
    if len(counts) != duration:
        raise ValueError("Simulator did not yield the configured duration")
    epochs = []
    for row in times:
        indices = [index for index, time in enumerate(row) if time in selections]
        profiles = np.full((len(row), 3), np.nan)
        selected_ids = [None] * len(row)
        if indices:
            ids, clouds = zip(*(selections[row[index]] for index in indices), strict=True)
            profiles[indices] = bispectrum.frame_profiles(np.stack(clouds), side)
            for index, members in zip(indices, ids, strict=True):
                selected_ids[index] = members.tolist()
        epoch = epoch_summary(profiles, settings)
        epoch["selected_ids"] = selected_ids
        epochs.append(epoch)
    return {"counts": counts, "epochs": epochs, "maxima": trajectory_maxima(epochs)}


def coverage_decision(runs, limits, minimum):
    count_passed = all(epoch["count_eligible"] for run in runs for epoch in run["epochs"])
    values = np.asarray([run["maxima"] for run in runs], dtype=float)
    covered = (values <= limits).sum(axis=0)
    undefined = (~np.isfinite(values)).sum(axis=0)
    dependence_passed = bool(np.all((covered >= minimum) & (undefined == 0)))
    return {
        "count_passed": count_passed, "dependence_passed": dependence_passed,
        "covered": covered.tolist(), "undefined": undefined.tolist(),
        "passed": count_passed and dependence_passed,
    }


def mechanism_run(mechanism, seed, pilot, times, duration, count, settings):
    rng = np.random.default_rng(seed)
    priority_seed = seed.spawn(1)[0]
    side = pilot["side"]
    population = round(pilot["initial_fraction"] * side**2)
    parameters = pilot[mechanism]
    if mechanism == "lattice":
        observations = spatial_mechanisms.lattice_observations(side, population, duration, parameters, rng)
        priority_size = side**2
    else:
        ids = np.arange(population)
        frames = spatial_mechanisms.mover_observations(side, population, duration, parameters, rng)
        observations = ((ids, points) for points, _ in frames)
        priority_size = population
    priority = np.random.default_rng(priority_seed).permutation(priority_size)
    result = measure_trajectory(observations, priority, times, count, side, settings, duration)
    return dict(result, seed_spawn_key=list(seed.spawn_key),
                priority_spawn_key=list(priority_seed.spawn_key))


def reference_batch(support, stratum, seed, records, labelled, times, settings):
    law = spatial_support_calibration.shape_law(stratum, holdout=True)
    profiles, _, _ = spatial_labelled.observe(
        law, law, support, times.ravel().tolist(), records, labelled, np.random.default_rng(seed),
        motion=support == "continuous", turnover=support == "lattice",
    )
    rows = []
    for index, trajectory in enumerate(profiles):
        epochs = [epoch_summary(epoch, settings) for epoch in np.split(trajectory, len(times))]
        rows.append({"seed_spawn_key": list(seed.spawn_key), "batch_record": index,
                     "epochs": epochs, "maxima": trajectory_maxima(epochs)})
    return rows


def read_json(path):
    return json.loads(path.read_bytes())


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, payload):
    with NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as temporary:
        temp_path = Path(temporary.name)
        try:
            json.dump(payload, temporary, separators=(",", ":"), allow_nan=False)
            temporary.write("\n")
            temporary.close()
            os.replace(temp_path, path)
        finally:
            temp_path.unlink(missing_ok=True)


def load_or_run(paths, provenance, function, *args):
    checkpoints = [read_json(path) if path.exists() else None for path in paths]
    if any(row is not None and row["provenance"] != provenance for row in checkpoints):
        raise ValueError(f"Incompatible checkpoint: {paths[0]}")
    missing = [index for index, row in enumerate(checkpoints) if row is None]
    if missing:
        rows = function(*args)
        for index in missing:
            checkpoints[index] = {"provenance": provenance, "result": rows[index]}
            write_json(paths[index], checkpoints[index])
    return [row["result"] for row in checkpoints]


def single_mechanism_run(*args):
    return [mechanism_run(*args)]


def run_jobs(jobs, workers):
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = [(label, pool.submit(load_or_run, *arguments)) for label, arguments in jobs]
        for label, future in futures:
            yield label, future.result()
            print(f"Completed {label}", flush=True)


def source_hashes():
    names = ("spatial_coverage", "lattice_bispectrum", "spatial_feasibility", "spatial_labelled",
             "spatial_mechanisms", "spatial_support_calibration", "spatial_measurement_revision")
    return {name: sha256(Path(__file__).with_name(f"{name}.py")) for name in names}


def reference_stage(out, provenance, config, labelled, times, workers):
    settings = config["reference"]
    records = settings["batch_size"]
    batches, remainder = divmod(settings["trajectories_per_stratum"], records)
    if remainder:
        raise ValueError("The reference stratum must divide into whole batches")
    cells = list(product(SUPPORTS, bispectrum.STRATA, range(batches)))
    counts = {support: [] for support in SUPPORTS}
    root = np.random.SeedSequence(settings["seed"])
    jobs = []
    for (support, stratum, batch), seed in zip(cells, root.spawn(len(cells)), strict=True):
        name = f"reference-{support}-{stratum}-{batch:02d}"
        paths = [out / f"{name}-{index:02d}.json" for index in range(records)]
        identity = dict(provenance, job=name, seed_spawn_key=list(seed.spawn_key))
        args = paths, identity, reference_batch, support, stratum, seed, records, labelled, times, config["dependence"]
        jobs.append((support, args))
    for support, rows in run_jobs(jobs, workers):
        counts[support].extend(row["maxima"] for row in rows)
    limits = {}
    for support, rows in counts.items():
        values = np.asarray(rows, dtype=float)
        if not np.isfinite(values).all():
            raise ValueError(f"Undefined reference dependence: {support}")
        limits[support] = np.quantile(values, settings["quantile"], axis=0).tolist()
    return {"limits": limits, "trajectories_per_support": {key: len(rows) for key, rows in counts.items()}}


def mechanism_stage(out, provenance, config, pilot, times, duration, reference, workers):
    settings = config["mechanisms"]
    cells = list(product(("lattice", "movers"), range(settings["trajectories_per_mechanism"])))
    measured = {mechanism: [] for mechanism in ("lattice", "movers")}
    root = np.random.SeedSequence(settings["seed"])
    jobs = []
    for (mechanism, index), seed in zip(cells, root.spawn(len(cells)), strict=True):
        name = f"mechanisms-{mechanism}-{index:02d}"
        identity = dict(provenance, job=name, seed_spawn_key=list(seed.spawn_key))
        args = ([out / f"{name}.json"], identity, single_mechanism_run, mechanism, seed, pilot,
                times, duration, config["count"], config["dependence"])
        jobs.append((mechanism, args))
    for mechanism, rows in run_jobs(jobs, workers):
        measured[mechanism].extend(rows)
    decisions = {
        mechanism: coverage_decision(measured[mechanism], reference["limits"][support],
                                     settings["minimum_covered"])
        for mechanism, support in zip(measured, SUPPORTS, strict=True)
    }
    return {"decisions": decisions, "passed": all(row["passed"] for row in decisions.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("reference", "mechanisms"))
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    config = read_json(args.config)
    paths = {name: args.config.parent / path for name, path in config["inputs"].items()}
    hashes = {name: sha256(path) for name, path in paths.items()}
    if hashes != config["input_sha256"]:
        parser.error("Upstream inputs differ from the frozen configuration")
    provenance = {"config_sha256": sha256(args.config), "inputs": hashes, "sources": source_hashes(),
                  "python": platform.python_version(), "numpy": np.__version__}
    settings = config["schedule"]
    times = observation_times(**settings)
    duration = settings["epochs"] * (settings["wash_in"] + settings["frames"] * settings["cadence"])
    args.out.mkdir(parents=True, exist_ok=True)
    reference_path = args.out / "reference.json"
    bispectrum.verify_estimator(read_json(paths["pilot"])["side"])
    if args.stage == "reference":
        result = reference_stage(args.out, provenance, config, read_json(paths["labelled"]),
                                 times, args.workers)
    else:
        reference = read_json(reference_path)
        if reference["provenance"] != provenance:
            parser.error("Reference provenance differs from these inputs or environment")
        provenance = dict(provenance, reference_sha256=sha256(reference_path))
        result = mechanism_stage(args.out, provenance, config, read_json(paths["pilot"]), times,
                                 duration, reference, args.workers)
    output = args.out / f"{args.stage}.json"
    write_json(output, dict(result, provenance=provenance))
    print(f"Saved {output}", flush=True)


if __name__ == "__main__":
    main()
