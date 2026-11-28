"""Closed-form and Newton geometry for the autonomous one-state map (e = 0).

With d = 1 - alpha and the map of ``archetypal_dynamics.model`` at zero forcing:

    F(x, h) = (tanh(g*x - b*h), (1 - alpha)*h + alpha*x).

The origin Jacobian is J = [[g, -b], [alpha, d]], with trace T = g + d and determinant
D = g*d + alpha*b. At the Neimark-Sacker crossing D = 1, the eigenvalues lie on the unit
circle as exp(+/- i*theta) with theta = acos(T/2).

Modal coordinates use the real state s = q*z + conj(q)*conj(z) with
q = (1, alpha/(lambda - d)) for the eigenvalue lambda with positive imaginary part.
The projection p (first row of [q, conj(q)]^-1) gives z = p . s. These functions describe
the imposed map; nothing here adapts it.
"""

from __future__ import annotations

import cmath
import math
from collections.abc import Mapping
from typing import Any

import numpy as np

from archetypal_dynamics.model import simulate

__all__ = [
    "NEWTON_MAX_STEPS",
    "critical_gain",
    "eigenvalues",
    "evolve",
    "from_modal",
    "modal_basis",
    "normal_form",
    "refine_orbit",
    "to_modal",
]

NEWTON_MAX_STEPS = 12
_RESONANCE_ORDERS = (1, 2, 3, 4)
_CROSSING_TOL = 1e-12
_RESONANCE_TOL = 1e-12
_DEGENERACY_TOL = 1e-12

Config = Mapping[str, Any]


def _real_type(dtype: object) -> type:
    scalar = np.dtype(dtype).type
    if scalar not in (np.float64, np.longdouble):
        raise ValueError("dtype must be float64 or longdouble")
    return scalar


def _spelled(value: object, scalar: type) -> Any:
    """Config number at ``scalar`` precision; longdouble is parsed from the decimal spelling."""
    if scalar is np.longdouble:
        return np.longdouble(repr(float(value)))
    return np.float64(value)


def _invariants(g: float, cfg: Config) -> tuple[float, float, float, float, float, float]:
    gain = float(g)
    b = float(cfg["b"])
    alpha = float(cfg["alpha"])
    d = 1.0 - alpha
    return gain, b, alpha, d, gain + d, gain * d + alpha * b


def _is_complex_pair(trace: float, det: float) -> bool:
    return trace * trace - 4.0 * det < 0.0


def _pair(z: complex) -> list[float]:
    return [float(np.real(z)), float(np.imag(z))]


def critical_gain(cfg: Config, dtype: object = np.float64) -> Any:
    """Return g* = (1 - alpha*b)/(1 - alpha), the gain at which the origin determinant is one."""
    scalar = _real_type(dtype)
    b = _spelled(cfg["b"], scalar)
    alpha = _spelled(cfg["alpha"], scalar)
    one = scalar(1)
    return (one - alpha * b) / (one - alpha)


def eigenvalues(g: float, cfg: Config) -> np.ndarray:
    """Return the two origin eigenvalues, the one with positive imaginary part (or larger real) first."""
    _, _, _, _, trace, det = _invariants(g, cfg)
    root = cmath.sqrt(trace * trace - 4.0 * det)
    return np.array([(trace + root) / 2.0, (trace - root) / 2.0], dtype=np.complex128)


def modal_basis(g: float, cfg: Config) -> np.ndarray:
    """Return the positive-imaginary eigenvector, preserving a longdouble gain's precision."""
    kind = np.longdouble if isinstance(g, np.longdouble) else np.float64
    alpha, b = _spelled(cfg["alpha"], kind), _spelled(cfg["b"], kind)
    d = kind(1) - alpha
    trace, det = g + d, g * d + alpha * b
    discriminant = 4 * det - trace * trace
    if not discriminant > 0:
        raise ValueError("origin eigenvalues are real at this gain; no positive-imaginary eigenvector")
    complex_kind = np.clongdouble if kind is np.longdouble else np.complex128
    lam = complex_kind(trace/2) + complex_kind(1j) * (np.sqrt(discriminant)/2)
    return np.array([1, alpha / (lam - d)], dtype=complex_kind)


def _projection(q: np.ndarray) -> np.ndarray:
    """First row of [q, conj(q)]^-1: the complex-linear map s -> z."""
    q = np.asarray(q)
    if q.shape != (2,):
        raise ValueError("q must have shape (2,)")
    det = q[0] * np.conj(q[1]) - np.conj(q[0]) * q[1]
    if not np.isfinite(det) or det == 0:
        raise ValueError("q and conj(q) are linearly dependent")
    return np.array([np.conj(q[1]), -np.conj(q[0])]) / det


