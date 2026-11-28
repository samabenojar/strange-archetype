"""Stationary and perturbed sampling on labelled Fourier density fields."""

from functools import lru_cache

import numpy as np

from . import lattice_bispectrum as bispectrum


class Density:
    def __init__(self, law, side):
        self.side = side
        self.modes = (2 * np.pi / side) * np.asarray(law.modes)
        self.phases = np.asarray(law.phases)
        self.amplitudes = np.asarray(law.amplitudes)

    def weights(self, points):
        return 1 + np.cos(points @ self.modes.T + self.phases) @ self.amplitudes

    def sample(self, count, records, rng):
        phases = np.broadcast_to(self.phases, (records, len(self.phases)))
        return bispectrum.continuous_points(self.modes, phases, self.amplitudes, self.side, count, rng)


def lattice_sites(side):
    return np.indices((side, side)).reshape(2, -1).T


def lattice_sample(weights, count, records, rng):
    """Draw IID product-weight subsets by conditioning Bernoulli occupancy."""
    odds = count / (len(weights) - count) * weights
    probabilities = odds / (1 + odds)
    selected = np.empty((records, count), dtype=int)
    filled = 0
    while filled < records:
        batch = min(2048, 4 * (records - filled) + 64)
        present = rng.random((batch, len(weights))) < probabilities
        accepted = present[present.sum(axis=1) == count][:records - filled]
        selected[filled:filled + len(accepted)] = np.nonzero(accepted)[1].reshape(-1, count)
        filled += len(accepted)
    return selected


def local_partners(side):
    sites = lattice_sites(side)
    for axis in range(2):
        for parity in range(2):
            peers = sites.copy()
            peers[:, axis] = (peers[:, axis] + 1 - 2 * ((peers[:, axis] + parity) % 2)) % side
            yield peers @ [side, 1]


@lru_cache(maxsize=8)
def global_partners(side, duration):
    rng = np.random.default_rng(7351501)
    partners = np.empty((duration, side**2), dtype=int)
    for peers in partners:
        pairs = rng.permutation(side**2).reshape(-1, 2)
        peers[pairs[:, 0]] = pairs[:, 1]
        peers[pairs[:, 1]] = pairs[:, 0]
    return partners


def move_lattice(indices, partners, weights, attempt, occupancy, rows, rng):
    destination = partners[indices]
    chance = attempt * np.minimum(1, weights[destination] / weights[indices])
    occupancy[rows, indices] = True
    accepted = ~occupancy[rows, destination] & (rng.random(indices.shape) < chance)
    occupancy[rows, indices] = False
    indices[accepted] = destination[accepted]
    return accepted


def lattice_steps(target, initial, count, records, duration, motion, turnover, rng, *, schedule=None):
    side = target.side
    sites = lattice_sites(side)
    weights = target.weights(sites)
    current = lattice_sample(initial.weights(sites), count, records, rng)
    local = tuple(local_partners(side))
    global_schedule = global_partners(side, duration) if turnover else None
    rows = np.arange(records)[:, None]
    occupancy = np.zeros((records, len(sites)), dtype=bool)
    moved = np.zeros_like(current, dtype=bool)
    for time in range(duration):
        yield current, moved, sites
        if schedule and time in schedule:
            weights = schedule[time].weights(sites)
        if motion:
            moved = move_lattice(current, local[time % 4], weights, 1, occupancy, rows, rng)
        if turnover:
            renewed = move_lattice(current, global_schedule[time], weights, turnover, occupancy, rows, rng)
            moved = moved | renewed if motion else renewed


def continuous_steps(target, initial, count, records, duration, motion, turnover, rng, *, schedule=None):
    current = initial.sample(count, records, rng)
    weights = target.weights(current)
    for time in range(duration):
        yield current, None, None
        if schedule and time in schedule:
            target = schedule[time]
            weights = target.weights(current)
        if motion:
            proposed = (current + rng.normal(0, motion, current.shape)) % target.side
            proposed_weights = target.weights(proposed)
            accept = rng.random(weights.shape) < (proposed_weights / weights)
            np.copyto(current, proposed, where=accept[..., None])
            np.copyto(weights, proposed_weights, where=accept)
        if turnover:
            selected = rng.random(weights.shape) < turnover
            proposal = rng.uniform(0, target.side, (selected.sum(), 2))
            next_weights = target.weights(proposal)
            accepted = rng.random(len(proposal)) < (next_weights / weights[selected])
            selected[selected] = accepted
            current[selected] = proposal[accepted]
            weights[selected] = next_weights[accepted]


def observe(law, initial_law, support, times, records, config, rng, *, motion, turnover, legacy_subset=None,
            track_changes=False, schedule=None):
    target = Density(law, config["side"])
    initial = Density(initial_law, config["side"])
    count = config["count"]
    duration = times[-1] + 1
    steps = lattice_steps if support == "lattice" else continuous_steps
    density_schedule = {time: Density(field, target.side) for time, field in (schedule or {}).items()}
    states = steps(target, initial, count, records, duration,
                   config["motion_step"] if motion else 0, config["turnover_attempt"] if turnover else 0,
                   rng=rng, schedule=density_schedule)
    wanted = set(times)
    sampled, legacy, fractions = [], [], []
    past = None
    for time, (points, moved, sites) in enumerate(states):
        if track_changes and time:
            changed = moved if sites is not None else np.any(points != past, axis=-1)
            fractions.append(float(np.mean(changed)))
        if track_changes and sites is None:
            past = points.copy()
        if time in wanted:
            coords = points if sites is None else sites[points]
            scores = bispectrum.frame_profiles(coords, target.side)
            sampled.append(scores)
            if legacy_subset is not None and time < 256:
                legacy.append(scores[legacy_subset])
        elif legacy_subset is not None and time < 256:
            coords = points[legacy_subset]
            if sites is not None:
                coords = sites[coords]
            legacy.append(bispectrum.frame_profiles(coords, target.side))
    return np.stack(sampled, axis=1), np.asarray(legacy), fractions
