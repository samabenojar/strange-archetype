"""Plant labelled motion on the frozen lattice detector's observation supports."""

from dataclasses import dataclass
from itertools import product

import numpy as np

from archetypal_dynamics import lattice_bispectrum as assay
from archetypal_dynamics import lattice_endpoint_windows as pilot
from archetypal_dynamics import lattice_gap_absence as frozen
from archetypal_dynamics import lattice_support as support

GAP = slice(frozen.GAP_START, frozen.GAP_END)
EARLY = slice(0, GAP.start)
LATE = slice(GAP.stop, GAP.stop + frozen.ENDPOINT)
FRAME_COUNT = LATE.stop
WINDOWS = (EARLY, GAP, LATE)
RADIANS_PER_SITE = 2 * np.pi / support.SIDE
SPEEDS = {"slow": (0.010, 0.025), "moderate": (0.035, 0.065), "fast": (0.20, 0.36)}
GEOMETRY_REPLACEMENT = {
    "axial": "diagonal", "diagonal": "axial", "two_dimensional": "diagonal",
}


@dataclass(frozen=True)
class Case:
    path: str
    motion: str
    speed: str = "zero"

    @property
    def name(self):
        return f"{self.path}/{self.motion}/{self.speed}"

    @property
    def primary(self):
        return self.path not in ("wavelength", "short_persistent")

    @property
    def genuine_gap(self):
        return self.path not in ("persistent", "short_persistent")

    @property
    def same_identity(self):
        return self.path in ("persistent", "short_persistent", "return")


CASES = (
    *(Case(path, "stationary") for path in (
        "persistent", "return", "phase90", "phase180", "orientation", "wavelength",
        "short_persistent",
    )),
    *(Case(path, "translation", speed) for path, speed in product(
        ("persistent", "return", "phase90"), SPEEDS,
    )),
    *(Case(path, "translation", "moderate") for path in ("orientation", "wavelength")),
    *(Case("persistent", "phase_drift", speed) for speed in SPEEDS),
    Case("persistent", "gap_only", "moderate"),
    Case("return", "gap_only", "moderate"),
)


@dataclass(frozen=True)
class Epoch:
    modes: np.ndarray
    phases: np.ndarray
    amplitudes: np.ndarray
    offsets: np.ndarray
    reference_phases: np.ndarray


@dataclass(frozen=True)
class Trajectory:
    case: Case
    epochs: tuple[Epoch, Epoch, Epoch]
    speed: float
    direction: str
    velocity: np.ndarray
    geometry: str
    late_geometry: str


