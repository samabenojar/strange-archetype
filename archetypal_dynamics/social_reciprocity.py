"""Pilot study of helping learned through direct and shuffled returns."""

import argparse
import csv
from dataclasses import dataclass
import hashlib
from itertools import permutations, product
import json
from pathlib import Path
import platform
from tempfile import TemporaryDirectory

import numpy as np

from . import analysis, social_calibration, social_identifiability, social_observation_validation, social_roles
from .analysis import wilson_interval
from .social_observation_validation import PRACTICAL, TWO, observation_scores
from .social_roles import CONDITIONS, POSITIVES, replay

ACTORS = 8
CELLS = tuple(product(range(2), repeat=2))
PROBES = 104
CUTOFF = .125
BASE_LOG_ODDS = np.log(.2 / .8)
ARMS = ("direct", "shuffled")
LEARNING_RATE = .1
ARRIVAL_PAYOFF = 5
ALL_PERMUTATIONS = tuple(permutations(range(4)))
CROSS_SHUFFLES = np.array([p for p in ALL_PERMUTATIONS if all(p[i] != i for i in range(4))])
WITHIN_SHUFFLES = np.array([p for p in ALL_PERMUTATIONS if all(p[i] // 2 != i // 2 for i in range(4))])


@dataclass
class Probes:
    travel: np.ndarray
    peers: np.ndarray
    action_uniforms: np.ndarray


def familiar_routes(rng, size):
    """Assign four actors to each route independently in each population."""
    return (rng.permutation(np.tile(np.arange(ACTORS), (size, 1)), axis=1) >= 4).astype(int)


def eligible_travel():
    travel = np.array(list(product(range(2, 5), range(2), range(1, 6))))
    distance, traffic, detour = travel.T
    opened, open_time = replay(distance, traffic, detour, 0, True)
    closed, closed_time = replay(distance, traffic, detour, 0, False)
    return travel[opened & ~closed & (open_time > closed_time)]


def make_probes(rng, first_routes):
    shape = (len(first_routes), ACTORS, PROBES)
    candidates = eligible_travel()
    actors = np.arange(ACTORS)
    plans = []
    for window in range(2):
        familiar = first_routes ^ window
        travel = candidates[rng.integers(len(candidates), size=shape)]
        peers = np.empty(shape + (4,), dtype=np.uint8)
        for cell, (own, peer) in enumerate(CELLS):
            route = familiar ^ (1 - own)
            options = (familiar[:, None, :] == route[..., None]) == bool(peer)
            options &= actors[:, None] != actors[None, :]
            peers[..., cell] = np.argmax(
                np.where(options[:, :, None, :], rng.random(shape + (ACTORS,)), -1), axis=-1
            )
        plans.append(Probes(travel, peers, rng.random(shape + (4,))))
    return plans


def exchange_pairs(rng, experienced):
    """Pair actors and retain their ordered experience groups for shuffling."""
    size = len(experienced)
    rows = np.arange(size)[:, None]
    slots = np.argsort(2 * experienced + rng.random(experienced.shape), axis=1)
    cross = rng.random(size) < 4 / 7
    partner_slots = np.where(cross[:, None], np.arange(ACTORS) ^ 4, np.arange(ACTORS) ^ 1)
    partners = np.empty_like(slots)
    partners[rows, slots] = slots[rows, partner_slots]
    return partners, slots, cross


def shuffle_returns(rng, partners, slots, cross):
    size = len(partners)
    rows = np.arange(size)[:, None]
    shuffled_slots = np.empty_like(slots)
    for offset in (0, 4):
        shuffled_slots[:, offset:offset + 4] = offset + np.where(
            cross[:, None],
            CROSS_SHUFFLES[rng.integers(len(CROSS_SHUFFLES), size=size)],
            WITHIN_SHUFFLES[rng.integers(len(WITHIN_SHUFFLES), size=size)],
        )
    sources = np.empty_like(slots)
    sources[rows, slots] = partners[rows, slots[rows, shuffled_slots]]
    return sources


def opening_probability(values):
    return 1 / (1 + np.exp(-(BASE_LOG_ODDS + values[..., 1] - values[..., 0])))


def credit_decision(table, state, opened, arrived, closed_arrival=0):
    rows = np.arange(len(table))[:, None]
    key = (rows, np.arange(ACTORS), *state, opened)
    values = table[key]
    table[key] = values + LEARNING_RATE * (ARRIVAL_PAYOFF * (arrived.astype(int) - closed_arrival) - opened - values)


def learn(first_routes, seed, blocks, rounds, *, center_reward=False, audit=None):
    """Return policy tables indexed by arm, population, window, actor, state, action."""
    rng = np.random.default_rng(seed)
    size = len(first_routes)
    rows = np.arange(size)[:, None]
    actors = np.arange(ACTORS)
    tables = np.zeros((len(ARMS), size, ACTORS, 2, 2, 2, 2, 2))
    snapshots = []
    for window in range(2):
        familiar = first_routes ^ window
        for block in range(blocks):
            route = rng.integers(2, size=(size, 1))
            experienced = (familiar == route).astype(int)
            partner, slots, cross = exchange_pairs(rng, experienced)
            peer_experience = experienced[rows, partner]
            previous_opening = np.zeros((len(ARMS), size, ACTORS), dtype=int)
            previous_states = [None] * len(ARMS)
            previous_actions = np.zeros_like(previous_opening)
            for round_index in range(rounds):
                distance = rng.integers(2, 5, size=(size, 1))
                traffic = rng.integers(2, size=(size, 1))
                novice_detour = rng.integers(1, 6, size=(size, 1))
                experienced_detour = rng.integers(1, 4, size=(size, 1))
                detour = np.where(experienced, experienced_detour, novice_detour)
                uniforms = rng.random((size, ACTORS))
                shuffled = shuffle_returns(rng, partner, slots, cross)
                opens_arrival = replay(distance, traffic, detour, 0, True)[0]
                closed_arrival = replay(distance, traffic, detour, 0, False)[0]
                for arm, return_source in enumerate((partner, shuffled)):
                    state = (experienced, peer_experience, traffic, previous_opening[arm].copy())
                    values = tables[arm][rows, actors, *state]
                    opened = (uniforms < opening_probability(values)).astype(int)
                    incoming = opened[rows, return_source]
                    arrived = np.where(incoming, opens_arrival, closed_arrival)
                    if audit is not None:
                        audit(window, block, round_index, arm, tables[arm], state, values, opened,
                              return_source, opens_arrival, closed_arrival, arrived)
                    if round_index:
                        credit_decision(tables[arm], previous_states[arm], previous_actions[arm],
                                        arrived, closed_arrival if center_reward else 0)
                    previous_states[arm] = state
                    previous_actions[arm] = opened
                    previous_opening[arm] = incoming
        snapshots.append(tables.copy())
    return np.stack(snapshots, axis=2)


def probe_probabilities(plan, policy, previous_opening):
    traffic = plan.travel[..., 1]
    rows = np.arange(len(policy))[:, None, None]
    actors = np.arange(ACTORS)[None, :, None]
    return np.stack([
        opening_probability(policy[rows, actors, own, peer, traffic, previous_opening])
        for own, peer in CELLS
    ], axis=-1)


def count_openings(plan, probabilities):
    opened = plan.action_uniforms < probabilities
    peers = np.where(opened[..., 3], 1 << plan.peers[..., 3], 0).astype(np.uint8)
    return opened.sum(axis=-2), np.bitwise_or.reduce(peers, axis=-1)


def score(eligible, opens, peers):
    return observation_scores(eligible, opens, peers)[PRACTICAL.index(TWO)]


def measure(plans, policies):
    """Measure both arms without changing the policy snapshots."""
    eligible = np.full((policies.shape[1], 2, ACTORS), PROBES)
    pooled_scores, window_scores, policy_rates = [], [], []
    for policy in policies:
        rates = [
            [probe_probabilities(plan, policy[:, window], history) for window, plan in enumerate(plans)]
            for history in (0, 1)
        ]
        opens, peers = zip(*(count_openings(p, r) for p, r in zip(plans, rates[0], strict=True)), strict=True)
        opens = np.stack(opens, axis=1)
        peers = np.stack(peers, axis=1)
        pooled_scores.append(score(eligible, opens, peers))
        window_scores.append(np.stack([
            score(eligible[:, w:w + 1], opens[:, w:w + 1], peers[:, w:w + 1]) for w in range(2)
        ], axis=1))
        policy_rates.append(np.asarray(rates).mean(axis=-2))
    return np.asarray(pooled_scores), np.asarray(window_scores), np.asarray(policy_rates)


def scripted_probabilities(condition, plan, focal):
    probabilities = np.full(plan.action_uniforms.shape, .2)
    planted = np.arange(ACTORS)[None, :, None] == focal[:, None, None]
    if condition in POSITIVES:
        probabilities[..., 3] += (.2 if condition == "helper" else .6) * planted
    elif condition == "habitual":
        probabilities += .05 * planted[..., None]
    elif condition == "bottleneck":
        probabilities[..., 2:] += .6 * (planted & (plan.travel[..., 1] == 1))[..., None]
    elif condition == "novice":
        probabilities[..., 1::2] += .4
    # Personal shortcuts cannot occur in an eligible context.
    return probabilities


def validate_probes(seed, populations):
    records = []
    for index, condition in enumerate(CONDITIONS):
        rng = np.random.default_rng([seed, index])
        count = 0
        for start in range(0, populations, 100):
            size = min(100, populations - start)
            focal = rng.integers(ACTORS, size=size)
            plans = make_probes(rng, familiar_routes(rng, size))
            opens, peers = zip(*(count_openings(p, scripted_probabilities(condition, p, focal)) for p in plans),
                               strict=True)
            labelled = score(
                np.full((size, 2, ACTORS), PROBES), np.stack(opens, axis=1), np.stack(peers, axis=1)
            ) > CUTOFF
            if condition in POSITIVES:
                count += int((labelled[np.arange(size), focal] & (labelled.sum(axis=1) == 1)).sum())
            else:
                count += int(labelled.any(axis=1).sum())
        low, high = wilson_interval(count, populations)
        passed = low >= .90 if condition in POSITIVES else high <= .05
        records.append((condition, count, populations, count / populations, low, high, passed))
    return records


def write_csv(path, fields, rows):
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(fields)
        writer.writerows(rows)


def describe_pilot(pooled, windows, policy_rates, seed, resamples):
    outcomes = (
        ("Any pooled label", (pooled > CUTOFF).any(axis=-1)),
        ("Same actor qualifies in both windows", (windows > CUTOFF).all(axis=2).any(axis=-1)),
    )
    size = pooled.shape[1]
    rng = np.random.default_rng(seed)
    samples = rng.integers(size, size=(resamples, size))
    lines = [
        "", "## Learned comparison", "",
        f"{size} paired populations. Intervals use {resamples:,} paired bootstrap resamples.", "",
        "| Outcome | Direct | Shuffled | Difference (95% interval) |",
        "|---|---:|---:|---:|",
    ]
    for name, values in outcomes:
        direct, shuffled = values.sum(axis=1)
        difference = values[0].astype(int) - values[1]
        low, high = np.quantile(difference[samples].mean(axis=1), [.025, .975])
        lines.append(f"| {name} | {direct}/{size} ({direct / size:.1%}) | {shuffled}/{size} ({shuffled / size:.1%}) | "
                     f"{difference.mean():+.1%} [{low:+.1%}, {high:+.1%}] |")
    if not outcomes[1][1].any():
        lines.extend(["", "Neither arm had a repeat qualifier. The persistence interval is zero-width because every observed pair had the same outcome."])
    lines.extend([
        "", "## Opening probabilities", "",
        "Exact policy probabilities averaged over scheduled traffic contexts, actors, layouts, and populations.", "",
        "| Return arm | Previous incoming opening | Unfamiliar / Experienced | Unfamiliar / Novice | "
        "Familiar / Experienced | Familiar / Novice |",
        "|---|---|---:|---:|---:|---:|",
    ])
    for arm, rates in zip(ARMS, policy_rates, strict=True):
        for history, values in enumerate(rates.mean(axis=(1, 2, 3))):
            formatted = " | ".join(f"{value:.1%}" for value in values)
            lines.append(f"| {arm} | {'yes' if history else 'no'} | {formatted} |")
    lines.extend(["", "The learned comparison is a development pilot."])
    return lines


def run(config_path, output):
    if output.exists():
        raise FileExistsError(output)
    config = json.loads(config_path.read_text())
    seeds = config["seeds"]
    root = Path(__file__).resolve().parents[1]
    protocol = config_path.with_name("protocol.md")
    modules = (analysis, social_calibration, social_identifiability, social_observation_validation, social_roles)
    inputs = [config_path, protocol, root / "uv.lock", Path(__file__)]
    inputs += [Path(module.__file__) for module in modules]
    manifest = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs},
        "eligible_probes_per_actor_per_window": PROBES,
        "cutoff": CUTOFF,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary:
        archive = Path(temporary) / "results"
        archive.mkdir()
        (archive / "config.json").write_bytes(config_path.read_bytes())
        (archive / "protocol.md").write_bytes(protocol.read_bytes())
        (archive / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        records = validate_probes(seeds["validation"], config["validation_populations"])
        write_csv(archive / "scripted.csv",
                  ("condition", "count", "populations", "rate", "low", "high", "passed"), records)
        passed = all(row[-1] for row in records)
        lines = [
            "# Experiment 002F — Learned reciprocity feasibility pilot", "",
            f"Scripted probe validation {'passed' if passed else 'failed'}.", "",
            "The probe budget is 1,664 eligible matched contexts and 6,656 decisions per population per arm.", "",
            "| Scripted condition | Count | Rate (95% Wilson interval) | Gate |",
            "|---|---:|---:|---|",
        ]
        for condition, count, size, rate, low, high, gate in records:
            lines.append(f"| {condition} | {count}/{size} | {rate:.1%} [{low:.1%}, {high:.1%}] | "
                         f"{'pass' if gate else 'fail'} |")
        if passed:
            rng = np.random.default_rng(seeds["learning"])
            routes = familiar_routes(rng, config["paired_populations"])
            policies = learn(routes, rng, config["blocks_per_layout"], config["rounds_per_block"])
            plans = make_probes(np.random.default_rng(seeds["probes"]), routes)
            pooled, windows, rates = measure(plans, policies)
            np.savez_compressed(archive / "policies.npz", familiar_routes=routes, policies=policies,
                                pooled_scores=pooled, window_scores=windows, policy_rates=rates)
            lines.extend(describe_pilot(pooled, windows, rates, seeds["bootstrap"], config["bootstrap_resamples"]))
        else:
            lines.extend(["", "The pilot closed at scripted validation."])
        (archive / "report.md").write_text("\n".join(lines) + "\n")
        archive.rename(output)
    return passed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(0 if run(args.config, args.out) else 2)
