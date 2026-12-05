"""Simulation and persistence measurement for the two-component task."""

import math
from collections.abc import Sequence

import numpy as np

ORIENTATIONS = ("AB", "BA")
ARMS = ("joint_production", "control")
SCRIPTED_CONDITIONS = (
    "fixed_ab", "fixed_ba", "noisy_ab", "noisy_ba", "alternating", "independent_fair",
)


def score_pairs(actions: np.ndarray, windows: Sequence[Sequence[int]], cutoff: float) -> list[dict]:
    """Score each pair's actions, encoded as A=0 and B=1."""
    observations = [actions[:, first - 1:last] for first, last in windows]
    a_counts = np.stack([(window == 0).sum(axis=1) for window in observations], axis=1)
    lengths = np.array([window.shape[1] for window in observations])[None, :, None]
    a_frequencies = a_counts / lengths
    different = np.stack([
        (window[:, :, 0] != window[:, :, 1]).mean(axis=1) for window in observations
    ], axis=1)
    b_frequencies = (lengths - a_counts) / lengths
    ab = np.minimum(a_frequencies[:, :, 0], b_frequencies[:, :, 1]).min(axis=1)
    ba = np.minimum(b_frequencies[:, :, 0], a_frequencies[:, :, 1]).min(axis=1)
    rows = []
    for index, (ab_score, ba_score) in enumerate(zip(ab, ba)):
        persistence = float(max(ab_score, ba_score))
        orientation = None
        if persistence >= cutoff:
            orientation = ORIENTATIONS[int(ba_score > ab_score)]
        rows.append({
            "orientation": orientation,
            "persistence": persistence,
            "a_frequencies": a_frequencies[index].tolist(),
            "joint_production": different[index].tolist(),
        })
    return rows


def action_uniforms(seeds: Sequence[int], rounds: int) -> np.ndarray:
    return np.stack([
        np.random.Generator(np.random.PCG64(seed)).random((rounds, 2)) for seed in seeds
    ])


def learner_actions(
    uniforms: np.ndarray, learner: dict, different_payoff: float, same_payoff: float,
) -> np.ndarray:
    """Learn from fresh values and return the action histories."""
    actions, _ = learn_pairs(uniforms, learner, different_payoff, same_payoff)
    return actions


def learn_pairs(
    uniforms: np.ndarray,
    learner: dict,
    different_payoff: float,
    same_payoff: float,
    initial_values: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Return actions and terminal values for each pair's two agents."""
    pairs = uniforms.shape[0]
    if initial_values is None:
        values = np.full((pairs, 2, 2), learner["initial_action_value"], dtype=float)
    else:
        values = np.array(initial_values, dtype=float, copy=True)
        if values.shape != (pairs, 2, 2):
            raise ValueError("Initial values must contain two actions for each agent in each pair")
    actions = np.empty(uniforms.shape, dtype=np.uint8)
    pair_index = np.arange(pairs)[:, None]
    agent_index = np.arange(2)
    temperature = learner["softmax_temperature"]
    learning_rate = learner["learning_rate"]
    for round_index in range(uniforms.shape[1]):
        log_odds = (values[:, :, 0] - values[:, :, 1]) / temperature
        probability_a = np.exp(-np.logaddexp(0, -log_odds))
        chosen = (uniforms[:, round_index] >= probability_a).astype(np.uint8)
        actions[:, round_index] = chosen
        payoff = np.where(chosen[:, 0] != chosen[:, 1], different_payoff, same_payoff)
        old = values[pair_index, agent_index, chosen]
        values[pair_index, agent_index, chosen] = old + learning_rate * (payoff[:, None] - old)
    return actions, values


def scripted_actions(condition: str, seeds: Sequence[int], rounds: int, accuracy: float) -> np.ndarray:
    if condition.startswith("fixed_"):
        assignment = [0, 1] if condition.endswith("_ab") else [1, 0]
        return np.broadcast_to(assignment, (len(seeds), rounds, 2))
    if condition == "alternating":
        phase = action_uniforms(seeds, 1)[:, 0, 0] >= 0.5
        first_agent = (phase[:, None] + np.arange(rounds)) % 2
        return np.stack([first_agent, 1 - first_agent], axis=2)
    draws = action_uniforms(seeds, rounds)
    if condition == "independent_fair":
        return draws >= 0.5
    if condition in ("noisy_ab", "noisy_ba"):
        assignment = [0, 1] if condition.endswith("_ab") else [1, 0]
        return np.where(draws < accuracy, assignment, np.subtract(1, assignment))
    raise ValueError(f"Unknown scripted condition: {condition}")


def clopper_pearson(successes: int, trials: int, confidence: float) -> tuple[float, float]:
    """Invert the two binomial tails using symmetry for the upper limit."""
    if trials < 1 or not 0 <= successes <= trials or not 0 < confidence < 1:
        raise ValueError("Invalid binomial count or confidence level")
    tail_probability = (1 - confidence) / 2
    log_factorials = [math.lgamma(index + 1) for index in range(trials + 1)]
    log_combinations = [
        log_factorials[-1] - log_factorials[k] - log_factorials[trials - k]
        for k in range(trials + 1)
    ]

    def lower_limit(count):
        if count == 0:
            return 0.0
        lo, hi = 0.0, 1.0
        for _ in range(52):
            probability = (lo + hi) / 2
            log_p, log_q = math.log(probability), math.log1p(-probability)
            tail = math.fsum(
                math.exp(log_combinations[k] + k * log_p + (trials - k) * log_q)
                for k in range(count, trials + 1)
            )
            if tail < tail_probability:
                lo = probability
            else:
                hi = probability
        return (lo + hi) / 2

    return lower_limit(successes), 1 - lower_limit(trials - successes)


def paired_interval(joint_only: int, control_only: int, trials: int, confidence: float) -> tuple[float, float]:
    joint_low, joint_high = clopper_pearson(joint_only, trials, confidence)
    control_low, control_high = clopper_pearson(control_only, trials, confidence)
    return joint_low - control_high, joint_high - control_low
