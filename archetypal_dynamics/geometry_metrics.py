"""Radial reference, return, rotation and perturbation metrics for experiment 001D.

Modal coordinates z = p(g)(x, h) come from ``geometry_math.to_modal``; real states come
from ``geometry_math.from_modal``. Nothing here decides support: the runner applies the
frozen gates. Functions raise ``ValueError`` on malformed or non-finite inputs so that
invalid data cannot be scored as a finite result.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from typing import Any

import numpy as np

from archetypal_dynamics.geometry_math import from_modal, to_modal

__all__ = ["RadialReference", "return_curve", "rotation", "perturbations"]

TWO_PI = 2.0 * math.pi


def _wrap(angles: np.ndarray) -> np.ndarray:
    """Map angles to [-pi, pi)."""
    return np.mod(angles + math.pi, TWO_PI) - math.pi


def _finite_or_none(value: float) -> float | None:
    value = float(value)
    return value if math.isfinite(value) else None


class RadialReference:
    """Modal radius as a periodic, piecewise-linear function of phase.

    Built from complex modal samples (reference block 1). Samples are sorted by wrapped
    phase, exactly duplicate phases are averaged, and radii are interpolated linearly with
    periodic extension. ``mean_radius`` is the mean of |z| over the raw samples.
    """

    def __init__(self, z: np.ndarray) -> None:
        samples = np.asarray(z, dtype=np.complex128)
        if samples.ndim != 1 or samples.size == 0:
            raise ValueError("reference samples must be a non-empty one-dimensional array")
        if not np.all(np.isfinite(samples)):
            raise ValueError("reference samples must be finite")
        radii = np.abs(samples)
        mean_radius = float(np.mean(radii))
        if not mean_radius > 0.0:
            raise ValueError("reference mean radius must be positive")

        knots, inverse, counts = np.unique(
            _wrap(np.angle(samples)), return_inverse=True, return_counts=True
        )
        knot_radii = np.bincount(inverse, weights=radii) / counts
        gaps = np.diff(np.append(knots, knots[0] + TWO_PI))

        self._mean_radius = mean_radius
        self._max_gap = float(np.max(gaps))
        self._ext_phases = np.concatenate(([knots[-1] - TWO_PI], knots, [knots[0] + TWO_PI]))
        self._ext_radii = np.concatenate(([knot_radii[-1]], knot_radii, [knot_radii[0]]))

    @property
    def mean_radius(self) -> float:
        return self._mean_radius

    @property
    def max_gap(self) -> float:
        """Largest angular gap between consecutive distinct sample phases, wrap included."""
        return self._max_gap

    def radius_at(self, angles: np.ndarray | float) -> np.ndarray:
        """Reference radius at arbitrary angles (wrapped to [-pi, pi) before interpolation)."""
        wrapped = _wrap(np.asarray(angles, dtype=np.float64))
        return np.interp(wrapped, self._ext_phases, self._ext_radii)

    def errors(self, z: np.ndarray) -> np.ndarray:
        """Signed radial error |z| - r_ref(arg z), same shape as ``z``."""
        samples = np.asarray(z, dtype=np.complex128)
        if not np.all(np.isfinite(samples)):
            raise ValueError("modal samples must be finite")
        return np.abs(samples) - self.radius_at(np.angle(samples))

    def relative_error(self, z: np.ndarray) -> float:
        """RMS radial error divided by the reference mean radius."""
        signed = self.errors(z)
        if signed.size == 0:
            raise ValueError("relative error needs at least one sample")
        return float(np.sqrt(np.mean(signed**2)) / self._mean_radius)


def rotation(z: np.ndarray) -> float:
    """Mean principal phase increment of z[t+1]/z[t], divided by 2 pi.

    Every increment must lie strictly inside (0, pi); anything else (negative, zero, or
    at or beyond pi) is an angular alias or sign reversal and raises ``ValueError``.
    """
    samples = np.asarray(z)
    if samples.ndim != 1 or samples.size < 2:
        raise ValueError("rotation needs a one-dimensional series of at least two samples")
    if not np.all(np.isfinite(samples)):
        raise ValueError("modal samples must be finite")
    if np.any(samples == 0):
        raise ValueError("zero modal radius: rotation undefined")
    increments = np.angle(samples[1:] * np.conj(samples[:-1]))
    if not np.all((increments > 0.0) & (increments < math.pi)):
        raise ValueError("principal phase increment outside (0, pi): angular alias or reversal")
    pi = np.arccos(increments.dtype.type(-1))
    return float(np.mean(increments) / (2 * pi))


def return_curve(blocks: np.ndarray, horizon: int) -> np.ndarray:
    """Worst full-state return distance for each lag 1..horizon.

    ``blocks`` has shape (..., time, 2). Entry ``k-1`` of the result is the maximum Euclidean
    distance between states at index t and t+k, over every leading index and every t such
    that both indices lie inside the same block. Callers pass only valid starts.
    """
    states = np.asarray(blocks)
    if not np.issubdtype(states.dtype, np.floating):
        states = states.astype(np.float64)
    if states.ndim < 2 or states.shape[-1] != 2:
        raise ValueError("blocks must have shape (..., time, 2)")
    if not np.all(np.isfinite(states)):
        raise ValueError("blocks must be finite")
    if isinstance(horizon, bool) or not isinstance(horizon, (int, np.integer)) or horizon < 1:
        raise ValueError("horizon must be a positive integer")
    if horizon >= states.shape[-2]:
        raise ValueError("horizon must be shorter than the block length")
    curve = np.empty(int(horizon), dtype=states.dtype)
    for lag in range(1, int(horizon) + 1):
        steps = states[..., lag:, :] - states[..., :-lag, :]
        squared = np.einsum("...i,...i->...", steps, steps)
        curve[lag - 1] = np.sqrt(squared.max())
    return curve


def _config_value(cfg: Mapping[str, Any], key: str) -> Any:
    if key not in cfg:
        raise ValueError(f"perturbation config missing '{key}'")
    return cfg[key]


def _config_int(cfg: Mapping[str, Any], key: str) -> int:
    value = _config_value(cfg, key)
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"'{key}' must be a positive integer")
    return value


def _config_float(cfg: Mapping[str, Any], key: str) -> float:
    value = _config_value(cfg, key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"'{key}' must be a finite number")
    return float(value)


def _config_positive_list(cfg: Mapping[str, Any], key: str) -> list[float]:
    value = _config_value(cfg, key)
    if not isinstance(value, list) or not value:
        raise ValueError(f"'{key}' must be a non-empty list")
    scales = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            raise ValueError(f"'{key}' must contain numbers")
        if not math.isfinite(item) or item <= 0:
            raise ValueError(f"'{key}' must contain positive finite numbers")
        scales.append(float(item))
    return scales


def _checked_advance(
    advance: Callable[[np.ndarray, int], np.ndarray], start: np.ndarray, steps: int
) -> np.ndarray:
    states = np.asarray(advance(np.asarray(start, dtype=np.float64), steps), dtype=np.float64)
    if states.shape != (steps + 1, 2):
        raise ValueError(f"advance must return shape ({steps + 1}, 2); got {states.shape}")
    return states


def perturbations(
    ref_states: np.ndarray,
    ref_modal: np.ndarray,
    ref: RadialReference,
    q: np.ndarray,
    cfg: Mapping[str, Any],
    advance: Callable[[np.ndarray, int], np.ndarray],
) -> tuple[list[dict[str, Any]], np.ndarray, np.ndarray, np.ndarray]:
    """Radial perturbations of observed reference samples and their recovery.

    ``ref_states`` (samples, 2) and ``ref_modal`` (samples,) are the same reference block.
    ``advance(start, n)`` returns (n+1, 2) real states with row 0 equal to ``start``.

    For each of ``perturbation_phases`` target phases 2 pi k / P (k zero-based), the nearest
    observed sample (circular distance, first on ties) is perturbed radially at fixed angle by
    +/- scale * |z| for each configured scale. Trials are ordered phase-major, then scale,
    then add before subtract. Each perturbed trajectory is compared with the unperturbed
    continuation of the same observed sample, time-matched, over ``recovery_steps``.

    Returns ``(records, states, errors, phases)``:
      records: one JSON-compatible dict per trial with keys phase, scale, direction, initial_error,
        tail_rms, ratio, phase_end, valid, passed, reason. ``phase`` is the target phase in
        radians; ``phase_end`` is the time-matched phase difference at the final sample.
        Non-finite values are null. ``passed`` is null for invalid trials.
      states: (trials, recovery_steps+1, 2) perturbed real trajectories, index 0 the start.
      errors: (trials, recovery_steps+1) ``ref.errors`` of each perturbed trajectory; nan if non-finite.
        Only ``ref.errors`` and ``ref.mean_radius`` are used, so a discrete reference with
        nonnegative errors is accepted; gates use absolute values.
      phases: (trials, recovery_steps+1) wrapped phase(perturbed) - phase(unperturbed); nan if
        non-finite.
    """
    phase_count = _config_int(cfg, "perturbation_phases")
    scales = _config_positive_list(cfg, "perturbation_scales")
    steps = _config_int(cfg, "recovery_steps")
    tail = _config_int(cfg, "recovery_tail")
    ratio_max = _config_float(cfg, "recovery_ratio_max")
    radial_max = _config_float(cfg, "radial_error_max")
    if tail > steps + 1:
        raise ValueError("recovery_tail cannot exceed the number of trajectory samples")

    observed_states = np.asarray(ref_states, dtype=np.float64)
    observed_modal = np.asarray(ref_modal, dtype=np.complex128)
    if (
        observed_states.ndim != 2
        or observed_states.shape[1] != 2
        or observed_modal.ndim != 1
        or observed_modal.size == 0
        or observed_states.shape[0] != observed_modal.shape[0]
    ):
        raise ValueError("ref_states must be (samples, 2) matching ref_modal (samples,)")
    if not (np.all(np.isfinite(observed_states)) and np.all(np.isfinite(observed_modal))):
        raise ValueError("reference samples must be finite")

    observed_phase = np.angle(observed_modal)
    target_phase = np.angle(np.exp(1j * TWO_PI * np.arange(phase_count) / phase_count))
    circular = np.abs(_wrap(observed_phase[None, :] - target_phase[:, None]))
    picks = np.argmin(circular, axis=1)

    trial_plan = [
        (k, scale, sign)
        for k in range(phase_count)
        for scale in scales
        for sign in (1.0, -1.0)
    ]
    trial_sample = np.array([picks[k] for k, _, _ in trial_plan])
    trial_multiplier = np.array([1.0 + sign * scale for _, scale, sign in trial_plan])
    trial_modal = observed_modal[trial_sample] * trial_multiplier
    trial_starts = from_modal(trial_modal, q)

    trials = len(trial_plan)
    times = steps + 1
    states = np.empty((trials, times, 2), dtype=np.float64)
    for index in range(trials):
        states[index] = _checked_advance(advance, trial_starts[index], steps)

    unperturbed_finite = []
    unperturbed_modal: list[np.ndarray | None] = []
    for k in range(phase_count):
        orbit = _checked_advance(advance, observed_states[picks[k]], steps)
        finite = bool(np.all(np.isfinite(orbit)))
        unperturbed_finite.append(finite)
        unperturbed_modal.append(to_modal(orbit, q) if finite else None)

    errors = np.full((trials, times), np.nan, dtype=np.float64)
    phases = np.full((trials, times), np.nan, dtype=np.float64)
    records: list[dict[str, Any]] = []
    for index, (k, scale, sign) in enumerate(trial_plan):
        designated = scale * float(np.abs(observed_modal[picks[k]]))
        record: dict[str, Any] = {
            "phase": float(target_phase[k]),
            "scale": scale,
            "direction": "add" if sign > 0 else "subtract",
            "initial_error": None,
            "tail_rms": None,
            "ratio": None,
            "phase_end": None,
            "valid": False,
            "passed": None,
            "reason": "",
        }
        trajectory_finite = bool(np.all(np.isfinite(states[index])))
        if not trajectory_finite:
            record["reason"] = "non-finite perturbed trajectory"
        elif not unperturbed_finite[k]:
            record["reason"] = "non-finite unperturbed orbit"
        else:
            modal = to_modal(states[index], q)
            signed = ref.errors(modal)
            errors[index] = signed
            phases[index] = np.angle(modal * np.conj(unperturbed_modal[k]))

            initial = float(abs(signed[0]))
            tail_rms = float(np.sqrt(np.mean(signed[-tail:] ** 2)))
            tail_relative = tail_rms / ref.mean_radius
            ratio = tail_rms / initial if initial > 0.0 else None
            record.update(
                initial_error=_finite_or_none(initial),
                tail_rms=_finite_or_none(tail_rms),
                ratio=None if ratio is None else _finite_or_none(ratio),
                phase_end=_finite_or_none(phases[index, -1]),
            )
            if initial < 0.5 * designated:
                record["reason"] = "initial radial error below half the designated displacement"
            else:
                failures = []
                if ratio > ratio_max:
                    failures.append("tail/initial ratio above recovery_ratio_max")
                if tail_relative > radial_max:
                    failures.append("tail relative error above radial_error_max")
                passed = not failures
                record.update(
                    valid=True,
                    passed=passed,
                    reason="recovered" if passed else "; ".join(failures),
                )
        records.append(record)
    return records, states, errors, phases
