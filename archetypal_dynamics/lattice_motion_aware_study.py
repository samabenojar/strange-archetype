"""Calibrate a motion-aware detector and evaluate it on an independent panel."""

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path

import numpy as np

from archetypal_dynamics import lattice_motion_aware as aware
from archetypal_dynamics import lattice_motion_benchmark as benchmark
from archetypal_dynamics import lattice_motion_transfer as transfer
from archetypal_dynamics.lattice_endpoint_identity import digest
from archetypal_dynamics.lattice_feasibility import write_result

STUDY = transfer.STUDY
PROTOCOL = STUDY / "motion-aware-protocol.md"
MOTION_FREEZE = STUDY / "motion-transfer-freeze.json"
DEVELOPMENT_SEED = 2026120201
CONFIRMATION_SEED = 2026120202
DEVELOPMENT_RUNS = 24
DEVELOPMENT_MIN = 22


def metadata():
    files = [Path(__file__), Path(aware.__file__), PROTOCOL, MOTION_FREEZE]
    inherited = json.loads(MOTION_FREEZE.read_text())
    if inherited != json.loads(json.dumps(transfer.freeze_record())):
        raise ValueError("The inherited motion benchmark differs from its freeze")
    return {
        "base_commit": "3a5177814eae31612710fb3899656bddfc3d627b",
        "hashes": {str(p.resolve().relative_to(Path.cwd())): digest(p) for p in files},
        "development_seed": DEVELOPMENT_SEED,
        "development_runs": DEVELOPMENT_RUNS,
        "development_min_correct": DEVELOPMENT_MIN,
        "confirmation_seed": CONFIRMATION_SEED,
        "confirmation_runs": transfer.RUNS_PER_CELL,
        "baseline": inherited["detector"],
    }


def jobs(root, count, limits):
    design = list(transfer.cells())
    for cell, stream in zip(design, np.random.SeedSequence(root).spawn(len(design)), strict=True):
        for seed in stream.spawn(count):
            yield (*cell, seed, limits)


def evaluate(job):
    case, geometry, renderer, name, seed, limits = job
    plant_seed, observation_seed = seed.spawn(2)
    trajectory = benchmark.plant(case, geometry, np.random.default_rng(plant_seed))
    points = benchmark.observe(trajectory, name, renderer, observation_seed)
    original = transfer.measure(points)
    return {
        "case": case.name, "geometry": geometry, "renderer": renderer, "support": name,
        "direction": trajectory.direction, "speed": trajectory.speed,
        "seed_spawn_key": seed.spawn_key, "truth": transfer.truth(case),
        "baseline_scores": original, "baseline_calls": transfer.decisions(original, limits, name),
        "candidate_scores": aware.scores(*(points[window] for window in benchmark.WINDOWS)),
    }


def candidate_calls(row, thresholds):
    candidate = row["candidate_scores"]
    support = thresholds[row["support"]]
    absence = candidate["gap_power"]["64"] <= support["gap"]
    identity = candidate["shape_distance"]["192"] <= support["identity"]
    presence = row["baseline_calls"]["presence"]
    return {
        "absence": absence, "identity": identity, "presence": presence,
        "combined": absence and identity and presence,
    }


def cell_key(row):
    return (row["case"], row["geometry"], row["renderer"], row["support"])


def labelled_cells(rows, count):
    grouped = defaultdict(list)
    for row in rows:
        grouped[cell_key(row)].append(row)
    used_seeds = set()
    for index, (case, geometry, renderer, support) in enumerate(transfer.cells()):
        key = (case.name, geometry, renderer, support)
        samples = grouped.pop(key, [])
        seeds = {tuple(row["seed_spawn_key"]) for row in samples}
        if (len(samples) != count or seeds != {(index, i) for i in range(count)}
                or any(row["truth"] != transfer.truth(case) for row in samples)):
            raise ValueError(f"Incomplete or inconsistent allocation in {key}")
        used_seeds.update(seeds)
        yield key, case, samples
    if grouped or len(used_seeds) != len(rows):
        raise ValueError("Unexpected cell or duplicate trajectory seed")


def boundary(cells, metric, length):
    family, truth_key, low_truth = (
        ("gap_power", "absence", True) if metric == "gap"
        else ("shape_distance", "identity", True)
    )
    low, high = {}, {}
    for key, samples in cells:
        first = samples[0]["truth"][truth_key] == low_truth
        value = float(np.quantile(
            [row["candidate_scores"][family][length] for row in samples], 0.95 if first else 0.10,
        ))
        target = low if first else high
        target["/".join(key)] = value
    low_cell = max(low, key=low.get)
    high_cell = min(high, key=high.get)
    return {
        "max_low_q95": low[low_cell], "low_cell": low_cell,
        "min_high_q10": high[high_cell], "high_cell": high_cell,
        "margin": high[high_cell] - low[low_cell],
        "threshold": (high[high_cell] + low[low_cell]) / 2,
    }


