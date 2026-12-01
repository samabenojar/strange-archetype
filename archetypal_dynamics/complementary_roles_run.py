"""Run the four prespecified stages of the complementary role study."""

import argparse
import hashlib
import json
import platform
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from . import analysis, complementary_roles as model

STAGES = ("scripted-develop", "scripted-holdout", "learner-develop", "learner-confirm")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def score(actions, config):
    measurement = config["measurement"]
    return model.score_pairs(
        actions,
        measurement["windows_1_indexed_inclusive"],
        measurement["minimum_assigned_action_fraction_inclusive"],
    )


def mean_joint_production(rows):
    return np.mean([row["joint_production"] for row in rows], axis=0).tolist()


def seed_ranges(config):
    validation = config["validation"]
    for split in ("development", "holdout"):
        budget = validation[split]
        for index, condition in enumerate(validation["conditions"]):
            start = budget["seed_base"] + index * validation["seed_stride_per_condition"]
            yield split, condition, range(start, start + budget["pairs_per_condition"])
    for split in ("development", "confirmation"):
        budget = config["comparison"][split]
        start = budget["seed_base"]
        yield split, "learner", range(start, start + budget["pairs_per_arm"])


def check_config(config, ranges):
    task = config["task"]
    learner = config["learner"]
    measurement = config["measurement"]
    validation = config["validation"]
    windows = measurement["windows_1_indexed_inclusive"]
    (first, last), (next_first, next_last) = windows
    if task["actions"] != ["A", "B"] or task["agents_per_pair"] != 2:
        raise ValueError("The task requires two agents and actions A and B")
    if not 1 <= first <= last < next_first <= next_last <= task["rounds"]:
        raise ValueError("Expected two ordered windows within the run")
    if not 0.5 < measurement["minimum_assigned_action_fraction_inclusive"] <= 1:
        raise ValueError("The cutoff must distinguish a unique orientation")
    if not learner["match_action_uniforms_across_arms"] or learner["random_bit_generator"] != "PCG64":
        raise ValueError("The study requires matched PCG64 draws")
    if learner["softmax_temperature"] <= 0 or not 0 < learner["learning_rate"] <= 1:
        raise ValueError("Invalid learner parameters")
    if validation["wilson_confidence_level"] != 0.95:
        raise ValueError("The scripted gates use 95% Wilson intervals")
    conditions = validation["conditions"]
    if not conditions or not set(conditions) <= set(model.SCRIPTED_CONDITIONS):
        raise ValueError("Unknown or empty set of scripted conditions")
    if len(set(conditions)) != len(conditions):
        raise ValueError("Scripted conditions must be unique")
    seed_intervals = sorted((seeds.start, seeds.stop) for seeds in ranges.values())
    if any(start < 0 or stop <= start for start, stop in seed_intervals):
        raise ValueError("Each stage needs nonnegative seeds and a positive budget")
    if any(stop > start for (_, stop), (start, _) in zip(seed_intervals, seed_intervals[1:])):
        raise ValueError("Seed ranges must not overlap")


def scripted_stage(config, split, ranges):
    validation = config["validation"]
    windows = config["measurement"]["windows_1_indexed_inclusive"]
    counts = [last - first + 1 for first, last in windows]
    length = sum(counts)
    script_measurement = dict(config["measurement"])
    script_measurement["windows_1_indexed_inclusive"] = [[1, counts[0]], [counts[0] + 1, length]]
    script_config = dict(config, measurement=script_measurement)
    rows, summaries = [], {}
    for condition in validation["conditions"]:
        seeds = ranges[split, condition]
        actions = model.scripted_actions(
            condition, seeds, length, validation["noisy_specialist_assignment_probability"],
        )
        scored = score(actions, script_config)
        expected = condition[-2:].upper() if condition.startswith(("fixed_", "noisy_")) else None
        if expected:
            count = sum(row["orientation"] == expected for row in scored)
            metric = "exact_identifications"
        else:
            count = sum(row["orientation"] is not None for row in scored)
            metric = "false_labels"
        low, high = analysis.wilson_interval(count, len(seeds))
        summaries[condition] = {
            "metric": metric, "count": count, "pairs": len(seeds),
            "wilson_interval": [low, high], "mean_joint_production": mean_joint_production(scored),
            "passed": (
                low > validation["positive_lower_bound_strictly_above"] if expected
                else high < validation["negative_upper_bound_strictly_below"]
            ),
        }
        rows.extend(dict(row, condition=condition, seed=seed) for seed, row in zip(seeds, scored))
    return {"passed": all(row["passed"] for row in summaries.values()), "conditions": summaries}, rows


