"""Run either development or frozen confirmation for flexibility specialization."""

import argparse
import gzip
import json
from pathlib import Path
import platform
import subprocess

import numpy as np

from .complementary_role_flexibility import simulate
from .complementary_role_flexibility_metrics import records, summarize
from .lattice_discovery import digest, read_json, write_json


STUDY = Path("experiments/complementary-role-flexibility-specialization")
ORIGINAL = Path("experiments/complementary-role-specialization/config.json")
SOURCES = (STUDY / "config.json", STUDY / "protocol.md", ORIGINAL, Path("uv.lock"),
           Path("archetypal_dynamics/complementary_roles.py"),
           Path("archetypal_dynamics/lattice_discovery.py"),
           *(Path("archetypal_dynamics") / f"complementary_role_flexibility{suffix}.py"
             for suffix in ("", "_metrics", "_run")))


def fingerprints():
    return {str(path): digest(path) for path in SOURCES}


def write_result(path, result, summary):
    path.mkdir()
    write_json(path / "summary.json", summary)
    with (path / "blocks.jsonl.gz").open("xb") as stream:
        with gzip.GzipFile(filename="", mode="wb", fileobj=stream, mtime=0) as compressed:
            for record in records(result):
                compressed.write((json.dumps(record, separators=(",", ":")) + "\n").encode())


def development(out, config, original):
    candidates = []
    selected = None
    for index, candidate in enumerate(config["development"]["candidates"]):
        result = simulate(candidate, config["development"], config, original)
        summary = summarize(result, config)
        path = out / f"candidate-{index}"
        write_result(path, result, summary)
        candidates.append({"candidate": candidate, "checks": summary["checks"],
                           "matched": summary["means"]["matched"],
                           "summary_sha256": digest(path / "summary.json"),
                           "blocks_sha256": digest(path / "blocks.jsonl.gz")})
        if selected is None and all(summary["checks"].values()):
            selected = candidate
    write_json(out / "development.json", {"selected": selected, "candidates": candidates})


def frozen_selection():
    freeze_path = STUDY / "freeze.json"
    development_path = STUDY / "development.json"
    freeze = read_json(freeze_path)
    committed = subprocess.check_output(["git", "show", f"HEAD:{freeze_path}"])
    if (freeze_path.read_bytes() != committed or freeze["source_sha256"] != fingerprints()
            or freeze["development_sha256"] != digest(development_path)
            or freeze["selected"] != read_json(development_path)["selected"]):
        raise ValueError("The study inputs do not match the committed freeze")
    if freeze["selected"] is None:
        raise ValueError("Development stopped, so confirmation remains unopened")
    return freeze["selected"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("development", "confirmation"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    config = read_json(STUDY / "config.json")
    original = read_json(ORIGINAL)
    candidate = frozen_selection() if args.stage == "confirmation" else None
    args.out.mkdir(parents=True, exist_ok=False)
    write_json(args.out / "inputs.json", {
        "python": platform.python_version(), "numpy": np.__version__,
        "source_sha256": fingerprints(), "stage": args.stage,
        "freeze_sha256": digest(STUDY / "freeze.json") if candidate else None,
    })
    if args.stage == "development":
        development(args.out, config, original)
    else:
        result = simulate(candidate, config["confirmation"], config, original)
        write_result(args.out / "confirmation", result, summarize(result, config, confirmation=True))


if __name__ == "__main__":
    main()
