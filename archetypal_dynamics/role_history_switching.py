"""Predict which same-role learner switches after a novel partner assignment."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np

from archetypal_dynamics.complementary_roles import learn_pairs, score_pairs


ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "experiments/role-history-and-switching"
ORIGINAL = ROOT / "experiments/complementary-role-specialization/config.json"
PREDICTORS = ("smaller_gap", "larger_alternate", "smaller_trained")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def input_hashes():
    paths = [Path(__file__), Path(__file__).with_name("complementary_roles.py"),
             STUDY / "protocol.md", STUDY / "config.json", ORIGINAL]
    return {str(path.relative_to(ROOT)): digest(path) for path in paths}


def stream(seed, block, purpose, index=0):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, block, purpose, index])))


def predictions(states, role):
    """Chance of a focal-switch prediction: 1, 0, or 0.5 for an exact tie."""
    trained, alternate = states[..., role], states[..., 1 - role]
    scores = np.stack([alternate - trained, alternate, -trained], axis=-1)
    differences = scores[:, 0] - scores[:, 1]
    return 0.5 + 0.5 * np.sign(differences)


def outcomes(actions, role, measurement):
    scores = score_pairs(actions, measurement["windows_1_indexed_inclusive"],
                         measurement["minimum_assigned_action_fraction_inclusive"])
    trained = "AB"[role]
    return np.asarray([
        -1 if row["orientation"] is None else int(row["orientation"][0] != trained)
        for row in scores
    ], dtype=np.int8)


def check_symmetries(draws, states, actions, learner, payoffs):
    # Full action trajectories catch errors that late role labels could conceal.
    for transformed_draws, transformed_states, expected in (
        (draws, states, actions),
        (draws[:, :, ::-1], states[:, ::-1], actions[:, :, ::-1]),
        (1 - draws, states[:, :, ::-1], 1 - actions),
    ):
        observed, _ = learn_pairs(transformed_draws, learner, *payoffs, transformed_states)
        np.testing.assert_array_equal(observed, expected)


def simulate(config, original, stage):
    schedule = config[stage]
    partners, replays = config["partners"], config["replays"]
    rounds = original["task"]["rounds"]
    learner, measurement = original["learner"], original["measurement"]
    reward = original["task"]["gross_reward_per_agent"]["joint_production"]
    cost = original["task"]["cost_per_action"]
    payoffs = [reward[key] - cost for key in ("different_actions", "same_action")]
    records = []
    for start in range(0, schedule["blocks"], 8):
        blocks = range(start, min(start + 8, schedule["blocks"]))
        seed = schedule["seed"]
        uniforms = np.stack([stream(seed, block, 0, i).random((rounds, 2))
                             for block in blocks for i in range(partners + 1)])
        trained_actions, terminal = learn_pairs(uniforms, learner, *payoffs)
        donors = score_pairs(trained_actions, measurement["windows_1_indexed_inclusive"],
                             measurement["minimum_assigned_action_fraction_inclusive"])
        eligible, states, draws = [], [], []
        for offset, block in enumerate(blocks):
            first = offset * (partners + 1)
            role = block % 2
            orientations = [row["orientation"] for row in donors[first:first + partners + 1]]
            record = dict(block=block, role=role, donor_orientations=orientations)
            records.append(record)
            if None in orientations:
                continue
            slots = [orientation.index("AB"[role]) for orientation in orientations]
            values = terminal[first + np.arange(partners + 1), slots]
            record["terminal_values"] = values.tolist()
            pairs = np.stack([np.broadcast_to(values[0], values[1:].shape), values[1:]], axis=1)
            states.append(np.repeat(pairs, replays, axis=0))
            draws.append(stream(seed, block, 1).random((partners * replays, rounds, 2)))
            eligible.append(record)
        if not eligible:
            continue
        states, draws = np.concatenate(states), np.concatenate(draws)
        averaged = np.broadcast_to(states.mean(axis=1, keepdims=True), states.shape)
        for arm, initial in (("natural", states), ("transplant", states[:, ::-1]), ("equal", averaged)):
            actions, _ = learn_pairs(draws, learner, *payoffs, initial)
            if arm == "natural" and start == 0:
                check_symmetries(draws[:4], initial[:4], actions[:4], learner, payoffs)
            for i, chunk in enumerate(np.split(actions, len(eligible))):
                labels = outcomes(chunk, eligible[i]["role"], measurement)
                eligible[i][arm] = labels.reshape(partners, replays).tolist()
    return records


def credit(predicted, y):
    return 0.5 + (2 * predicted - 1) * (y - 0.5)


def block_metrics(record, predictor):
    values = np.asarray(record["terminal_values"])
    states = np.stack([np.broadcast_to(values[0], values[1:].shape), values[1:]], axis=1)
    pred = predictions(states, record["role"])[:, predictor, None]
    raw = {key: np.asarray(record[key]) for key in ("natural", "transplant", "equal")}
    y, swapped, equal = [np.where(raw[key] == -1, 0.5, raw[key]) for key in raw]
    partner_means = y.mean(axis=1)
    halves = np.split(partner_means, 2)
    within = y.var(axis=1, ddof=1).mean()
    return {
        "advantage": credit(pred, y).mean() - 0.5,
        "transplant_resident_accuracy": credit(1 - pred, swapped).mean(),
        "transplant_original_slot_accuracy": credit(pred, swapped).mean(),
        "transplant_changed_outcome": (raw["natural"] != raw["transplant"]).mean(),
        "equalized_original_slot_accuracy": credit(pred, equal).mean(),
        "unresolved_natural": (raw["natural"] < 0).mean(),
        "unresolved_transplant": (raw["transplant"] < 0).mean(),
        "unresolved_equal": (raw["equal"] < 0).mean(),
        "focal_switch_credit": y.mean(), "first_half": halves[0].mean(),
        "second_half": halves[1].mean(), "within_match_variance": within,
        "between_partner_variance": partner_means.var(ddof=1) - within / y.shape[1],
    }


def summarize(records, predictor, config):
    groups = [[block_metrics(row, predictor) for row in records
               if row["role"] == role and "natural" in row] for role in (0, 1)]
    keys = list(groups[0][0])
    groups = [np.array([[row[key] for key in keys] for row in group]) for group in groups]
    rng = np.random.default_rng(config["bootstrap_seed"])
    names = keys + ["between_focal_variance"]

    def estimate(group, indices):
        sampled = group[indices]
        first, second = (sampled[:, :, keys.index(key)] for key in ("first_half", "second_half"))
        covariance = ((first - first.mean(axis=1, keepdims=True)) *
                      (second - second.mean(axis=1, keepdims=True))).sum(axis=1) / (first.shape[1] - 1)
        return np.column_stack([sampled.mean(axis=1), covariance])

    estimates = np.mean([estimate(g, np.arange(len(g))[None])[0] for g in groups], axis=0)
    draws = []
    for offset in range(0, config["bootstrap_draws"], 200):
        size = min(200, config["bootstrap_draws"] - offset)
        draws.append(np.mean([estimate(g, rng.integers(0, len(g), (size, len(g))))
                              for g in groups], axis=0))
    bounds = np.quantile(np.concatenate(draws), [0.025, 0.975], axis=0)
    metrics = {key: [float(estimates[i]), *bounds[:, i].tolist()] for i, key in enumerate(names)}
    return {"eligible_A_B": [len(g) for g in groups], "attempted": len(records),
            "predictor": PREDICTORS[predictor], "metrics": metrics}


def write_json(path, content):
    path.write_text(json.dumps(content, indent=2, allow_nan=False) + "\n")


def run(stage, out, freeze_path):
    config, original = [json.loads(path.read_text()) for path in (STUDY / "config.json", ORIGINAL)]
    inputs = input_hashes()
    if stage == "confirmation":
        freeze = json.loads(freeze_path.read_text())
        if freeze["inputs"] != inputs:
            raise ValueError("Inputs differ from the development freeze")
        predictor = PREDICTORS.index(freeze["predictor"])
    out.mkdir(parents=True, exist_ok=False)
    records = simulate(config, original, stage)
    counts = [sum("natural" in row and row["role"] == role for row in records) for role in (0, 1)]
    path = out / "blocks.jsonl.gz"
    lines = "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in records)
    path.write_bytes(gzip.compress(lines.encode(), mtime=0))
    if min(counts) < 2:
        raise ValueError(f"Insufficient independent blocks for inference: {counts}; see {path}")
    if stage == "development":
        advantages = [
            np.mean([np.mean([block_metrics(row, i)["advantage"] for row in records
                              if "natural" in row and row["role"] == role]) for role in (0, 1)])
            for i in range(len(PREDICTORS))
        ]
        predictor = int(np.argmax(advantages))
    summary = summarize(records, predictor, config)
    summary["inputs"] = inputs
    summary["block_records_sha256"] = digest(path)
    if stage == "development":
        summary["candidate_advantages"] = dict(zip(PREDICTORS, advantages))
    else:
        low, high = summary["metrics"]["advantage"][1:]
        margin = config["minimum_advantage"]
        summary["decision"] = ("above_margin" if low > margin else
                               "below_margin" if high < margin else "unresolved")
        summary["freeze_sha256"] = digest(freeze_path)
    write_json(out / "summary.json", summary)
    if stage == "development":
        write_json(out / "freeze.json", {"predictor": PREDICTORS[predictor], "inputs": inputs,
                                         "summary_sha256": digest(out / "summary.json")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("development", "confirmation"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, default=STUDY / "development/freeze.json")
    args = parser.parse_args()
    run(args.stage, args.out, args.freeze)
