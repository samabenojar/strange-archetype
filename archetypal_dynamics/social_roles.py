"""Scripted encounters and a blinded, within-actor interaction detector."""
from dataclasses import dataclass

import numpy as np

NEGATIVES = ("random", "habitual", "bottleneck", "personal", "novice")
POSITIVES = ("helper", "switching_helper")
CONDITIONS = NEGATIVES + POSITIVES


def solo_history(window, actor, route):
    """Prior solo successes on the current layout's routes, before encounters."""
    familiar = (actor % 2) ^ window
    return np.where(route == familiar, 3, 0)


def replay(distance, traffic, detour, own_shortcut, opened):
    """Same travel conditions and horizon in both branches. Opening takes one turn."""
    peer_time = distance + traffic + (0 if opened else detour)
    actor_time = distance + traffic + (1 if opened else 0) + (0 if opened else own_shortcut)
    return peer_time <= 5, actor_time


@dataclass
class Encounters:
    # Axes: independent layout window, actor, actor experience, peer experience,
    # matched encounter. Experience axes both use novice=0, experienced=1.
    opened: np.ndarray
    effective: np.ndarray
    peers: np.ndarray
    present: np.ndarray


def generate(seed, condition):
    if condition not in CONDITIONS:
        raise ValueError("unknown condition")
    rng = np.random.default_rng(seed)
    focal = rng.integers(8)
    shape = (2, 8, 2, 2, 32)
    w, a, experienced, peer_experienced, _ = np.indices(shape)
    route = (a % 2) ^ w ^ (1 - experienced)
    peer_parity = route ^ w ^ (1 - peer_experienced)
    # Sample uniformly among eligible peers other than the actor.
    peer_options = np.arange(8)
    eligible = (peer_options % 2 == peer_parity[..., None]) & (peer_options != a[..., None])
    peer = np.argmax(np.where(eligible, rng.random((*shape, 8)), -1), axis=-1)
    experienced = solo_history(w, a, route) >= 3
    novice = solo_history(w, peer, route) == 0
    # Paired routes have identical travel conditions at each matched index.
    strata = (2, 8, 1, 1, 32)
    distance = rng.integers(2, 5, strata)
    traffic = rng.integers(0, 2, strata)
    detour = rng.integers(1, 6, strata)
    own_shortcut = rng.choice([0, 0, 0, 3], size=strata)
    open_success, open_time = replay(distance, traffic, detour, own_shortcut, True)
    closed_success, closed_time = replay(distance, traffic, detour, own_shortcut, False)
    effective = open_success & ~closed_success & (open_time > closed_time)
    target = (a == focal) & experienced & novice & effective
    probabilities = np.full(shape, .2)
    if condition in POSITIVES:
        probabilities[target] = .4
        if condition == "switching_helper":
            probabilities[target] = .8  # easier positive, also changes route
    elif condition == "habitual":
        probabilities += (a == focal) * .2 * target.mean(axis=(2, 3, 4), keepdims=True)
    elif condition == "bottleneck":
        probabilities += .6 * (a == focal) * (traffic == 1) * experienced
    elif condition == "personal":
        probabilities += .6 * (open_time < closed_time)
    elif condition == "novice":
        probabilities += .4 * novice
    opened = rng.random(shape) < probabilities
    truth = [int(focal)] if condition in POSITIVES else []
    return Encounters(opened, np.broadcast_to(effective, shape), peer,
                      np.ones(shape, dtype=bool)), truth


def scores(events):
    """One score per actor. None marks a population with incomplete matching."""
    if events.present.shape != (2, 8, 2, 2, 32) or not events.present.all():
        return None
    rates = events.opened.mean(axis=-1)
    preference = rates[..., 0] - rates[..., 1]
    interaction = preference[:, :, 1] - preference[:, :, 0]
    help_mask = (events.opened & events.effective)[:, :, 1, 0]
    helped = events.peers[:, :, 1, 0]
    for window, actor in np.ndindex(interaction.shape):
        if np.unique(helped[window, actor, help_mask[window, actor]]).size < 2:
            interaction[window, actor] = -np.inf
    return interaction.min(axis=0)
