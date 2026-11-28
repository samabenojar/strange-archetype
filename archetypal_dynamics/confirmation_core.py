"""Pure helpers for the Milestone 1C independent mechanism confirmation.

Nothing here draws random numbers, reads configuration files or writes outputs. ``cfg``
arguments are mappings with the keys of ``experiments/001c-mechanism/config.json``.

- ``jacobian``: derivative of the one-step map with respect to the old ``(x, h)``.
- ``fixed_points``: zero-drive fixed points with ``h = x`` of ``x = tanh((g-b) x)``.
- ``stability``: origin and fixed-point spectra, the active boundary and a gain grid,
  as a JSON-compatible dictionary for the report and plot.
- ``matched_resonator``: parameters of the stable linear comparison (stability.md).
- ``calibration_path`` and ``calibration_snr``: the known nonlinear conditional-mean
  generator used to calibrate the noisy-prediction instrument.
- ``oscillation``: the unforced sustained-oscillation gate on two consecutive blocks.

Definitions used by ``oscillation`` (the protocol fixes the thresholds, not these details):

- Block RMS is the centred RMS of ``x`` over the block.
- Strict mean crossings: samples with ``|x - mean| <= 1e-8`` are dropped, then sign changes
  between consecutive remaining samples are counted.
- Peak ACF: maximum Pearson correlation of ``x[:-k]`` with ``x[k:]`` over lags ``k``
  in ``peak_lag_min .. peak_lag_max``; the best lag is the smallest lag attaining it.
- Return residual: RMS of ``(x, h)[t+L] - (x, h)[t]`` over the second block, where ``L`` is
  the first block's best lag, divided by the centred joint RMS radius of the second block.
  It is ``None`` unless both blocks are above the RMS threshold.
"""

from __future__ import annotations

import math
from collections.abc import Mapping

import numpy as np

from .diagnostic_core import _pearson
from .model import linear_spectral_radius

__all__ = [
    "jacobian",
    "fixed_points",
    "stability",
    "matched_resonator",
    "calibration_path",
    "calibration_snr",
    "oscillation",
]

# Gains 0.000 .. 1.500 in steps of 0.025, rounded so that repr keys are exact.
_GAIN_GRID = tuple(round(k / 40.0, 10) for k in range(61))
_BISECTION_STEPS = 200
_CROSSING_TOLERANCE = 1e-8
_CALIBRATION_SLOPE = 4.0
_CALIBRATION_OFFSET = 0.25


def _finite_float(value: object, name: str) -> float:
    number = float(value)  # type: ignore[arg-type]
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")
    return number


def jacobian(x: float, h: float, forcing: float, *, g: float, b: float, alpha: float) -> np.ndarray:
    """Return the 2x2 derivative of ``(x, h) -> (tanh(u), (1-alpha)*h + alpha*x)``.

    With ``u = g*x - b*h + forcing`` and ``d = 1 - tanh(u)**2`` the matrix is
    ``[[g*d, -b*d], [alpha, 1-alpha]]``. Rows index the new state, columns the old state.
    """
    u = g * x - b * h + forcing
    d = 1.0 - math.tanh(u) ** 2
    return np.array([[g * d, -b * d], [alpha, 1.0 - alpha]], dtype=np.float64)


def fixed_points(g: float, b: float) -> list[float]:
    """Return the zero-drive fixed-point coordinates ``x`` (with ``h = x``), ascending.

    Solves ``x = tanh((g - b) x)``. For ``c = g - b <= 1`` the origin is the only fixed
    point. For ``c > 1`` there are two more, ``-x*`` and ``+x*``, where ``atanh(x*)/x* = c``;
    ``x*`` is located by bisection on ``tanh(c*x) - x`` over ``(0, 1)``.
    """
    c = _finite_float(g, "g") - _finite_float(b, "b")
    if not c > 1.0:
        return [0.0]
    lo, hi = 0.0, 1.0
    for _ in range(_BISECTION_STEPS):
        mid = 0.5 * (lo + hi)
        if math.tanh(c * mid) > mid:
            lo = mid
        else:
            hi = mid
    root = 0.5 * (lo + hi)
    return [-root, 0.0, root]


def _config_values(cfg: Mapping) -> tuple[float, float, float, float]:
    candidate = _finite_float(cfg["candidate_g"], "candidate_g")
    baseline = _finite_float(cfg["baseline_g"], "baseline_g")
    b = _finite_float(cfg["b"], "b")
    alpha = _finite_float(cfg["alpha"], "alpha")
    if b < 0.0:
        raise ValueError("feedback coefficient b must be non-negative")
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must lie in (0, 1)")
    return candidate, baseline, b, alpha


