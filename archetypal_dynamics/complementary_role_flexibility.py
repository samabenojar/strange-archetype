"""Study a focal learner with a scripted partner and changing demand."""

from dataclasses import dataclass

import numpy as np


HISTORIES = ("slow", "fast", "shuffled")
ENDPOINTS = ("matched", "natural")
CHALLENGES = ("reversal", "unchanged")


def random_stream(seed, block, purpose):
    return np.random.default_rng(np.random.SeedSequence([seed, block, purpose]))


def regime_lengths(budget, count, jitter, rng):
    base, extra = divmod(budget, count)
    lengths = np.full(count, base)
    lengths[:extra] += 1
    offsets = rng.integers(jitter + 1, size=count // 2)
    offsets = np.concatenate((offsets, -offsets, np.zeros(count % 2, dtype=int)))
    result = rng.permutation(lengths) + rng.permutation(offsets)
    if np.any(result <= 0):
        raise ValueError("Jitter produced an empty regime")
    return result


def favored_schedule(rounds, nominal, terminal, matched_length, rng):
    """Return favored focal actions, with exactly equal exposure to A and B."""
    half = rounds // 2
    if nominal is None:
        # Fix the endpoint and, for a matched endpoint, its transition into the tail.
        suffix = ([1 - terminal] + [terminal] * matched_length
                  if matched_length else [terminal])
        prefix = np.repeat([0, 1], [half - suffix.count(0), half - suffix.count(1)])
        return np.concatenate((rng.permutation(prefix), suffix)).astype(np.uint8)

    count = half // nominal
    if rounds % 2 or half % nominal or count < 2:
        raise ValueError("Nominal length must divide each role budget into at least two regimes")
    opposite = regime_lengths(half, count, nominal // 3, rng)
    if matched_length:
        final_role = regime_lengths(half - matched_length, count - 1, nominal // 3, rng)
        final_role = np.append(final_role, matched_length)
    else:
        final_role = regime_lengths(half, count, nominal // 3, rng)
    lengths = np.column_stack((opposite, final_role)).ravel()
    return np.repeat(np.tile([1 - terminal, terminal], count), lengths).astype(np.uint8)


def partner_actions(favored, uniforms, reliability):
    return np.where(uniforms < reliability, 1 - favored, favored).astype(np.uint8)


@dataclass
class Trajectory:
    choices: np.ndarray
    production: np.ndarray
    values: np.ndarray
    value_path: np.ndarray | None


def play(partner, uniforms, learner, payoffs, initial=None, *, update=True, trace=False):
    """Apply the original softmax and chosen-action update to scripted actions."""
    if partner.shape != uniforms.shape:
        raise ValueError("Partner actions and choice draws must have the same shape")
    blocks, rounds = partner.shape
    if initial is None:
        values = np.full((blocks, 2), learner["initial_action_value"], dtype=float)
    else:
        values = np.array(initial, dtype=float, copy=True)
        if values.shape != (blocks, 2):
            raise ValueError("Expected two initial values per block")
    choices = np.empty_like(partner)
    production = np.empty(partner.shape, dtype=bool)
    value_path = np.empty((blocks, rounds, 2)) if trace else None
    slots = np.arange(blocks)
    for time in range(rounds):
        log_odds = (values[:, 0] - values[:, 1]) / learner["softmax_temperature"]
        probability_a = np.exp(-np.logaddexp(0, -log_odds))
        chosen = (uniforms[:, time] >= probability_a).astype(np.uint8)
        produced = chosen != partner[:, time]
        choices[:, time] = chosen
        production[:, time] = produced
        if update:
            reward = np.where(produced, payoffs[0], payoffs[1])
            old = values[slots, chosen]
            values[slots, chosen] = old + learner["learning_rate"] * (reward - old)
        if trace:
            value_path[:, time] = values
    return Trajectory(choices, production, values, value_path)


def same_trajectory(left, right):
    return all(np.array_equal(getattr(left, field), getattr(right, field))
               for field in ("choices", "production", "values", "value_path"))


def simulate(candidate, stage, config, original):
    slow, fast, final_length = candidate
    blocks = stage["blocks"]
    seed = stage["seed"]
    training = config["training_rounds"]
    follow_up = config["challenge_rounds"]
    terminal = (np.arange(blocks) % 2).astype(np.uint8)
    if blocks % 2:
        raise ValueError("Both final favored roles need the same number of blocks")
    learner = original["learner"]
    reward = original["task"]["gross_reward_per_agent"]["joint_production"]
    cost = original["task"]["cost_per_action"]
    payoffs = (reward["different_actions"] - cost, reward["same_action"] - cost)
    draws = [
        np.stack([random_stream(seed, block, purpose).random(length) for block in range(blocks)])
        for purpose, length in enumerate((training, training, follow_up, follow_up))
    ]
    reliability = config["partner_reliability"]
    challenges = {}
    for name, role in zip(CHALLENGES, (1 - terminal, terminal), strict=True):
        favored = np.broadcast_to(role[:, None], (blocks, follow_up))
        challenges[name] = (role, partner_actions(favored, draws[3], reliability))

    endpoints = {endpoint: {} for endpoint in ENDPOINTS}
    for history_index, (history, nominal) in enumerate(zip(HISTORIES, (slow, fast, None), strict=True)):
        schedules = {endpoint: [] for endpoint in ENDPOINTS}
        for block, final in enumerate(terminal.tolist()):
            rng = random_stream(seed, block, 10 + history_index)
            for endpoint, length in zip(ENDPOINTS, (final_length, 0), strict=True):
                schedules[endpoint].append(favored_schedule(training, nominal, final, length, rng))
        for endpoint, rows in schedules.items():
            favored = np.stack(rows)
            partner = partner_actions(favored, draws[1], reliability)
            trained = play(partner, draws[0], learner, payoffs)
            upcoming = {}
            for name, (_, actions) in challenges.items():
                actual = play(actions, draws[2], learner, payoffs, trained.values, trace=True)
                replay = play(actions, draws[2], learner, payoffs, trained.values, trace=True)
                if not same_trajectory(actual, replay):
                    raise RuntimeError(f"Exact state replay failed for {endpoint}/{history}/{name}")
                fixed = play(actions, draws[2], learner, payoffs, trained.values, update=False)
                upcoming[name] = (actual, fixed)
            endpoints[endpoint][history] = (favored, partner, trained, upcoming)

    for endpoint, histories in endpoints.items():
        for name, (_, partner) in challenges.items():
            for resident, source in (("slow", "fast"), ("fast", "slow")):
                # The resident supplies no policy inputs, only a place for the source vector.
                source_start = histories[source][2].values
                transplant = play(partner, draws[2], learner, payoffs, source_start, trace=True)
                if not same_trajectory(transplant, histories[source][3][name][0]):
                    raise RuntimeError(f"Value transplant failed for {endpoint}/{resident}/{name}")

    return terminal, challenges, endpoints
