"""Convention inheritance after gradual replacement of local payoff learners."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from .collective_role_frustration import update_encounter


ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "experiments/collective-role-turnover"
PARENT = ROOT / "experiments/collective-role-frustration/config.json"
ARMS = ("gradual", "simultaneous", "intact")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources():
    paths = [STUDY / "config.json", STUDY / "protocol.md", PARENT, Path(__file__),
             Path(__file__).with_name("collective_role_frustration.py")]
    return {str(p.relative_to(ROOT)): sha(p) for p in paths}


def encounters(seed, purpose, blocks, n, sweeps):
    """Independent per-donor edges and draws with fixed, bounded memory use."""
    edges = [np.random.default_rng([seed, purpose, int(b), 0]) for b in blocks]
    draws = [np.random.default_rng([seed, purpose, int(b), 1]) for b in blocks]
    for begin in range(0, sweeps, 16):
        steps = min(16, sweeps - begin)
        e = np.stack([g.integers(n, size=(steps, n)) for g in edges], axis=1)
        u = np.stack([g.random((steps, n, 2)) for g in draws], axis=1)
        yield from zip(e, u)


def snapshot(values):
    n = values.shape[-2]
    diff = values[..., 1] - values[..., 0]
    alternating = np.where(np.arange(n) % 2, -diff, diff)
    return np.where((alternating > 0).all(axis=-1), 1,
                    np.where((alternating < 0).all(axis=-1), 0, -1)).astype(np.int8)


def classify(windows, half, fraction):
    last = windows[-2 * half:]
    final = last[-1]
    left = (last[:half] == final).mean(axis=0)
    right = (last[half:] == final).mean(axis=0)
    return np.where((final >= 0) & (left >= fraction) & (right >= fraction), final, -1)


def donor_states(config, learner, stage):
    schedule, n = config[stage], config["sites"]
    count = schedule["rings"]
    q = np.zeros((count, 1, n, 2))
    rules = np.zeros(q.shape[:-1], dtype=bool)
    history = []
    duration = config["donor_sweeps"]
    for sweep, (edges, draws) in enumerate(encounters(schedule["seed"], 0, range(count), n, duration)):
        for step in range(n):
            update_encounter(q, rules, edges[:, step], draws[:, step].T[:, :, None], learner)
        if sweep >= duration - 2 * max(config["qualification_half_windows"]):
            history.append(snapshot(q)[:, 0])
    return q[:, 0], np.stack(history)


def replacement(values, order, index):
    ring = np.arange(len(values))[:, None]
    mirrors = np.arange(2)[None, :]
    site = order[:, index, None]
    values[ring, mirrors, 0, site] = 0.0
    if index + 1 == order.shape[1]:
        values[:, :, 1] = 0.0


def prepare_copies(states, blocks, seed):
    count, n = states.shape[:2]
    copies = np.empty((count, 2, 3, n, 2))
    orders = np.empty((count, n), dtype=int)
    rotations = []
    for i, block in enumerate(blocks):
        rng = np.random.default_rng([seed, 1, int(block)])
        rotation = int(rng.integers(n))
        rotated = np.roll(states[i], rotation, axis=0)
        copies[i, 0] = rotated
        copies[i, 1] = rotated[:, ::-1]
        rotations.append(rotation)
        orders[i] = rng.permutation(n)
    return copies, orders, rotations


def continuations(config, learner, stage, spacing, states, blocks):
    seed, n = config[stage]["seed"], config["sites"]
    count = len(blocks)
    q, order, rotations = prepare_copies(states, blocks, seed)
    reference = snapshot(q)[:, :, 0]
    if np.any(reference < 0) or np.any(reference[:, 0] + reference[:, 1] != 1):
        raise AssertionError("Donor copies require opposite complete conventions")
    values = q.reshape(count, 6, n, 2)
    rules = np.zeros(values.shape[:-1], bool)
    final_reset = (n - 1) * spacing
    post, half = config["post_sweeps"], config["primary_half_window"]
    history = np.empty((post, count, 2, 3), dtype=np.int8)
    late_success = np.zeros((count, 6), int)
    late_b = np.zeros((count, 2, 3))
    exposure = np.zeros((count, 3, n), int)
    original = np.ones((count, 3, n), bool)
    idx = np.arange(count)
    for sweep, (edges, draws) in enumerate(encounters(seed, 100 + spacing, blocks, n, final_reset + post)):
        if sweep <= final_reset and sweep % spacing == 0:
            number = sweep // spacing
            replacement(q, order, number)
            site = order[idx, number]
            exposure[idx, 0, site] = 0
            original[idx, 0, site] = False
            if sweep == final_reset:
                original[:, 1] = False
                exposure[:, 1] = 0
                if np.any(original[:, :2]) or np.any(q[:, :, 1]):
                    raise AssertionError("Incomplete replacement")
        t = sweep - final_reset
        # Schedules match across copies and arms; each encounter contributes two exposures.
        site_counts = np.zeros((count, n), int)
        for step in range(n):
            edge = edges[:, step]
            success = update_encounter(values, rules, edge, draws[:, step].T[:, :, None], learner)
            site_counts[idx, edge] += 1
            site_counts[idx, (edge + 1) % n] += 1
            if t >= post - 2 * half:
                late_success += success
        exposure += site_counts[:, None, :]
        if t >= 0:
            history[t] = snapshot(q)
            if t >= post - 2 * half:
                diff = q[..., 1] - q[..., 0]
                late_b += ((diff > 0) + 0.5 * (diff == 0)).mean(axis=-1)
    if not np.array_equal(q[:, 0, 1], q[:, 1, 1]):
        raise AssertionError("Complete reset retained donor-label information")
    if not np.all(exposure[:, 1].sum(axis=1) == 2 * n * post):
        raise AssertionError("Post-reset exposure mismatch")
    duration = post + final_reset
    first = np.zeros((count, 2, 3), dtype=int)
    for end in range(2 * half, post + 1):
        label = classify(history[end - 2 * half:end], half, config["primary_fraction"])
        first[(first == 0) & (label >= 0)] = end
    late = classify(history, half, config["primary_fraction"])
    rows = []
    for i, block in enumerate(blocks):
        entry = {"block": int(block), "rotation": rotations[i], "donor_copy_orientations": reference[i].tolist(),
                 "gradual_replacement_order": order[i].tolist(),
                 "gradual_sweeps_since_introduction": (duration - spacing * np.argsort(order[i])).tolist(),
                 "simultaneous_sweeps_since_introduction": post,
                 "intact_continuation_sweeps": duration, "arms": {}}
        for j, name in enumerate(ARMS):
            scores = late[i, :, j]
            entry["arms"][name] = {
                "final_orientations": scores.tolist(), "site_encounters": exposure[i, j].tolist(),
                "post_first_qualified_sweep": first[i, :, j].tolist(),
                "late_production": (late_success.reshape(count, 2, 3)[i, :, j] / (2 * half * n)).tolist(),
                "late_preferred_B": (late_b[i, :, j] / (2 * half)).tolist(),
            }
        rows.append(entry)
    return rows


def summarize(rows, config, seed):
    labels = np.array([r["donor_copy_orientations"] for r in rows])
    metrics = {}
    for name in ARMS:
        data = [r["arms"][name] for r in rows]
        final = np.array([r["final_orientations"] for r in data])
        original = (labels == final).mean(axis=1)
        opposite = (1 - labels == final).mean(axis=1)
        metrics[name] = (original, opposite)
    gradual, opposite = metrics["gradual"]
    contrasts = np.column_stack([gradual - metrics["simultaneous"][0], 0.5 * (gradual - opposite)])
    rng = np.random.default_rng([seed, 2])
    sampled = rng.integers(len(rows), size=(config["bootstrap_draws"], len(rows)))
    estimates = np.vstack([contrasts.mean(axis=0), np.quantile(contrasts[sampled].mean(axis=1),
                                                               [0.025, 0.975], axis=0)]).T
    arms = {}
    for name, (orig, opp) in metrics.items():
        data = [r["arms"][name] for r in rows]
        waits = np.array([r["post_first_qualified_sweep"] for r in data])
        arms[name] = {"original": float(orig.mean()), "opposite": float(opp.mean()),
                      "unclassified": float(1 - orig.mean() - opp.mean()),
                      "late_production": float(np.mean([r["late_production"] for r in data])),
                      "preferred_B": float(np.mean([r["late_preferred_B"] for r in data])),
                      "ever_coordinated": float((waits > 0).mean()),
                      "observed_median_sweeps": float(np.median(waits[waits > 0])) if waits.any() else None}
    grad_final = np.array([r["arms"]["gradual"]["final_orientations"] for r in rows]).ravel()
    shuffled = np.mean([(rng.permutation(labels.ravel()) == grad_final).mean() for _ in range(9999)])
    chance = float((grad_final >= 0).mean() / 2)
    return {"eligible": len(rows), "arms": arms, "retention_difference": estimates[0].tolist(),
            "excess_over_rediscovery": estimates[1].tolist(), "shuffled_reference": float(shuffled),
            "analytical_shuffled_reference": chance, "shuffle_check": bool(abs(shuffled - chance) <= 0.01)}


def run(stage, output, freeze_path):
    config = json.loads((STUDY / "config.json").read_text())
    learner = json.loads(PARENT.read_text())["learner"]
    inputs = sources()
    freeze = None
    if stage == "confirmation":
        freeze = json.loads(freeze_path.read_text())
        if freeze["inputs"] != inputs or not freeze["advance"]:
            raise ValueError("Confirmation requires a qualifying development freeze with matching inputs.")
    if output.exists():
        raise FileExistsError(output)
    states, history = donor_states(config, learner, stage)
    half_options = config["qualification_half_windows"] if freeze is None else [freeze["donor_half"]]
    spacing_options = config["spacing_candidates"] if freeze is None else [freeze["spacing"]]
    result = {"stage": stage, "inputs": inputs, "attempted": len(states), "qualification": {},
              "comparisons": {}, "advance": False}
    if freeze:
        result["development_sha256"] = sha(freeze_path)
    for half in half_options:
        labels = classify(history, half, config["qualification_fraction"])
        blocks = np.flatnonzero(labels >= 0)
        result["qualification"][half] = labels.tolist()
        if len(blocks) >= (2 if freeze else config["minimum_development_eligible"]):
            result["donor_half"] = half
            break
    if "donor_half" in result:
        best = -float("inf")
        for spacing in spacing_options:
            rows = continuations(config, learner, stage, spacing, states[blocks], blocks)
            summary = summarize(rows, config, config[stage]["seed"])
            result["comparisons"][spacing] = {"summary": summary, "records": rows}
            index = 1 if freeze else 0
            smaller_effect = min(summary[k][index] for k in ("retention_difference", "excess_over_rediscovery"))
            if smaller_effect > best:
                best = smaller_effect
                result["spacing"] = spacing
                result["advance"] = (best > config["minimum_effect"] and summary["shuffle_check"] and
                                     summary["arms"]["intact"]["original"] >= 0.75)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x") as handle:
        json.dump(result, handle, separators=(",", ":"), allow_nan=False)
        handle.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("development", "confirmation"))
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--development", type=Path, default=STUDY / "results/development.json")
    args = parser.parse_args()
    run(args.stage, args.out, args.development)
