"""Measure conflict in rings of private, payoff-driven learners."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from .complementary_roles import clopper_pearson


REGIMES = ("fixed", "moving", "diffuse")
ARMS = ("zero", "one", "two")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def update_encounter(values, equal_edges, edges, draws, learner):
    """Update three arms on independent rings with a common encounter per block."""
    ring = np.arange(len(values))[:, None]
    arm = np.arange(values.shape[1])
    left = edges[:, None]
    right = (left + 1) % values.shape[2]
    chosen = []
    for site, uniform in zip((left, right), draws):
        q = values[ring, arm, site]
        log_odds = (q[:, :, 0] - q[:, :, 1]) / learner["softmax_temperature"]
        chosen.append((uniform >= np.exp(-np.logaddexp(0, -log_odds))).astype(int))
    success = (chosen[0] == chosen[1]) == equal_edges[ring, arm, left]
    reward = np.where(success, learner["success_payoff"], learner["failure_payoff"])
    for site, action in zip((left, right), chosen):
        old = values[ring, arm, site, action]
        values[ring, arm, site, action] = old + learner["learning_rate"] * (reward - old)
    return success


def policy_summary(preferences, equal_edges, rules):
    """Classify a single ring using snapshots. Ties are encoded as -1."""
    steps, size = preferences.shape
    valid = (preferences >= 0).all(axis=1)
    defects = (preferences == np.roll(preferences, -1, axis=1)) != equal_edges
    count = np.where(valid, defects.sum(axis=1), -1)
    single = count == 1
    sites = defects.argmax(axis=1)
    visits = np.bincount(sites[single], minlength=size)
    adjacent = (sites[1:] - sites[:-1]) % size
    moves = int((single[1:] & single[:-1] & ((adjacent == 1) | (adjacent == size - 1))).sum())
    modal = float(visits.max() / single.sum()) if single.any() else 0.0
    both = (preferences[1:] >= 0) & (preferences[:-1] >= 0)
    flips = int(((preferences[1:] != preferences[:-1]) & both).sum())
    regime = "unclassified"
    if single.mean() >= rules["single_fraction"]:
        if modal >= rules["fixed_modal_fraction"]:
            regime = "fixed"
        elif (modal <= rules["moving_modal_ceiling"]
              and np.count_nonzero(visits) >= rules["moving_min_sites"]
              and moves >= rules["moving_min_neighbor_moves"]):
            regime = "moving"
    elif ((count >= 3).mean() >= rules["diffuse_fraction"]
          and flips / (steps - 1) >= rules["diffuse_flips_per_sweep"]):
        regime = "diffuse"
    return {
        "regime": regime, "tie_snapshots": int((~valid).sum()),
        "defect_count_histogram": np.bincount(count[valid], minlength=size + 1).tolist(),
        "single_edge_visits": visits.tolist(), "adjacent_moves": moves,
        "greedy_action_changes": flips,
        "preferred_b_bits": np.packbits(preferences == 1, axis=1).tobytes().hex(),
        "tied_bits": np.packbits(preferences < 0, axis=1).tobytes().hex() if not valid.all() else "",
    }


def simulate(config, stage, size, schedule):
    settings = config[stage]
    rings = settings["rings"]
    schedule_id = int(schedule == "balanced")
    streams = [np.random.default_rng([settings["seed"], size, schedule_id, i]) for i in range(rings)]
    equal = np.zeros((rings, len(ARMS), size), dtype=bool)
    for i, rng in enumerate(streams):
        sites = rng.permutation(size)
        equal[i, 1, sites[0]] = True
        equal[i, 2, sites[:2]] = True
    learner = config["learner"]
    values = np.full((*equal.shape, 2), learner["initial_action_value"], dtype=float)
    exposure = np.zeros((rings, size), dtype=int)
    failures = np.zeros(equal.shape, dtype=int)
    ring = np.arange(rings)
    late = config["late_sweeps"]
    snapshots = np.empty((rings, len(ARMS), late, size), dtype=np.int8)
    for sweep in range(config["sweeps"]):
        if schedule == "balanced":
            edges = np.stack([rng.permutation(size) for rng in streams])
        else:
            edges = np.stack([rng.integers(size, size=size) for rng in streams])
        uniforms = np.stack([rng.random((size, 2)) for rng in streams])
        late_index = sweep - (config["sweeps"] - late)
        for step in range(size):
            chosen_edges = edges[:, step]
            draws = (uniforms[:, step, 0, None], uniforms[:, step, 1, None])
            success = update_encounter(values, equal, chosen_edges, draws, learner)
            if late_index >= 0:
                exposure[ring, chosen_edges] += 1
                failures[ring[:, None], np.arange(len(ARMS)), chosen_edges[:, None]] += ~success
        if late_index >= 0:
            a, b = values[..., 0], values[..., 1]
            snapshots[:, :, late_index] = np.where(a == b, -1, b > a)
    records = []
    for i in range(rings):
        arms = {}
        for j, name in enumerate(ARMS):
            outcome = policy_summary(snapshots[i, j], equal[i, j], config["recognition"])
            arms[name] = {
                "equal_edges": np.flatnonzero(equal[i, j]).tolist(),
                "failures_by_edge": failures[i, j].tolist(),
                "production": float(1 - failures[i, j].sum() / (size * late)), **outcome,
            }
        records.append({"ring": i, "exposures": exposure[i].tolist(), "arms": arms})
    return records


def summarize(records, size, config, rng):
    late = config["late_sweeps"]
    result = {}
    for arm in ARMS:
        rows = [r["arms"][arm] for r in records]
        histograms = np.array([r["defect_count_histogram"] for r in rows])
        result[arm] = {
            "regime_counts": {regime: sum(r["regime"] == regime for r in rows)
                              for regime in (*REGIMES, "unclassified")},
            "mean_production": float(np.mean([r["production"] for r in rows])),
            "zero_fraction": float(histograms[:, 0].mean() / late),
            "single_fraction": float(histograms[:, 1].mean() / late),
            "mean_adjacent_moves": float(np.mean([r["adjacent_moves"] for r in rows])),
            "mean_greedy_changes_per_sweep": float(np.mean([r["greedy_action_changes"] for r in rows]) / (late-1)),
        }
    visits = np.array([r["arms"]["one"]["single_edge_visits"] for r in records])
    marks = np.array([r["arms"]["one"]["equal_edges"][0] for r in records])
    indices = np.arange(len(records))
    observed = int(visits[indices, marks].sum())
    expected = visits.sum() / size
    locations = rng.integers(size, size=(config["localization_permutations"], len(records)))
    random_sums = visits[indices, locations].sum(axis=1)
    result["localization"] = {
        "fraction_at_reversed_edge": observed / (late * len(records)),
        "uniform_expectation": float(expected / (late * len(records))),
        "two_sided_shift_p": float((1 + np.count_nonzero(np.abs(random_sums - expected) >= abs(observed - expected)))
                                   / (1 + len(random_sums))),
    }
    return result


def run(stage, config_path, discovery_path=None):
    config = json.loads(config_path.read_text())
    sources = {
        "config": digest(config_path),
        "simulation": digest(Path(__file__)),
        "binomial_intervals": digest(Path(__file__).with_name("complementary_roles.py")),
        "protocol": digest(config_path.with_name("protocol.md")),
    }
    selected = None
    if stage == "confirmation":
        if discovery_path is None:
            raise ValueError("Confirmation needs a frozen qualifying discovery")
        discovery = json.loads(discovery_path.read_text())
        if discovery["stage"] != "discovery" or discovery["sources"] != sources or discovery["selected"] not in REGIMES:
            raise ValueError("Discovery did not qualify under the frozen inputs")
        selected = discovery["selected"]
    result = {"stage": stage, "sources": sources, "cells": []}
    if discovery_path is not None:
        result["discovery_sha256"] = digest(discovery_path)
    for size in config[stage]["sizes"]:
        for schedule in config[stage]["schedules"]:
            records = simulate(config, stage, size, schedule)
            summary = summarize(records, size, config, np.random.default_rng([config[stage]["seed"], size,
                                                                              int(schedule == "balanced"), 4294967295]))
            counts = summary["one"]["regime_counts"]
            if stage == "discovery":
                qualifies = [name for name in REGIMES if counts[name] >= config["discovery_gate_rings"]]
                selected = qualifies[0] if len(qualifies) == 1 else None
            else:
                summary["selected_rate_interval"] = clopper_pearson(counts[selected], len(records), 0.9875)
            result["cells"].append({"size": size, "schedule": schedule, "summary": summary, "rings": records})
    result["selected"] = selected
    if stage == "confirmation":
        result["confirmed"] = all(cell["summary"]["selected_rate_interval"][0] > config["confirmation_min_rate"]
                                  for cell in result["cells"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("discovery", "confirmation"))
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--discovery", type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("output already exists")
    data = run(args.stage, args.config, args.discovery)
    with args.out.open("x") as stream:
        json.dump(data, stream, separators=(",", ":"), allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