def learner_stage(config, split, seeds):
    task = config["task"]
    uniforms = model.action_uniforms(seeds, task["rounds"])
    arms = {}
    rows = []
    summaries = {}
    for arm in model.ARMS:
        gross = task["gross_reward_per_agent"][arm]
        cost = task["cost_per_action"]
        actions = model.learner_actions(
            uniforms, config["learner"], gross["different_actions"] - cost, gross["same_action"] - cost,
        )
        scored = score(actions, config)
        arms[arm] = [row["orientation"] is not None for row in scored]
        orientations = {
            orientation: sum(row["orientation"] == orientation for row in scored)
            for orientation in model.ORIENTATIONS
        }
        summaries[arm] = {
            "orientations": orientations, "qualifiers": sum(orientations.values()),
            "rate": sum(orientations.values()) / len(seeds),
            "mean_joint_production": mean_joint_production(scored),
        }
        rows.extend(dict(row, arm=arm, seed=seed) for seed, row in zip(seeds, scored))

    joint = np.array(arms["joint_production"])
    control = np.array(arms["control"])
    joint_only = int((joint & ~control).sum())
    control_only = int((control & ~joint).sum())
    difference = (joint_only - control_only) / len(seeds)
    settings = config["comparison"][split]
    confirmation = config["comparison"]["confirmation"]
    interval = model.paired_interval(
        joint_only, control_only, len(seeds), confirmation["discordant_fraction_clopper_pearson_confidence_level"],
    )
    passed = difference >= settings["minimum_observed_rate_difference_inclusive"]
    if split == "confirmation":
        passed = passed and interval[0] > confirmation["paired_interval_lower_bound_strictly_above"]
    return {
        "passed": passed, "pairs": len(seeds), "arms": summaries, "joint_only": joint_only,
        "control_only": control_only, "difference": difference, "paired_interval": interval,
    }, rows


def read_json(path):
    return json.loads(path.read_text())


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def input_manifest(config_path, config_bytes):
    lockfile = Path(__file__).resolve().parent.parent / "uv.lock"
    source_files = [Path(__file__), Path(model.__file__), Path(analysis.__file__)]
    return {
        "sha256": {
            "config.json": hashlib.sha256(config_bytes).hexdigest(),
            "protocol.md": digest(config_path.with_name("protocol.md")),
            **{path.name: digest(path) for path in source_files},
            **({"uv.lock": digest(lockfile)} if lockfile.is_file() else {}),
        },
        "python": platform.python_version(), "numpy": np.__version__,
    }


def prior_stage_hashes(out, earlier_stages, manifest):
    history = {}
    for stage in earlier_stages:
        directory = out / stage
        report_path = directory / "report.json"
        if not report_path.is_file() or not read_json(report_path)["passed"]:
            raise ValueError(f"A passing {stage} result is required")
        if read_json(directory / "inputs.json") != manifest:
            raise ValueError(f"Frozen inputs changed since {stage}")
        if read_json(directory / "prior-stages.json") != history:
            raise ValueError(f"Prior stage results changed since {stage}")
        history[stage] = {
            filename: digest(directory / filename) for filename in ("report.json", "pairs.jsonl")
        }
        if stage in ("scripted-develop", "learner-develop"):
            expected = {"inputs": manifest, "stages": history}
            if read_json(directory / "freeze.json") != expected:
                raise ValueError(f"Freeze no longer matches {stage}")
    return history


def run_stage(stage: str, config_path: Path, out: Path) -> dict:
    stage_index = STAGES.index(stage)
    destination = out / stage
    if destination.exists():
        raise FileExistsError(f"Stage already recorded at {destination}")
    config_bytes = config_path.read_bytes()
    config = json.loads(config_bytes)
    ranges = {(split, case): seeds for split, case, seeds in seed_ranges(config)}
    check_config(config, ranges)
    manifest = input_manifest(config_path, config_bytes)
    history = prior_stage_hashes(out, STAGES[:stage_index], manifest)
    if stage.startswith("scripted-"):
        split = "development" if stage == "scripted-develop" else "holdout"
        report, rows = scripted_stage(config, split, ranges)
    else:
        split = "development" if stage == "learner-develop" else "confirmation"
        report, rows = learner_stage(config, split, ranges[split, "learner"])

    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out, prefix=f".{stage}-") as temporary:
        staging = Path(temporary) / stage
        staging.mkdir()
        write_json(staging / "inputs.json", manifest)
        write_json(staging / "prior-stages.json", history)
        write_json(staging / "report.json", report)
        (staging / "config.json").write_bytes(config_bytes)
        with (staging / "pairs.jsonl").open("w") as pairs_file:
            for row in rows:
                pairs_file.write(json.dumps(row, allow_nan=False) + "\n")
        if report["passed"] and stage in ("scripted-develop", "learner-develop"):
            history[stage] = {
                filename: digest(staging / filename) for filename in ("report.json", "pairs.jsonl")
            }
            write_json(staging / "freeze.json", {"inputs": manifest, "stages": history})
        staging.rename(destination)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = run_stage(args.stage, args.config, args.out)
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