def _describe(matrix: np.ndarray) -> dict:
    """Return spectral ``radius`` and ``eigenvalues`` as ``[re, im]`` pairs, sorted."""
    values = sorted(np.linalg.eigvals(matrix), key=lambda z: (z.real, z.imag))
    eigenvalues = [[float(z.real), float(z.imag)] for z in values]
    radius = max(math.hypot(re, im) for re, im in eigenvalues)
    return {"radius": float(radius), "eigenvalues": eigenvalues}


def _fixed_records(g: float, b: float, alpha: float) -> list[dict]:
    records = []
    for x in fixed_points(g, b):
        record = _describe(jacobian(x, x, 0.0, g=g, b=b, alpha=alpha))
        records.append({"x": float(x), **record})
    return records


def _resonator(cfg: Mapping) -> dict:
    candidate, baseline, b, alpha = _config_values(cfg)
    origin = jacobian(0.0, 0.0, 0.0, g=candidate, b=b, alpha=alpha)
    trace = float(origin[0, 0] + origin[1, 1])
    det = float(origin[0, 0] * origin[1, 1] - origin[0, 1] * origin[1, 0])
    discriminant = 4.0 * det - trace * trace
    if not discriminant > 0.0:
        raise ValueError(
            "candidate origin eigenvalues are not a complex pair; no matched eigenangle exists"
        )
    theta = math.atan2(math.sqrt(discriminant) / 2.0, trace / 2.0)
    radius = linear_spectral_radius(baseline, b, alpha)
    g_lin = 2.0 * radius * math.cos(theta) - (1.0 - alpha)
    b_lin = (radius * radius - g_lin * (1.0 - alpha)) / alpha
    spectral = linear_spectral_radius(g_lin, b_lin, alpha)
    if not spectral < 1.0:
        raise ValueError(f"matched linear resonator is unstable (spectral radius {spectral:.6g})")
    return {"g": g_lin, "b": b_lin, "alpha": alpha, "theta": theta, "radius": radius}


def matched_resonator(cfg: Mapping) -> dict:
    """Return ``{"g", "b", "alpha"}`` of the stable linear comparison.

    The identity-response model ``x' = g*x - b*h + e`` with the configured ``alpha`` has poles
    ``r*exp(+-i*theta)``. ``theta`` is the eigenangle of the candidate origin Jacobian and ``r``
    the spectral radius of the baseline origin Jacobian. Raises ``ValueError`` when the candidate
    origin eigenvalues are real or the resulting resonator is not stable (``r >= 1``).
    """
    resonator = _resonator(cfg)
    return {"g": resonator["g"], "b": resonator["b"], "alpha": resonator["alpha"]}


def _gain_key(gain: float) -> str:
    return repr(float(gain))


def stability(cfg: Mapping) -> dict:
    """Return the JSON-compatible stability summary used by the report and plot.

    Keys:

    - ``boundary``: origin stability limit ``gain`` for nonnegative gains. ``complex_pair_gain``
      is ``(1 - alpha*b)/(1 - alpha)``, where the complex pair leaves the unit disk;
      ``unit_real_eigenvalue_gain`` is ``1 + b``, where a real eigenvalue reaches +1 and the
      nonzero fixed points appear. ``active`` names the smaller of the two.
    - ``configured``: fixed points with ``x``, ``radius`` and ``eigenvalues`` for the baseline,
      the candidate and the candidate's feedback ablation (``b = 0``).
    - ``matched``: the linear comparison with its target ``theta`` and ``radius`` and its
      realised origin spectrum.
    - ``gains`` and ``radii``: grid of gains and origin spectral radius of the full model.
    - ``points``: per model (``full``, ``ablated``, ``linear``), a mapping from ``repr(gain)``
      to the list of fixed-point records; the linear resonator has one key.

    Eigenvalues are sorted by real then imaginary part. Raises ``ValueError`` for invalid
    configuration values, or when the matched resonator cannot be formed.
    """
    candidate, baseline, b, alpha = _config_values(cfg)
    resonator = _resonator(cfg)
    gain_star = (1.0 - alpha * b) / (1.0 - alpha)
    unit_real = 1.0 + b

    gains = sorted({*_GAIN_GRID, baseline, candidate})
    full: dict[str, list[dict]] = {}
    ablated: dict[str, list[dict]] = {}
    radii = []
    for gain in gains:
        key = _gain_key(gain)
        full[key] = _fixed_records(gain, b, alpha)
        ablated[key] = _fixed_records(gain, 0.0, alpha)
        origin = jacobian(0.0, 0.0, 0.0, g=gain, b=b, alpha=alpha)
        radii.append(_describe(origin)["radius"])

    linear_g, linear_b = resonator["g"], resonator["b"]
    linear_origin = jacobian(0.0, 0.0, 0.0, g=linear_g, b=linear_b, alpha=alpha)
    linear_record = {"x": 0.0, **_describe(linear_origin)}

    return {
        "boundary": {
            "gain": float(min(gain_star, unit_real)),
            "active": "complex_pair" if gain_star <= unit_real else "unit_real_eigenvalue",
            "complex_pair_gain": float(gain_star),
            "unit_real_eigenvalue_gain": float(unit_real),
        },
        "configured": {
            "baseline": {
                "gain": baseline,
                "b": b,
                "fixed_points": _fixed_records(baseline, b, alpha),
            },
            "candidate": {
                "gain": candidate,
                "b": b,
                "fixed_points": _fixed_records(candidate, b, alpha),
            },
            "ablated": {
                "gain": candidate,
                "b": 0.0,
                "fixed_points": _fixed_records(candidate, 0.0, alpha),
            },
        },
        "matched": {
            "g": linear_g,
            "b": linear_b,
            "alpha": alpha,
            "target_theta": float(resonator["theta"]),
            "target_radius": float(resonator["radius"]),
            **_describe(linear_origin),
        },
        "gains": [float(gain) for gain in gains],
        "radii": radii,
        "points": {
            "full": full,
            "ablated": ablated,
            "linear": {_gain_key(linear_g): [linear_record]},
        },
    }


