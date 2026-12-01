"""Nominal 48-square pilot simulators in common physical units."""

import numpy as np


QUIESCENT, ACTIVE, REFRACTORY = range(3)


def lattice_observations(side, population, duration, rates, rng):
    """Yield active site identities and coordinates at integer times."""
    size = side**2
    sites = np.indices((side, side)).reshape(2, -1).T
    neighbors = np.stack([
        ((sites + step) % side) @ [side, 1]
        for step in ((1, 0), (-1, 0), (0, 1), (0, -1))
    ], axis=1).tolist()
    state = bytearray(size)
    for site in rng.choice(size, population, replace=False):
        state[site] = ACTIVE

    spontaneous = rates["spontaneous"]
    excitation = rates["excitation"] / 4
    active_exit = rates["active_exit"]
    recovery = rates["recovery"]
    bound = max(spontaneous + 4 * excitation, active_exit, recovery)
    for frame in range(duration):
        identities = np.flatnonzero(np.frombuffer(state, dtype=np.uint8) == ACTIVE)
        yield identities, sites[identities]
        if frame == duration - 1:
            break
        # Conditional on the Poisson count, ordered site/mark pairs are IID.
        proposals = rng.poisson(size * bound)
        draw_sites = rng.integers(size, size=proposals).tolist()
        marks = rng.uniform(0, bound, proposals).tolist()
        for site, mark in zip(draw_sites, marks, strict=True):
            current = state[site]
            if current == QUIESCENT:
                if mark >= spontaneous + 4 * excitation:
                    continue
                a, b, c, d = neighbors[site]
                active = (
                    (state[a] == ACTIVE) + (state[b] == ACTIVE)
                    + (state[c] == ACTIVE) + (state[d] == ACTIVE)
                )
                if mark < spontaneous + excitation * active:
                    state[site] = ACTIVE
            elif current == ACTIVE:
                if mark < active_exit:
                    state[site] = REFRACTORY
            elif mark < recovery:
                state[site] = QUIESCENT


class PeriodicCrowding:
    """Radius counts from the periodic cell and its eight neighboring cells."""

    def __init__(self, side, radius):
        self.side = side
        self.radius = radius
        self.cells = int(side / radius)
        if self.cells < 3:
            raise ValueError("Use at least three cells per periodic axis")
        axes = np.indices((self.cells, self.cells)).reshape(2, -1).T
        offsets = np.indices((3, 3)).reshape(2, -1).T - 1
        self.neighborhood = ((axes[:, None] + offsets) % self.cells) @ [self.cells, 1]

    def counts(self, points):
        cell_width = self.side / self.cells
        cell = (points / cell_width).astype(int) @ [self.cells, 1]
        order = np.argsort(cell)
        sizes = np.bincount(cell, minlength=self.cells**2)
        stops = np.cumsum(sizes)
        starts = stops - sizes
        target = self.neighborhood[cell].ravel()
        lengths = sizes[target]
        offsets = np.cumsum(lengths) - lengths
        owners = np.repeat(np.arange(len(points)), lengths.reshape(-1, 9).sum(axis=1))
        joins = np.repeat(starts[target] - offsets, lengths) + np.arange(len(owners))
        delta = points[owners] - points[order[joins]]
        delta -= self.side * np.rint(delta / self.side)
        nearby = (delta**2).sum(axis=1) <= self.radius**2
        return np.bincount(owners[nearby], minlength=len(points)) - 1


def mover_observations(side, population, duration, settings, rng, *, refine=False):
    """Yield mover positions and instantaneous mean speed at integer times."""
    dt = settings["dt"] / (2 if refine else 1)
    steps = round(1 / dt)
    if not np.isclose(steps * dt, 1):
        raise ValueError("The time step must divide the observation interval")
    crowding = PeriodicCrowding(side, settings["sensing_radius"])
    points = rng.uniform(0, side, (population, 2))
    headings = rng.uniform(0, 2 * np.pi, population)
    counts = crowding.counts(points)
    memory = counts.astype(float)
    adaptation = -np.expm1(-dt / settings["adaptation_time"])
    minimum = settings["min_speed"]
    speed_range = settings["max_speed"] - minimum
    half_speed = settings["crowding_half_speed"]
    fine_steps = steps if refine else 2 * steps
    fine_scale = np.sqrt(2 * settings["rotation_diffusion"] / fine_steps)

    for frame in range(duration):
        speed = minimum + speed_range / (1 + (memory / half_speed)**3)
        yield points, float(speed.mean())
        if frame == duration - 1:
            break
        noise = rng.normal(0, fine_scale, (fine_steps, population))
        if not refine:
            noise = noise.reshape(steps, 2, population).sum(axis=1)
        for angular_step in noise:
            speed = minimum + speed_range / (1 + (memory / half_speed)**3)
            direction = np.stack((np.cos(headings), np.sin(headings)), axis=1)
            points = (points + dt * speed[:, None] * direction) % side
            headings = (headings + angular_step) % (2 * np.pi)
            memory += adaptation * (counts - memory)
            counts = crowding.counts(points)