def to_modal(states: np.ndarray, q: np.ndarray) -> np.ndarray:
    """Map real states of shape (..., 2) to complex modal coordinates z = p . s, shape (...)."""
    s = np.asarray(states)
    if s.ndim < 1 or s.shape[-1] != 2:
        raise ValueError("states must have a trailing axis of length 2")
    p = _projection(q)
    return s[..., 0] * p[0] + s[..., 1] * p[1]


def from_modal(z: np.ndarray, q: np.ndarray) -> np.ndarray:
    """Map complex modal coordinates z to real states q*z + conj(q)*conj(z), shape (..., 2)."""
    z = np.asarray(z)
    q = np.asarray(q)
    if q.shape != (2,):
        raise ValueError("q must have shape (2,)")
    return np.stack([2.0 * np.real(q[0] * z), 2.0 * np.real(q[1] * z)], axis=-1)


def evolve(start: Any, n: int, g: float, cfg: Config, *, dtype: object = np.float64) -> np.ndarray:
    """Return the autonomous trajectory of shape (n + 1, 2) with columns (x, h).

    float64 uses ``archetypal_dynamics.model.simulate``. longdouble uses an independent
    recurrence with parameters parsed from their decimal spellings; ``g`` is cast as given,
    so callers needing a decimal-exact gain pass a longdouble value.
    """
    if isinstance(n, bool) or not isinstance(n, (int, np.integer)) or n < 0:
        raise ValueError("n must be a non-negative integer")
    steps = int(n)
    start_arr = np.asarray(start)
    if start_arr.shape != (2,):
        raise ValueError("start must have shape (2,)")
    scalar = _real_type(dtype)
    if scalar is np.float64:
        x, h = simulate(
            float(start_arr[0]),
            float(start_arr[1]),
            np.zeros(steps),
            g=float(g),
            b=float(cfg["b"]),
            alpha=float(cfg["alpha"]),
        )
        return np.column_stack([x, h])

    b = _spelled(cfg["b"], scalar)
    alpha = _spelled(cfg["alpha"], scalar)
    gain = scalar(g)
    decay = scalar(1) - alpha
    out = np.empty((steps + 1, 2), dtype=scalar)
    out[0, 0] = scalar(start_arr[0])
    out[0, 1] = scalar(start_arr[1])
    x, h = out[0, 0], out[0, 1]
    for t in range(steps):
        x, h = np.tanh(gain * x - b * h), decay * h + alpha * x
        out[t + 1, 0] = x
        out[t + 1, 1] = h
    return out


def _invalid_normal_form(g_star: float, trace: float, det: float) -> dict[str, Any]:
    return {
        "critical_gain": g_star,
        "trace": trace,
        "determinant": det,
        "theta": None,
        "eigenvalue": None,
        "eigenvector": None,
        "projection": None,
        "transversality": None,
        "cubic": None,
        "lyapunov": None,
        "resonance_distances": None,
        "crossing_status": "not_transverse",
        "nonresonance_status": "undefined",
        "nondegeneracy_status": "undefined",
        "status": "invalid",
    }


def normal_form(cfg: Config) -> dict[str, Any]:
    """Crossing data and first Lyapunov coefficient at g*, in the analysis convention.

    Returns JSON-compatible values. Status is ``invalid`` when the origin has no complex pair
    on the unit circle at g* (determinant differs from one or |trace| >= 2).
    """
    alpha = float(cfg["alpha"])
    b = float(cfg["b"])
    d = 1.0 - alpha
    g_star = float(critical_gain(cfg))
    trace = g_star + d
    det = g_star * d + alpha * b
    if abs(det - 1.0) > _CROSSING_TOL or abs(trace) >= 2.0:
        return _invalid_normal_form(g_star, trace, det)

    theta = math.acos(trace / 2.0)
    lam = eigenvalues(g_star, cfg)[0]
    q = modal_basis(g_star, cfg)
    p = _projection(q)
    # C = -p_1 * lambda^2 * conj(lambda): the z^2 conj(z) coefficient of -u^3/3 after projection.
    cubic = -p[0] * lam * lam * np.conj(lam)
    lyapunov = float(np.real(np.conj(lam) * cubic))
    # |lambda|^2 = D(g) and dD/dg = d, so d|lambda|/dg = d / (2 sqrt(D)).
    transversality = d / (2.0 * math.sqrt(det))
    resonance = [float(abs(lam**k - 1.0)) for k in _RESONANCE_ORDERS]

    transverse = (
        transversality > 0.0
        and 0.0 < theta < math.pi / 2.0
        and abs(abs(lam) - 1.0) <= _CROSSING_TOL
    )
    crossing = "transverse" if transverse else "not_transverse"
    nonresonance = "strong_nonresonant" if min(resonance) > _RESONANCE_TOL else "resonant"
    if abs(lyapunov) <= _DEGENERACY_TOL:
        degeneracy = "degenerate"
    elif lyapunov < 0.0:
        degeneracy = "supercritical"
    else:
        degeneracy = "subcritical"
    if crossing != "transverse" or nonresonance != "strong_nonresonant":
        status = "invalid"
    elif degeneracy == "degenerate":
        status = "degenerate"
    else:
        status = f"nondegenerate_{degeneracy}"

    return {
        "critical_gain": g_star,
        "trace": trace,
        "determinant": det,
        "theta": theta,
        "eigenvalue": _pair(lam),
        "eigenvector": [_pair(entry) for entry in q],
        "projection": [_pair(entry) for entry in p],
        "transversality": transversality,
        "cubic": _pair(cubic),
        "lyapunov": lyapunov,
        "resonance_distances": resonance,
        "crossing_status": crossing,
        "nonresonance_status": nonresonance,
        "nondegeneracy_status": degeneracy,
        "status": status,
    }