def development(rows):
    cells = list(labelled_cells(rows, DEVELOPMENT_RUNS))
    precision = {}
    thresholds = {}
    for support in transfer.identity.SUPPORTS:
        eligible = [(key, samples) for key, case, samples in cells if case.primary and key[-1] == support]
        matches = [(key, samples) for key, samples in eligible if samples[0]["truth"]["absence"]]
        precision[support] = {
            "gap": {str(n): boundary(eligible, "gap", str(n)) for n in (16, 32, 64)},
            "identity": {str(n): boundary(matches, "identity", str(n)) for n in (48, 96, 192)},
        }
        thresholds[support] = {
            metric: precision[support][metric][length]["threshold"]
            for metric, length in (("gap", "64"), ("identity", "192"))
        }

    empirical_misses = {"baseline": [], "candidate": []}
    for key, case, rows_in_cell in cells:
        if not case.primary:
            continue
        metrics = ("absence", "identity", "combined") if case.genuine_gap else ("absence", "combined")
        for method in empirical_misses:
            calls = [r["baseline_calls"] if method == "baseline" else candidate_calls(r, thresholds)
                     for r in rows_in_cell]
            for metric in metrics:
                correct = sum(call[metric] == rows_in_cell[0]["truth"][metric] for call in calls)
                if correct < DEVELOPMENT_MIN:
                    empirical_misses[method].append({"cell": "/".join(key), "metric": metric, "correct": correct})
    positive_margins = all(
        precision[support][metric][length]["margin"] > 0
        for support in thresholds
        for metric, length in (("gap", "64"), ("identity", "192"))
    )
    return {
        "eligible": positive_margins and not empirical_misses["candidate"],
        "thresholds": thresholds, "precision": precision, "empirical_misses": empirical_misses,
    }


def summarize_confirmation(rows, thresholds):
    list(labelled_cells(rows, transfer.RUNS_PER_CELL))
    baseline, candidate = [], []
    paired = defaultdict(lambda: [0, 0])
    for row in rows:
        original = row["baseline_calls"]
        revised = candidate_calls(row, thresholds)
        baseline.append(row | {"calls": original})
        candidate.append(row | {"calls": revised})
        for metric in ("absence", "identity", "combined"):
            if original[metric] != revised[metric]:
                # Count the directions of within-trajectory disagreement.
                paired[f"{row['case']}/{metric}"][int(revised[metric])] += 1
    return {
        "baseline": transfer.summarize(baseline), "candidate": transfer.summarize(candidate),
        "paired_discordance": {
            key: {"baseline_only": count[0], "candidate_only": count[1]}
            for key, count in sorted(paired.items())
        },
    }


def read_rows(path):
    with gzip.open(path, "rt") as stream:
        return [json.loads(line) for line in stream]


def calibration_record(folder, config):
    metadata_path = folder / "metadata.json"
    if json.loads(metadata_path.read_text()) != config:
        raise ValueError("Development metadata differs from the benchmark configuration")
    scores = folder / "runs.jsonl.gz"
    report = development(read_rows(scores))
    return {
        "metadata": config, "development_sha256": digest(scores),
        "eligible": report["eligible"], "thresholds": report["thresholds"], "development": report,
    }


def run_panel(out, config, root, count, workers):
    out.mkdir(parents=True)
    write_result(out / "metadata.json", config)
    rows = []
    limits = config["baseline"]["limits"]
    # Each completed batch is a standalone gzip member with a complete trailer.
    with (out / "runs.jsonl.gz").open("xb") as raw:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            batch = []
            for row in pool.map(evaluate, jobs(root, count, limits), chunksize=2):
                batch.append(row)
                if len(batch) == 12 * count:
                    data = "".join(json.dumps(item, allow_nan=False) + "\n" for item in batch).encode()
                    raw.write(gzip.compress(data, mtime=0))
                    raw.flush()
                    rows.extend(batch)
                    batch.clear()
                    print(f"Scored {len(rows)} trajectories", flush=True)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("develop", "freeze", "confirm"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--development", type=Path)
    parser.add_argument("--freeze", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("--out must be a fresh path")
    config = metadata()
    if args.stage == "develop":
        rows = run_panel(args.out, config, DEVELOPMENT_SEED, DEVELOPMENT_RUNS, args.workers)
        result = development(rows)
        write_result(args.out / "summary.json", result)
        print(f"Development eligible: {result['eligible']}", flush=True)
        return
    if args.development is None:
        parser.error("--development is required")
    calibration = calibration_record(args.development, config)
    if not calibration["eligible"]:
        parser.error("Development did not qualify for independent confirmation")
    if args.stage == "freeze":
        write_result(args.out, calibration)
        return
    if args.freeze is None or json.loads(args.freeze.read_text()) != calibration:
        parser.error("--freeze must match the qualifying development record")
    rows = run_panel(args.out, config, CONFIRMATION_SEED, transfer.RUNS_PER_CELL, args.workers)
    result = summarize_confirmation(rows, calibration["thresholds"])
    result["freeze_sha256"] = digest(args.freeze)
    result["runs_sha256"] = digest(args.out / "runs.jsonl.gz")
    write_result(args.out / "summary.json", result)
    print(f"Candidate {result['candidate']['decision']}", flush=True)


if __name__ == "__main__":
    main()