def _calibration_mean(y: np.ndarray | float, strength: float) -> np.ndarray | float:
    return strength * np.tanh(_CALIBRATION_SLOPE * (y * y - _CALIBRATION_OFFSET))


def calibration_path(x0: float, forcing: np.ndarray, strength: float) -> np.ndarray:
    """Return the calibration generator ``y[t+1] = a*tanh(4*(y[t]**2 - 0.25)) + forcing[t]``.

    ``forcing`` is the already scaled innovation ``sigma*z``. The result has length
    ``len(forcing) + 1`` with ``y[0] = x0``. Non-finite inputs are rejected: they are
    generator inputs, not data to be recorded as invalid.
    """
    drive = np.asarray(forcing, dtype=np.float64)
    if drive.ndim != 1:
        raise ValueError("forcing must be one-dimensional")
    if not np.all(np.isfinite(drive)):
        raise ValueError("forcing must be finite")
    a = _finite_float(strength, "strength")
    path = np.empty(drive.size + 1, dtype=np.float64)
    path[0] = _finite_float(x0, "x0")
    for t in range(drive.size):
        previous = float(path[t])
        path[t + 1] = a * math.tanh(_CALIBRATION_SLOPE * (previous * previous - _CALIBRATION_OFFSET)) + drive[t]
    return path


def calibration_snr(
    x: np.ndarray, forcing_sigma: float, strength: float, *, burn: int, samples: int
) -> float:
    """Return ``Var(f(y_t)) / sigma**2`` over the old states of the retained transitions.

    The retained transitions run from old states ``x[burn : burn+samples]`` to arrivals
    ``x[burn+1 : burn+samples+1]``. The variance is the population variance (ddof 0). Raises
    ``ValueError`` for non-finite retained states, so callers must screen trajectories first.
    """
    series = np.asarray(x, dtype=np.float64)
    if series.ndim != 1:
        raise ValueError("x must be one-dimensional")
    sigma = _finite_float(forcing_sigma, "forcing_sigma")
    if not sigma > 0.0:
        raise ValueError("forcing_sigma must be positive")
    a = _finite_float(strength, "strength")
    burn_count, sample_count = int(burn), int(samples)
    if burn_count < 0 or sample_count < 1:
        raise ValueError("burn must be non-negative and samples positive")
    if series.size < burn_count + sample_count + 1:
        raise ValueError("x is too short for the retained transitions")
    old = series[burn_count : burn_count + sample_count]
    if not np.all(np.isfinite(old)):
        raise ValueError("retained states must be finite")
    return float(np.var(_calibration_mean(old, a)) / (sigma * sigma))


def _mean_crossings(centred: np.ndarray) -> int:
    kept = centred[np.abs(centred) > _CROSSING_TOLERANCE]
    signs = np.sign(kept)
    return int(np.count_nonzero(signs[1:] * signs[:-1] < 0))


def _peak_autocorrelation(block: np.ndarray, lag_min: int, lag_max: int) -> tuple[float | None, int | None]:
    """Return ``(peak, best_lag)``, or ``(None, None)`` when any lag's correlation is undefined."""
    values = []
    try:
        for lag in range(lag_min, lag_max + 1):
            left, right = block[:-lag], block[lag:]
            if np.all(left == left[0]) or np.all(right == right[0]):
                return None, None
            values.append(_pearson(left, right))
    except ValueError:
        return None, None
    best = int(np.argmax(values))  # first maximum, so the smallest lag on ties
    return float(values[best]), lag_min + best