def _step(point: np.ndarray, g: float, b: float, alpha: float) -> np.ndarray:
    x, h = point
    return np.array([np.tanh(g * x - b * h), (1.0 - alpha) * h + alpha * x])


def _step_jacobian(point: np.ndarray, g: float, b: float, alpha: float) -> np.ndarray:
    x, h = point
    sech2 = 1.0 - np.tanh(g * x - b * h) ** 2
    return np.array([[sech2 * g, -sech2 * b], [alpha, 1.0 - alpha]])


def _iterate(point: np.ndarray, steps: int, g: float, b: float, alpha: float) -> tuple[np.ndarray, np.ndarray]:
    """Return F^steps(point) and its chain-rule Jacobian product, the monodromy."""
    mono = np.eye(2)
    current = point
    for _ in range(steps):
        mono = _step_jacobian(current, g, b, alpha) @ mono
        current = _step(current, g, b, alpha)
    return current, mono


def _period(period: object) -> int:
    if isinstance(period, bool) or not isinstance(period, (int, np.integer)) or period < 1:
        raise ValueError("period must be a positive integer")
    return int(period)


def refine_orbit(state: Any, period: int, g: float, cfg: Config) -> dict[str, Any]:
    """Newton refinement of F^period(s) - s = 0 from ``state``, then closure, period and multiplier checks.

    At most ``NEWTON_MAX_STEPS`` Newton updates, each solving (M - I) delta = s - F^period(s) with
    M the chain-rule monodromy. ``valid`` requires closure within ``orbit_residual_max`` and no
    proper divisor of ``period`` closing to that tolerance. ``stable`` is reported separately:
    the largest monodromy modulus below ``orbit_multiplier_max``. Locking acceptance needs both.
    The refined ``state`` is returned as [x, h] whenever the state is finite.
    """
    q = _period(period)
    closure_tol = float(cfg["orbit_residual_max"])
    multiplier_max = float(cfg["orbit_multiplier_max"])
    gain, b, alpha = float(g), float(cfg["b"]), float(cfg["alpha"])
    point = np.asarray(state, dtype=np.float64)
    if point.shape != (2,):
        raise ValueError("state must have shape (2,)")

    report: dict[str, Any] = {
        "period": q,
        "valid": False,
        "reason": "nonfinite_state",
        "state": None,
        "initial_residual": None,
        "residual": None,
        "newton_steps": 0,
        "closure_tolerance": closure_tol,
        "least_period": None,
        "multipliers": None,
        "multiplier_radius": None,
        "multiplier_tolerance": multiplier_max,
        "stable": None,
    }
    if not np.all(np.isfinite(point)):
        return report

    end, mono = _iterate(point, q, gain, b, alpha)
    residual = float(np.linalg.norm(end - point))
    report["initial_residual"] = residual
    steps = 0
    reason = "ok"
    while residual > closure_tol and steps < NEWTON_MAX_STEPS:
        try:
            delta = np.linalg.solve(mono - np.eye(2), point - end)
        except np.linalg.LinAlgError:
            reason = "singular_jacobian"
            break
        if not np.all(np.isfinite(delta)):
            reason = "not_converged"
            break
        point = point + delta
        steps += 1
        end, mono = _iterate(point, q, gain, b, alpha)
        residual = float(np.linalg.norm(end - point))

    multipliers = np.linalg.eigvals(mono)
    radius = float(np.max(np.abs(multipliers)))
    report.update(
        residual=residual,
        newton_steps=steps,
        state=[float(point[0]), float(point[1])],
        multipliers=[_pair(m) for m in multipliers],
        multiplier_radius=radius,
        stable=bool(radius < multiplier_max),
    )

    if reason == "ok" and not residual <= closure_tol:
        reason = "not_converged"
    if reason == "ok":
        least = q
        for divisor in (k for k in range(1, q) if q % k == 0):
            closure = float(np.linalg.norm(_iterate(point, divisor, gain, b, alpha)[0] - point))
            if closure <= closure_tol:
                least = divisor
                break
        report["least_period"] = least
        if least != q:
            reason = "lower_period"

    report["reason"] = reason
    report["valid"] = reason == "ok"
    return report
