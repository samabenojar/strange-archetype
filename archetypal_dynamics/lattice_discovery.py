"""Run Experiment 003 in preflight, discovery, and confirmation stages."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
import hashlib
from itertools import combinations
import json
from pathlib import Path
import struct
import subprocess
import sys

import numpy as np

from . import lattice_discovery_metrics as metrics


STUDY = Path("experiments/003-open-ended-archetype-discovery")
BASELINE = "edc4efe"
RATE_ORDER = ("spontaneous", "coupling", "active_exit", "recovery")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, data):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, allow_nan=False)
        handle.write("\n")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def fingerprints(config_path, config, binary):
    sources = (config_path, STUDY / "protocol.md", Path(config["simulator"]), Path(__file__),
               Path(metrics.__file__), Path("uv.lock"))
    return {
        "source_sha256": {str(path): digest(path) for path in sources},
        "binary_sha256": digest(binary),
        "python": sys.version,
        "numpy": np.__version__,
    }


def decode_fields(data, side, frames):
    fields = np.zeros((frames, side**2), dtype=bool)
    offset = 0
    for field in fields:
        count, = struct.unpack_from("=I", data, offset)
        if count > len(field):
            raise ValueError("Active count exceeds lattice size")
        offset += 4
        rows = np.frombuffer(data, dtype="=f8", count=count * 3, offset=offset).reshape(-1, 3)
        offset += rows.nbytes
        ids = rows[:, 0].astype(int)
        if (np.any((ids < 0) | (ids >= len(field))) or np.any(np.diff(ids) <= 0)
                or not np.array_equal(rows, np.column_stack((ids, ids % side, ids // side)))):
            raise ValueError("Invalid active-site records")
        field[ids] = True
    if offset != len(data):
        raise ValueError("Extra data after final frame")
    return fields.reshape(frames, side, side)


def simulate(binary, config, family, seed):
    start, = config["starts"][family].values()
    sampling = config["sampling"]
    command = [
        binary, "discovery", family, start, 4 * seed, 4 * seed + 1,
        sampling["burn_in"], sampling["frames"], sampling["cadence"],
        *(config["rates"][name] for name in RATE_ORDER),
    ]
    data = subprocess.run(list(map(str, command)), check=True, capture_output=True).stdout
    return decode_fields(data, config["side"], sampling["frames"])


def simulate_and_score(job):
    binary, config, cohort, family, seed, out, candidate = job
    fields = simulate(binary, config, family, seed)
    raw_path = out / f"{family}-{seed}.npz"
    packed = np.packbits(fields.reshape(len(fields), -1), axis=-1)
    np.savez_compressed(raw_path, active_bits=packed)
    measurement = candidate["measurement"] if candidate is not None else None
    rng = np.random.default_rng(4 * seed + 2)
    scores = metrics.evaluate(fields, config, rng, measurement)
    if candidate is not None:
        score = scores[measurement]
        score["recognized"] &= score["score"] * candidate["sign"] > 0
    counts = fields.sum(axis=(1, 2))
    return {
        "cohort": cohort, "family": family, "seed": seed, "scores": scores,
        "active_counts": {"min": int(counts.min()), "max": int(counts.max()),
                          "mean": float(counts.mean())},
        "active_fields": raw_path.name, "active_fields_sha256": digest(raw_path),
    }


def run_cohort(out, binary, config, cohort, workers, candidate=None):
    directory = out / cohort
    directory.mkdir()
    budget = config[cohort]
    jobs = [
        (binary, config, cohort, family, budget["seed_base"] + 1000 * f + i, directory, candidate)
        for f, family in enumerate(config["starts"])
        for i in range(budget["runs_per_family"])
    ]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        records = list(pool.map(simulate_and_score, jobs))
    write_json(directory / "records.json", records)
    return records


def validate_simulator(out, binary, config):
    original_source = out / "lattice_pilot_original.cpp"
    original = out / "lattice_pilot_original"
    original_source.write_bytes(subprocess.check_output(["git", "show", f"{BASELINE}:{config['simulator']}"]))
    subprocess.run(["g++", "-std=c++20", "-O3", original_source, "-o", original], check=True)
    probes = (("lattice", "uniform"), ("lattice", "compact"), ("movers", "dispersed"))
    for mechanism, family in probes:
        arguments = [mechanism, family, "3456", "20", "5", "2"]
        if subprocess.check_output([binary, *arguments]) != subprocess.check_output([original, *arguments]):
            raise ValueError(f"Legacy output changed for {mechanism} {family}")
    initial = dict(config, sampling={"burn_in": 0, "cadence": 1, "frames": 1})
    counts = {family: [int(simulate(binary, initial, family, seed).sum()) for seed in range(8)]
              for family in config["starts"]}
    if counts["fixed_count"] != [461] * 8 or len(set(counts["bernoulli"])) < 2:
        raise ValueError("Initial activity counts fail the expected distributions")
    later = dict(config, sampling={"burn_in": 8, "cadence": 2, "frames": 4})
    full = dict(config, sampling={"burn_in": 0, "cadence": 2, "frames": 8})
    for family in config["starts"]:
        np.testing.assert_array_equal(simulate(binary, later, family, 8),
                                      simulate(binary, full, family, 8)[4:])
    return {"legacy_byte_checks": probes, "initial_counts": counts, "burn_in_slice_check": True}


def validate_measurements(config):
    calibration = config["calibration"]
    rng = np.random.default_rng(calibration["seed"])
    side = config["side"]
    frames = calibration["frames"]
    # Exhaustively enumerate uniform placements of four points on a 3 x 3 torus.
    small = np.zeros((126, 9), dtype=bool)
    for field, indices in zip(small, combinations(range(9), 4), strict=True):
        field[list(indices)] = True
    fractions = metrics.spatial_overlaps(small.reshape(-1, 3, 3), 1) / 18
    mean, variance = metrics.spatial_null(4, 9)
    np.testing.assert_allclose([mean, variance], [fractions.mean(), fractions.var()], rtol=1e-12)

    patch = np.zeros((side, side), dtype=bool)
    patch[-4:, -5:] = True
    still = np.broadcast_to(patch, (frames, side, side))
    moving = np.stack([np.roll(patch, (3 * t, t), axis=(0, 1)) for t in range(frames)])
    still_scores = metrics.evaluate(still, config, rng)
    if still_scores != metrics.evaluate(moving, config, rng) or not still_scores["spatial:1"]["recognized"]:
        raise ValueError("Transport changed recognition or spatial presence")
    for distance in config["spatial_displacements"]:
        direct = sum(patch[y, x] and patch[(y + dy) % side, (x + dx) % side]
                     for y, x in zip(*np.where(patch), strict=True)
                     for dy, dx in ((distance, 0), (0, distance)))
        np.testing.assert_array_equal(metrics.spatial_overlaps(moving, distance), direct)

    alternating = moving.copy()
    alternating[::2] = False
    temporal = metrics.evaluate(alternating, config, rng)
    for lag, sign in ((1, -1), (2, 1)):
        score = temporal[f"temporal:{lag}"]
        if not score["recognized"] or score["score"] * sign <= 0:
            raise ValueError("Known alternating signal failed recognition")

    calls = dict.fromkeys(still_scores, 0)
    for _ in range(calibration["runs"]):
        # Independent Bernoulli fields give IID counts and uniform placements
        # conditional on those counts.
        fields = rng.random((frames, side, side)) < 0.2
        for name, result in metrics.evaluate(fields, config, rng).items():
            calls[name] += result["recognized"]
    if max(calls.values()) > calibration["max_calls_per_measurement"]:
        raise ValueError(f"Synthetic null gate failed: {calls}")
    return {"null_calls": calls, "settings": calibration, "translation_check": True,
            "exhaustive_spatial_moments_check": True, "alternating_activity_check": True}


def validate_config(config):
    if config["side"] != 48 or tuple(config["starts"]) != ("bernoulli", "fixed_count"):
        raise ValueError("Expected the frozen 48-square lattice and both start families")
    sampling = config["sampling"]
    width, remainder = divmod(sampling["frames"], sampling["windows"])
    calibration_width, calibration_remainder = divmod(config["calibration"]["frames"], sampling["windows"])
    if (remainder or calibration_remainder or min(config["temporal_lags"]) <= 0
            or max(config["temporal_lags"]) >= min(width, calibration_width)
            or not all(0 < 2 * d < config["side"] for d in config["spatial_displacements"])):
        raise ValueError("Invalid observation window or translation offsets")
    seeds = [
        config[stage]["seed_base"] + 1000 * family + i
        for stage in ("discovery", "confirmation")
        for family in range(len(config["starts"]))
        for i in range(config[stage]["runs_per_family"])
    ]
    if len(seeds) != len(set(seeds)):
        raise ValueError("Run seed ranges overlap")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("preflight", "discovery", "confirmation"))
    parser.add_argument("--config", type=Path, default=STUDY / "config.json")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    out = args.out.resolve()
    config = read_json(args.config)
    validate_config(config)
    binary = out / "lattice_pilot"
    manifest = out / "preflight.json"
    freeze_path = out / "candidate.json"
    if args.stage == "preflight":
        out.mkdir()
        subprocess.run(["g++", "-std=c++20", "-O3", config["simulator"], "-o", binary], check=True)
        write_json(manifest, {
            "freeze": fingerprints(args.config, config, binary),
            "frozen_at_utc": datetime.now(UTC).isoformat(),
            "compiler": subprocess.check_output(["g++", "--version"], text=True).splitlines()[0],
            "simulator_checks": validate_simulator(out, binary, config),
            "measurement_checks": validate_measurements(config),
        })
        return

    preflight = read_json(manifest)
    if fingerprints(args.config, config, binary) != preflight["freeze"]:
        raise ValueError("Sources, environment, or binary differ from preflight")
    if args.stage == "discovery":
        records = run_cohort(out, binary, config, "discovery", args.workers)
        selection = metrics.select_candidate(records, config)
        write_json(freeze_path, {
            **selection, "preflight_sha256": digest(manifest),
            "frozen_at_utc": datetime.now(UTC).isoformat(),
            "discovery_sha256": digest(out / "discovery" / "records.json"),
            "recognition": config["recognition"],
            "outcome": "no qualifying discovery" if selection["candidate"] is None else "candidate frozen",
        })
        print(json.dumps(selection, indent=2))
        return

    freeze = read_json(freeze_path)
    if (freeze["preflight_sha256"] != digest(manifest)
            or freeze["discovery_sha256"] != digest(out / "discovery" / "records.json")):
        raise ValueError("Discovery data or preflight changed after candidate selection")
    candidate = freeze["candidate"]
    if candidate is None:
        raise ValueError("No qualifying discovery. Confirmation remains unopened.")
    records = run_cohort(out, binary, config, "confirmation", args.workers, candidate)
    n = config["confirmation"]["runs_per_family"]
    measurement = candidate["measurement"]
    minimum = config["recognition"]["confirmation_minimum_per_family"]
    families = {}
    for family in config["starts"]:
        k = sum(r["scores"][measurement]["recognized"] for r in records if r["family"] == family)
        families[family] = {"recognized": k, "runs": n,
                            "lower_97_5_percent": metrics.lower_bound(k, n, 0.025)}
    result = {
        "candidate_sha256": digest(freeze_path), "candidate": candidate,
        "confirmation_sha256": digest(out / "confirmation" / "records.json"),
        "families": families,
        "outcome": ("confirmed recurrence" if all(f["recognized"] >= minimum for f in families.values())
                    else "failed recurrence"),
    }
    write_json(out / "confirmation.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
