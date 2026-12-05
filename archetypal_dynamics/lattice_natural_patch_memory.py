"""Stage and reproduce the Experiment 003 natural patch memory assay."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import platform
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from archetypal_dynamics.lattice_discovery import decode_fields
from archetypal_dynamics.lattice_natural_patch_analysis import primary_candidate, summarize
from archetypal_dynamics.lattice_natural_patch_events import (
    A, SIDE, decode_trace, select_events, snapshots,
)
from archetypal_dynamics.lattice_natural_patch_probe import analyze_probes, near_threshold_assay, planted_assay

STUDY = Path("experiments/003-open-ended-archetype-discovery/natural-patch-memory")
SOURCE = Path("archetypal_dynamics")
STAGE_FILES = ("inputs.json", "validation.json", "events.jsonl.gz", "summary.json")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def read_json(path):
    return json.loads(path.read_text())


def inputs():
    paths = [
        STUDY / "config.json", STUDY / "protocol.md", STUDY.parent / "config.json", Path("uv.lock"),
        SOURCE / "lattice_patch_lifetimes.py", SOURCE / "lattice_pilot.cpp",
        SOURCE / "lattice_discovery.py",
        *sorted(SOURCE.glob("lattice_natural_patch*")),
    ]
    return {
        "sha256": {str(path): digest(path.read_bytes()) for path in paths},
        "python": platform.python_version(),
        "numpy": np.__version__,
        "compiler": subprocess.check_output(["g++", "--version"], text=True).splitlines()[0],
    }


def compile_simulator(source, binary):
    subprocess.run(["g++", "-std=c++20", "-O3", "-Wall", "-Wextra", str(source), "-o", str(binary)], check=True)


def simulate_trace(binary, seed, family, burn, horizon):
    return subprocess.check_output([str(binary), "trace", str(seed), family, str(burn), str(horizon)])


def validate_kernel(binary, directory, config):
    original = directory / "original"
    compile_simulator(SOURCE / "lattice_pilot.cpp", original)
    for index, (family, start) in enumerate((("bernoulli", 0.2), ("fixed_count", 461))):
        seed = config["synthetic_seed"] + index
        original_bytes = subprocess.check_output([
            str(original), "discovery", family, str(start), str(4 * seed), str(4 * seed + 1),
            "4", "4", "1", "0.02", "6", "1", "0.2",
        ])
        expected = decode_fields(original_bytes, SIDE, 4)
        initial, steps = decode_trace(simulate_trace(binary, seed, family, 4, 3))
        actual = np.stack(list(snapshots(initial, steps, [0, 1, 2, 3]))) == A
        np.testing.assert_array_equal(actual.reshape(4, SIDE, SIDE), expected)
    report = planted_assay(binary, config)
    report["near_threshold_plant"] = near_threshold_assay(binary, config)
    report["passed"] = report["passed"] and report["near_threshold_plant"]["passed"]
    report["exact_active_field_match_against_original"] = True
    return report


def run_trajectory(job):
    binary, traces, seed, family, config = job
    horizon = config["lookback"] + config["ending_window"] + max(config["delays"])
    raw = simulate_trace(binary, seed, family, config["burn"], horizon)
    (traces / f"{seed}.bin.gz").write_bytes(gzip.compress(raw, mtime=0))
    initial, steps = decode_trace(raw)
    rng = np.random.default_rng(np.random.SeedSequence([seed, 0]))
    events, audit = select_events(initial, steps, config, rng)
    analyze_probes(binary, initial, steps, events, config, seed)
    return {
        "seed": seed, "family": family, "trace_sha256": digest(raw),
        "accepted_transitions": len(steps), "audit": audit, "events": events,
    }


def checked_freeze(development, manifest, config):
    freeze = read_json(development / "freeze.json")
    expected = {name: digest((development / name).read_bytes()) for name in STAGE_FILES}
    if freeze["development_sha256"] != expected or read_json(development / "inputs.json") != manifest:
        raise ValueError("Development files or frozen inputs changed")
    candidate = primary_candidate(read_json(development / "summary.json"),
                                  read_json(development / "validation.json"), config)
    if candidate is None or candidate != freeze["candidate"]:
        raise ValueError("Confirmation requires a qualifying frozen development candidate")
    return candidate


def run_stage(stage, out, workers, development):
    config = read_json(STUDY / "config.json")
    manifest = inputs()
    candidate = checked_freeze(development, manifest, config) if stage == "confirmation" else None
    out.mkdir(parents=True, exist_ok=False)
    traces = out / "trajectories"
    traces.mkdir()
    write_json(out / "inputs.json", manifest)
    with TemporaryDirectory(prefix="natural-patch-simulator.") as temporary:
        directory = Path(temporary)
        binary = directory / "simulator"
        compile_simulator(SOURCE / "lattice_natural_patch.cpp", binary)
        validation = validate_kernel(binary, directory, config)
        write_json(out / "validation.json", validation)
        settings = config[stage]
        jobs = [
            (binary, traces, settings["seed_base"] + index,
             ("bernoulli", "fixed_count")[index % 2], config)
            for index in range(settings["runs"])
        ]
        with ProcessPoolExecutor(max_workers=workers) as pool:
            runs = list(pool.map(run_trajectory, jobs))

    with (out / "events.jsonl.gz").open("wb") as stream:
        with gzip.GzipFile(filename="", mode="wb", fileobj=stream, mtime=0) as compressed:
            for run in runs:
                compressed.write((json.dumps(run, separators=(",", ":"), allow_nan=False) + "\n").encode())
    summary = summarize(runs, config)
    if stage == "confirmation":
        effect = summary["effects"]["primary"].get(str(candidate["delay"]), {}).get(candidate["region"])
        summary["confirmation"] = {
            "candidate": candidate,
            "passed": bool(validation["passed"] and effect and effect["intact"]["ci95"][1] < -candidate["threshold"]),
        }
    write_json(out / "summary.json", summary)
    if stage == "development":
        write_json(out / "freeze.json", {
            "candidate": primary_candidate(summary, validation, config),
            "development_sha256": {name: digest((out / name).read_bytes()) for name in STAGE_FILES},
        })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("development", "confirmation"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--development", type=Path)
    args = parser.parse_args()
    if args.stage == "confirmation" and args.development is None:
        parser.error("confirmation requires --development with a frozen qualifying candidate")
    run_stage(args.stage, args.out, args.workers, args.development)


if __name__ == "__main__":
    main()