def oscillation(x: np.ndarray, h: np.ndarray, cfg: Mapping) -> dict:
    """Return the sustained-oscillation verdict for one unforced zero-cohort member.

    ``x`` and ``h`` are full state arrays of length ``zero_burn + 2*zero_block + 1``. Index 0 is
    the initial state; the first block is arrivals ``zero_burn+1 .. zero_burn+zero_block``, the
    second the following ``zero_block`` arrivals. Shape errors raise ``ValueError``.

    Result keys: ``valid``, ``reason``, ``passes``, per-block lists ``rms``, ``crossings``,
    ``peak``, ``best_lag`` and ``block_passes``, the late/early ``ratio`` and the
    ``return_residual`` (float or ``None``).

    A non-finite trajectory is invalid. A nonconstant block above the RMS threshold with an
    undefined autocorrelation is invalid. Constant and low-amplitude blocks are valid and fail;
    their peak may be ``None``.
    """
    zero_burn = int(cfg["zero_burn"])
    block = int(cfg["zero_block"])
    lag_min, lag_max = int(cfg["peak_lag_min"]), int(cfg["peak_lag_max"])
    rms_min = float(cfg["oscillation_rms_min"])
    peak_min = float(cfg["oscillation_peak_min"])
    crossings_min = int(cfg["oscillation_crossings_min"])
    ratio_low, ratio_high = (float(v) for v in cfg["oscillation_rms_ratio"])
    if zero_burn < 0 or block < 2:
        raise ValueError("zero_burn must be non-negative and zero_block at least 2")
    if not 1 <= lag_min <= lag_max <= block - 2:
        raise ValueError("peak lags must satisfy 1 <= min <= max <= zero_block - 2")

    total = zero_burn + 2 * block + 1
    x_arr = np.asarray(x, dtype=np.float64)
    h_arr = np.asarray(h, dtype=np.float64)
    if x_arr.shape != (total,) or h_arr.shape != (total,):
        raise ValueError(f"x and h must be one-dimensional arrays of length {total}")

    result: dict = {
        "valid": True,
        "reason": None,
        "passes": False,
        "rms": [None, None],
        "crossings": [None, None],
        "peak": [None, None],
        "best_lag": [None, None],
        "block_passes": [False, False],
        "ratio": None,
        "return_residual": None,
    }
    if not (np.isfinite(x_arr).all() and np.isfinite(h_arr).all()):
        result["valid"] = False
        result["reason"] = "nonfinite trajectory"
        return result

    windows = (
        slice(zero_burn + 1, zero_burn + block + 1),
        slice(zero_burn + block + 1, total),
    )
    for k, window in enumerate(windows):
        block_x = x_arr[window]
        centred = block_x - block_x[0]
        centred -= centred.mean()
        rms = float(np.sqrt(np.mean(centred * centred)))
        peak, best = _peak_autocorrelation(block_x, lag_min, lag_max)
        result["rms"][k] = rms
        result["crossings"][k] = _mean_crossings(centred)
        result["peak"][k] = peak
        result["best_lag"][k] = best
        if peak is None and rms > rms_min and result["reason"] is None:
            result["valid"] = False
            result["reason"] = "undefined autocorrelation in an eligible block"

    rms_first, rms_second = result["rms"]
    block_passes = [
        result["rms"][k] > rms_min
        and result["crossings"][k] >= crossings_min
        and result["peak"][k] is not None
        and result["peak"][k] > peak_min
        for k in (0, 1)
    ]
    ratio = rms_second / rms_first if rms_first > 0.0 else None
    ratio_ok = ratio is not None and ratio_low <= ratio <= ratio_high
    result["block_passes"] = block_passes
    result["ratio"] = ratio
    result["passes"] = bool(result["valid"] and all(block_passes) and ratio_ok)

    lag = result["best_lag"][0]
    if result["valid"] and rms_first > rms_min and rms_second > rms_min and lag is not None:
        second = windows[1]
        states = np.column_stack([x_arr[second], h_arr[second]])
        step = states[lag:] - states[:-lag]
        numerator = math.sqrt(float(np.mean(np.sum(step * step, axis=1))))
        centred_states = states - states.mean(axis=0)
        radius = math.sqrt(float(np.mean(np.sum(centred_states * centred_states, axis=1))))
        if radius > 0.0:
            result["return_residual"] = numerator / radius
    return result