def short_wavelength(law):
    modes = tuple(tuple(3 * k // 2 for k in mode) for mode in law.modes[:3])
    # The nuisance mode is outside the identity contrasts. Preserve it.
    if len(law.modes) == 4:
        modes += law.modes[3:]
    return assay.Law(modes, law.amplitudes, law.phases, law.velocity)


def plant(case, geometry, rng):
    early_law = pilot.field_law(geometry, "A", True)
    late_geometry = GEOMETRY_REPLACEMENT[geometry] if case.path == "orientation" else geometry
    late_label = {"phase90": "B", "phase180": "C"}.get(case.path, "A")
    late_law = pilot.field_law(late_geometry, late_label, True)
    if case.path in ("wavelength", "short_persistent"):
        late_law = short_wavelength(late_law)
    if case.path == "short_persistent":
        early_law = late_law

    symmetry = assay.SYMMETRIES[rng.integers(len(assay.SYMMETRIES))]
    origin = rng.uniform(0, support.SIDE, size=2)
    speed = rng.uniform(*SPEEDS[case.speed]) if case.speed in SPEEDS else 0.0
    fundamental = assay.transform(np.asarray(early_law.modes[0]), symmetry)
    angle = np.arctan2(fundamental[1], fundamental[0])
    direction = "stationary"
    velocity = np.zeros(2)
    phase_signs = np.zeros(2)
    if case.motion == "phase_drift":
        phase_signs = rng.choice((-1, 1), size=2)
        direction = "positive_phase" if phase_signs[0] > 0 else "negative_phase"
    elif speed:
        direction, offset = (
            ("parallel", 0), ("oblique", np.pi / 4), ("transverse", np.pi / 2),
        )[rng.integers(3)]
        angle += rng.choice((-1, 1)) * offset + rng.choice((0, np.pi))
        velocity = speed * np.array([np.cos(angle), np.sin(angle)])

    time = np.arange(FRAME_COUNT)
    motion_time = np.clip(time - GAP.start, 0, GAP.stop - GAP.start - 1) if (
        case.motion == "gap_only"
    ) else time
    offsets = motion_time[:, None] * velocity
    laws = (early_law, None if case.genuine_gap else early_law, late_law)
    epochs = []
    for law, window in zip(laws, WINDOWS, strict=True):
        # Uniform intensity in the scheduled gap. Keep the latent origin and clock.
        modes = assay.transform(np.asarray(law.modes if law else ((2, 0),)), symmetry)
        modes = RADIANS_PER_SITE * modes
        phases = np.asarray(law.phases if law else (0.0,)) - origin @ modes.T
        reference = np.broadcast_to(phases, (window.stop - window.start, len(phases))).copy()
        if case.motion == "phase_drift":
            fundamentals = 2 if geometry == "two_dimensional" else 1
            rates = speed * np.linalg.norm(modes[:fundamentals], axis=1) * phase_signs[:fundamentals]
            reference[:, :fundamentals] += time[window, None] * rates
        epochs.append(Epoch(
            modes, reference - offsets[window] @ modes.T,
            np.asarray(law.amplitudes if law else (0.0,)), offsets[window], reference,
        ))
    return Trajectory(case, tuple(epochs), speed, direction, velocity, geometry, late_geometry)


def lattice_trace(epoch, scenario, rng):
    count = support.COUNT
    retention = support.RETENTION["lattice"]
    frames = len(epoch.phases)
    spatial_phase = support.SITES @ epoch.modes.T
    if scenario == "renewal":
        lookup = np.cumsum(np.r_[False, rng.random(frames - 1) >= retention])
        refresh = np.flatnonzero(np.r_[True, np.diff(lookup) > 0])
        density = 1 + np.cos(spatial_phase + epoch.phases[refresh, None, :]) @ epoch.amplitudes
        probabilities = count * density / len(support.SITES)
        return assay.lattice_points(support.SITES, probabilities, count, rng)[lookup]

    density = 1 + np.cos(spatial_phase + epoch.phases[:, None, :]) @ epoch.amplitudes
    cumulative = np.cumsum(density, axis=1) / density.sum(axis=1, keepdims=True)
    cumulative[:, -1] = 1
    points = np.empty((frames, count, 2))
    ids = support.previous.lattice_refresh(cumulative[0], [], count, rng)
    points[0] = support.SITES[ids]
    for time, update in enumerate(rng.random((frames - 1, count)) >= retention, start=1):
        ids[update] = support.previous.lattice_refresh(
            cumulative[time], ids[~update], int(update.sum()), rng,
        )
        points[time] = support.SITES[ids]
    return points


def mover_trace(epoch, scenario, rng):
    count, side = support.COUNT, support.SIDE
    retention = support.RETENTION["movers"]
    phases = epoch.reference_phases
    frames = len(phases)
    if scenario == "renewal":
        lookup = np.cumsum(np.r_[False, rng.random(frames - 1) >= retention])
        refresh = np.flatnonzero(np.r_[True, np.diff(lookup) > 0])
        draws = assay.continuous_points(
            epoch.modes, phases[refresh], epoch.amplitudes, side, count, rng,
        )
        return (draws[lookup] + epoch.offsets[:, None]) % side

    points = assay.continuous_points(epoch.modes, phases, epoch.amplitudes, side, count, rng)
    delta = rng.normal(0, 0.5, (frames - 1, count, 2))
    uniform = rng.random((frames - 1, count))
    retained = rng.random((frames - 1, count)) < retention
    for time, keep in enumerate(retained, start=1):
        previous = points[time - 1, keep]
        moved = (previous + delta[time - 1, keep]) % side
        density = 1 + np.cos(previous @ epoch.modes.T + phases[time]) @ epoch.amplitudes
        moved_density = 1 + np.cos(moved @ epoch.modes.T + phases[time]) @ epoch.amplitudes
        accept = uniform[time - 1, keep] * density < moved_density
        points[time, keep] = np.where(accept[:, None], moved, previous)
    return (points + epoch.offsets[:, None]) % side


def observe(trajectory, support_name, scenario, seed):
    renderer = lattice_trace if support_name == "lattice" else mover_trace
    if trajectory.case.genuine_gap:
        return np.concatenate([
            renderer(epoch, scenario, np.random.default_rng(stream))
            for epoch, stream in zip(trajectory.epochs, seed.spawn(3), strict=True)
        ])
    early, _, _ = trajectory.epochs
    epoch = Epoch(
        early.modes,
        np.concatenate([epoch.phases for epoch in trajectory.epochs]),
        early.amplitudes,
        np.concatenate([epoch.offsets for epoch in trajectory.epochs]),
        np.concatenate([epoch.reference_phases for epoch in trajectory.epochs]),
    )
    return renderer(epoch, scenario, np.random.default_rng(seed))
