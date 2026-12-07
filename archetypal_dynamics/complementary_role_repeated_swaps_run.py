"""Run the independent development and frozen confirmation cohorts."""

import argparse
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import platform
from statistics import NormalDist
import subprocess

import numpy as np

from . import complementary_role_repeated_swaps as study

ROOT = Path("experiments/complementary-role-repeated-swaps")
ORIGINAL = Path("experiments/complementary-role-specialization/config.json")
SOURCE = Path("archetypal_dynamics")
INPUTS = (
    ROOT / "protocol.md", ROOT / "config.json", ORIGINAL, Path("uv.lock"),
    SOURCE / "complementary_roles.py", SOURCE / "complementary_role_partner_swap.py",
    SOURCE / "complementary_role_repeated_swaps.py", SOURCE / "complementary_role_repeated_swaps_run.py",
)
FREEZE = ROOT / "confirmation-freeze.json"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def plan(report, config):
    margin = config["minimum_worthwhile_failure_reduction"]
    candidates = {int(k): v for k, v in report.get("transfer", {}).items() if v["floor_lower_95"] > margin}
    if not candidates:
        return {"status": "stop", "reason": "No development endpoint cleared the floor check"}
    affordable = {
        k: v for k, v in candidates.items()
        if v["intervals"]["compatible_cost"]["estimate"] <= config["maximum_compatible_failure_increase"]
        and v["intervals"]["stability_cost"]["estimate"] <= config["maximum_late_instability_risk_increase"]
    }
    candidates = affordable or candidates
    length = min(candidates, key=lambda k: (-candidates[k]["intervals"]["benefit"]["estimate"], k))
    estimates = candidates[length]["intervals"]
    z = NormalDist().inv_cdf(1 - config["familywise_alpha"] / 6)
    required = {
        metric: math.ceil((z * estimates[metric]["block_sd"] / config[width]) ** 2)
        for metric, width in (("benefit", "planning_half_width_conflict"),
                              ("compatible_cost", "planning_half_width_compatible"))
    }
    eligibility = report["eligible_blocks"] / report["attempted_blocks"]
    count = 2 * math.ceil(max(config["confirmation"]["minimum_blocks"],
                              max(required.values()) / eligibility) / 2)
    stop = count > config["confirmation"]["maximum_blocks"]
    return {
        "status": "stop" if stop else "advance",
        "reason": "Precision plan exceeds the confirmation cap" if stop else None,
        "episodes": length, "attempted_blocks": count, "required_eligible_blocks": required,
    }


def committed_bytes(path):
    return subprocess.check_output(["git", "show", f"HEAD:{path}"])


def verify_freeze(config, hashes):
    if committed_bytes(FREEZE) != FREEZE.read_bytes():
        raise ValueError("Confirmation freeze differs from the committed freeze")
    freeze = read(FREEZE)
    if freeze["input_sha256"] != hashes or freeze["confirmation_seed_base"] != config["confirmation"]["seed_base"]:
        raise ValueError("Confirmation inputs differ from the freeze")
    for name, expected in freeze["development_sha256"].items():
        path = ROOT / "development" / name
        if digest(path) != expected or committed_bytes(path) != path.read_bytes():
            raise ValueError(f"Development artifact differs from committed freeze: {path}")
    if freeze["decision"] != plan(read(ROOT / "development/summary.json"), config):
        raise ValueError("Frozen confirmation plan disagrees with development records")
    if freeze["decision"]["status"] != "advance":
        raise ValueError("Development stop: confirmation remains unopened")
    return freeze["decision"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("development", "confirmation"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    config = read(ROOT / "config.json")
    original = read(ORIGINAL)
    hashes = {str(path): digest(path) for path in INPUTS}
    stage = args.stage
    if stage == "development":
        settings = config[stage]
        count, checkpoints = settings["blocks"], settings["swap_counts"]
    else:
        decision = verify_freeze(config, hashes)
        count, checkpoints = decision["attempted_blocks"], [decision["episodes"]]
    args.out.mkdir(parents=True, exist_ok=False)
    records = study.simulate(config, original, stage, count, checkpoints)
    summary = study.summarize(records, config, stage, checkpoints)
    write(args.out / "summary.json", summary)
    with (args.out / "blocks.jsonl.gz").open("wb") as stream:
        with gzip.GzipFile(filename="", mode="wb", fileobj=stream, mtime=0) as compressed:
            for record in records:
                compressed.write((json.dumps(record, separators=(",", ":"), allow_nan=False) + "\n").encode())
    write(args.out / "inputs.json", {
        "stage": stage, "attempted_blocks": count, "checkpoints": checkpoints,
        "python": platform.python_version(), "numpy": np.__version__, "sha256": hashes,
    })
    if stage == "development":
        write(args.out / "freeze.json", {
            "decision": plan(summary, config),
            "input_sha256": hashes,
            "development_sha256": {name: digest(args.out / name)
                                   for name in ("summary.json", "blocks.jsonl.gz", "inputs.json")},
            "confirmation_seed_base": config["confirmation"]["seed_base"],
            "minimum_worthwhile_failure_reduction": config["minimum_worthwhile_failure_reduction"],
            "maximum_compatible_failure_increase": config["maximum_compatible_failure_increase"],
        })


if __name__ == "__main__":
    main()
