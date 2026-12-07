"""Measure convention transmission through a brief two-batch handoff."""

import argparse
import json
from pathlib import Path

import numpy as np

from .collective_role_frustration import update_encounter
from .collective_role_turnover import (
    ROOT, PARENT, STUDY as PARENT_STUDY, classify, donor_states, encounters,
    prepare_copies, sha, snapshot,
)

STUDY = ROOT / "experiments/collective-role-turnover-overlap"
CONTROLS = ("early_reset", "late_reset", "sequential")


def placements(count):
    return ("single",) if count == 1 else ("cluster", "spread")


def retained_sites(side, count, layout, offset):
    indices = np.arange(count)
    if layout == "spread":
        indices = indices * (side // count) + indices % 2
    return (indices + offset) % side


def reset_sites(values, schedule, sweep):
    values *= (schedule[:, None, :, :, None] != sweep)


def block_scores(labels, outcome):
    original = labels == outcome
    opposite = 1 - labels == outcome
    return 0.5 * (original.mean(axis=1) - opposite.mean(axis=1))


def schedules(blocks, order, conditions, config, seed):
    n = config["sites"]
    last = (n - 1) * config["sequential_spacing"]
    first = last - config["handoff_sweeps"]
    schedule = np.full((len(blocks), len(conditions), n), first, dtype=int)
    for position, (name, count) in enumerate(conditions):
        if name == "sequential":
            schedule[:, position] = np.argsort(order, axis=1) * config["sequential_spacing"]
        elif name == "late_reset":
            schedule[:, position] = last
        elif count:
            for i, block in enumerate(blocks):
                offset = np.random.default_rng([seed, 4, int(block)]).integers(n)
                schedule[i, position, retained_sites(n, count, name, offset)] = last
    return schedule, first, last


def continuations(config, learner, stage, conditions, states, blocks):
    seed = config[stage]["seed"]
    n, post = config["sites"], config["post_sweeps"]
    half = config["primary_half_window"]
    count, arms = len(blocks), len(conditions)
    parent_copies, order, rotation = prepare_copies(states, blocks, seed)
    q = np.repeat(parent_copies[:, :, :1], arms, axis=2)
    labels = snapshot(q)[:, :, 0]
    values = q.reshape(count, 2 * arms, n, 2)
    rules = np.zeros(values.shape[:-1], dtype=bool)
    schedule, first, last = schedules(blocks, order, conditions, config, seed)
    bridge = np.zeros_like(schedule)
    after = np.zeros((count, n), dtype=int)
    outcomes = np.empty((2 * half, count, 2, arms), dtype=np.int8)
    late_success = np.zeros((count, 2 * arms), dtype=int)
    donors = np.arange(count)
    for sweep, (edges, draws) in enumerate(encounters(seed, 2, blocks, n, last + post)):
        if sweep == first:
            before_handoff = snapshot(q)[:, :, 0]
        reset_sites(q, schedule, sweep)
        for arm, reset in ((0, first), (1, last)):
            if sweep == reset and np.any(q[:, :, arm]):
                raise AssertionError("Incomplete all-site reset")
        exposure = np.zeros((count, n), dtype=int)
        late = sweep - (last + post - 2 * half)
        for step in range(n):
            edge = edges[:, step]
            success = update_encounter(values, rules, edge, draws[:, step].T[:, :, None], learner)
            exposure[donors, edge] += 1
            exposure[donors, (edge + 1) % n] += 1
            if late >= 0:
                late_success += success
        if sweep < last:
            bridge += exposure[:, None] * (schedule <= sweep)
        else:
            after += exposure
        if late >= 0:
            outcomes[late] = snapshot(q)
    if not np.array_equal(q[:, 0, :2], q[:, 1, :2]):
        raise AssertionError("Donor state survived a simultaneous reset")
    if np.any(after.sum(axis=1) != 2 * n * post):
        raise AssertionError("Incorrect post-handoff exposure")
    final = classify(outcomes, half, config["primary_fraction"])
    return {
        "blocks": blocks.tolist(), "rotation": rotation, "original_labels": labels.tolist(),
        "pre_handoff_labels": before_handoff.tolist(), "replacement_times": schedule.tolist(),
        "bridge_encounters": bridge.tolist(), "post_encounters": after.tolist(),
        "final_labels": final.tolist(),
        "late_production": (late_success.reshape(count, 2, arms) / (2 * half * n)).tolist(),
    }


def interval(mean, n, family, alpha, bound):
    radius = 2 * bound * np.sqrt(np.log(2 * family / alpha) / (2 * n))
    return [float(max(-bound, mean - radius)), float(min(bound, mean + radius))]


def summarize(records, conditions, config, stage):
    original = np.asarray(records["original_labels"])
    final = np.asarray(records["final_labels"])
    production = np.asarray(records["late_production"])
    placement_pairs = [(i, i + 1) for i, (name, _) in enumerate(conditions) if name == "cluster"]
    family = len(conditions) - len(CONTROLS) + len(placement_pairs)
    scores = [block_scores(original, outcome) for outcome in final.transpose(2, 0, 1)]
    arms = []
    for i, (name, count) in enumerate(conditions):
        outcome = final[:, :, i]
        average = float(scores[i].mean())
        row = {"layout": name, "founders": count, "score": average,
               "original": int(np.sum(original == outcome)),
               "opposite": int(np.sum(1 - original == outcome)),
               "unclassified": int(np.sum(outcome == -1)),
               "late_production": float(production[:, :, i].mean())}
        if count and stage == "confirmation":
            row["interval"] = interval(average, len(original), family, config["alpha"], 0.5)
        arms.append(row)
    contrasts = []
    for cluster, spread in placement_pairs:
        mean = float((scores[spread] - scores[cluster]).mean())
        result = {"founders": conditions[cluster][1], "spread_minus_cluster": mean}
        if stage == "confirmation":
            result["interval"] = interval(mean, len(original), family, config["alpha"], 1)
        contrasts.append(result)
    return arms, contrasts


def input_hashes():
    paths = [
        Path(__file__), STUDY / "protocol.md", STUDY / "config.json", PARENT,
        PARENT_STUDY / "config.json", Path(__file__).with_name("collective_role_turnover.py"),
        Path(__file__).with_name("collective_role_frustration.py"),
    ]
    return {str(path.relative_to(ROOT)): sha(path) for path in paths}


def run(stage, output, development):
    if output.exists():
        raise FileExistsError(output)
    parent = json.loads((PARENT_STUDY / "config.json").read_text())
    config = parent | json.loads((STUDY / "config.json").read_text())
    learner = json.loads(PARENT.read_text())["learner"]
    inputs = input_hashes()
    counts = config["founder_counts"]
    result = {"stage": stage, "inputs": inputs}
    if stage == "confirmation":
        freeze = json.loads(development.read_text())
        if freeze["stage"] != "development" or freeze["inputs"] != inputs or freeze["selected"] not in counts:
            raise ValueError("A qualifying development record with matching inputs is required")
        pos = counts.index(freeze["selected"])
        counts = counts[max(0, pos - 1):pos + 1]
        result["development_sha256"] = sha(development)
        result["frozen_count"] = freeze["selected"]
    states, history = donor_states(config, learner, stage)
    qualified = classify(history, 64, config["qualification_fraction"])
    blocks = np.flatnonzero(qualified >= 0)
    result.update(attempted=len(states), eligible=len(blocks), donor_labels=qualified.tolist(), selected=None)
    if len(blocks) >= config[stage]["minimum_eligible"]:
        conditions = [(name, 0) for name in CONTROLS]
        conditions += [(layout, count) for count in counts for layout in placements(count)]
        records = continuations(config, learner, stage, conditions, states[blocks], blocks)
        arms, contrasts = summarize(records, conditions, config, stage)
        controls_pass = arms[0]["score"] == arms[1]["score"] == 0 and arms[2]["score"] > config["minimum_effect"]
        result.update(records=records, arms=arms, placement_contrasts=contrasts, controls_pass=controls_pass)
        if controls_pass:
            passing = [row["founders"] for row in arms[3:]
                       if (row["score"] if stage == "development" else row["interval"][0]) > config["minimum_effect"]]
            result["selected"] = min(passing, default=None)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x") as stream:
        json.dump(result, stream, separators=(",", ":"), allow_nan=False)
        stream.write("\n")
    print(stage, result["eligible"], result["selected"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("development", "confirmation"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--development", type=Path)
    args = parser.parse_args()
    if args.stage == "confirmation" and args.development is None:
        parser.error("confirmation requires --development")
    run(args.stage, args.out, args.development)
