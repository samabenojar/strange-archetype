"""Pure benchmark generators, nulls and metrics for the Milestone 1B diagnostics.

Nothing here reads configuration files or writes outputs. ``cfg`` arguments are
mappings with the keys of ``experiments/001b-diagnostics/config.json``; ``params``
arguments carry ``g``, ``b`` and ``alpha``.

Benchmark groups are indexed by their position in :data:`BENCHMARKS`. Stream 0 supplies
initial states and phases, stream 1 supplies Gaussian draws, and the phase surrogate
takes a caller-supplied generator (stream 3 in the protocol).
"""

from __future__ import annotations

import math
from collections.abc import Mapping

import numpy as np

from .analysis import (
    Recurrence,
    _all_offsets,
    _centered_magnitudes,
    _checked_pair,
    _invalid_reason,
)
from .model import linear_spectral_radius, simulate

__all__ = [
    "BENCHMARKS",
    "PREDICTION_FLOOR",
    "stream_rng",
    "benchmark",
    "phase_surrogate",
    "raw_recurrence",
    "trace_metrics",
    "logistic_diagnostic",
    "impulse",
]

BENCHMARKS = ("iid", "ar1", "sine", "logistic_chaotic", "logistic_cycle")
PREDICTION_FLOOR = 1e-12
_SIGN_TOLERANCE = 1e-8
_LAG_FOUR = 4
# Columns in the cubic design: intercept (1), two lags (2), degree-two monomials (3),
# degree-three monomials (4).
_CUBIC_COLUMNS = 10


def stream_rng(seed: int, group: int, pair: int, member: int, stream: int) -> np.random.Generator:
    """Independent PCG64 generator for one ``(group, pair, member, stream)`` address."""
    sequence = np.random.SeedSequence([seed, group, pair, member, stream])
    return np.random.Generator(np.random.PCG64(sequence))


def _finite_series(x: np.ndarray, *, min_size: int) -> np.ndarray:
    series = np.asarray(x, dtype=np.float64)
    if series.ndim != 1 or series.size < min_size:
        raise ValueError(f"need a one-dimensional series of at least {min_size} samples")
    if not np.all(np.isfinite(series)):
        raise ValueError("series must be finite")
    return series


def _ar1_path(
    gain: float, total: int, initial_rng: np.random.Generator, noise_rng: np.random.Generator
) -> np.ndarray:
    innovations = noise_rng.standard_normal(total)
    scale = math.sqrt(1.0 - gain * gain)
    path = np.empty(total + 1, dtype=np.float64)
    path[0] = initial_rng.standard_normal()
    for t in range(total):
        path[t + 1] = gain * path[t] + scale * innovations[t]
    return path


def _logistic_path(r: float, x0: float, total: int) -> np.ndarray:
    path = np.empty(total + 1, dtype=np.float64)
    path[0] = x0
    for t in range(total):
        path[t + 1] = r * path[t] * (1.0 - path[t])
    return path


def benchmark(
    name: str,
    cfg: Mapping,
    initial_rng: np.random.Generator,
    noise_rng: np.random.Generator,
) -> np.ndarray:
    """Return the retained ``samples`` values of benchmark ``name``.

    Index 0 of the generated path is the initial state. The retained values are the
    arrivals at indices ``burn+1 .. burn+samples``. ``initial_rng`` (stream 0) supplies
    initial states and phases; ``noise_rng`` (stream 1) supplies Gaussian draws. A
    benchmark that does not use one of them leaves it untouched.
    """
    if name not in BENCHMARKS:
        raise ValueError(f"unknown benchmark {name!r}")
    burn, samples = int(cfg["burn"]), int(cfg["samples"])
    if burn < 0 or samples < 1:
        raise ValueError("burn must be non-negative and samples positive")
    total = burn + samples

    if name == "iid":
        path = noise_rng.standard_normal(total + 1)
    elif name == "ar1":
        path = _ar1_path(float(cfg["ar_gain"]), total, initial_rng, noise_rng)
    elif name == "sine":
        period = float(cfg["period"])
        if not period > 0:
            raise ValueError("sine period must be positive")
        phase = initial_rng.uniform(0.0, 2.0 * math.pi)
        path = np.sin(2.0 * math.pi * np.arange(total + 1) / period + phase)
    elif name == "logistic_chaotic":
        uniform = initial_rng.uniform(0.0, 1.0)
        path = _logistic_path(float(cfg["chaotic_r"]), math.sin(math.pi * uniform) ** 2, total)
    else:
        path = _logistic_path(float(cfg["cycle_r"]), initial_rng.uniform(0.0, 1.0), total)
    return path[burn + 1 :]


def _spectrum_error(original: np.ndarray, candidate: np.ndarray) -> float:
    target = _centered_magnitudes(original)
    denominator = float(np.linalg.norm(target))
    if not (math.isfinite(denominator) and denominator > 0):
        raise ValueError("original centred spectrum is zero or non-finite")
    error = float(np.linalg.norm(_centered_magnitudes(candidate) - target) / denominator)
    if not math.isfinite(error):
        raise ValueError("spectrum error is non-finite")
    return error


def phase_surrogate(x: np.ndarray, rng: np.random.Generator) -> tuple[np.ndarray, float]:
    """Return ``(surrogate, relative_error)`` for a phase-randomised surrogate of ``x``.

    The DC bin and, for even lengths, the Nyquist bin are kept. Every other rFFT bin
    keeps its magnitude and receives an independent uniform phase. ``relative_error``
    is the relative L2 difference between centred rFFT magnitudes of ``x`` and the
    surrogate, normalised by the norm of the original centred magnitudes.
    """
    series = _finite_series(x, min_size=2)
    spectrum = np.fft.rfft(series)
    free = np.arange(1, spectrum.size)
    if series.size % 2 == 0:
        free = free[:-1]  # the last rFFT bin is Nyquist for even lengths
    phases = rng.uniform(0.0, 2.0 * math.pi, size=free.size)
    randomised = spectrum.copy()
    randomised[free] = np.abs(spectrum[free]) * np.exp(1j * phases)
    surrogate = np.fft.irfft(randomised, n=series.size)
    return surrogate, _spectrum_error(series, surrogate)


def raw_recurrence(x: np.ndarray, y: np.ndarray, *, length: int, epsilon: float) -> Recurrence:
    """Sustained cross-run recurrence on native amplitudes, same counting as ``recurrence``.

    A start pair is close when ``|x_i - y_j| <= epsilon`` in native units. ``K``,
    ``exact`` and ``S`` follow the rank-space definitions. A raw close-start failure is
    reported as invalid with reason ``"no close starts"``, not as zero recurrence.
    """
    a, b, length, eps = _checked_pair(x, y, length, epsilon)
    reason = _invalid_reason(a, b, length)
    if reason is not None:
        return Recurrence(None, None, None, None, False, reason)
    starts = a.size - length + 1
    close_all = np.abs(a[:, None] - b[None, :]) <= eps
    sustained = _all_offsets(close_all, starts, length)
    exact = sustained & _all_offsets(a[:, None] == b[None, :], starts, length)
    d = int(close_all[:starts, :starts].sum())
    if d == 0:
        return Recurrence(0, 0, 0, None, False, "no close starts")
    k = int(sustained.sum())
    return Recurrence(d, k, int(exact.sum()), k / d, True, None)


def _pearson(a: np.ndarray, b: np.ndarray) -> float:
    ac = a - a.mean()
    bc = b - b.mean()
    denominator = math.sqrt(float(ac @ ac) * float(bc @ bc))
    if not (math.isfinite(denominator) and denominator > 0):
        raise ValueError("correlation undefined for a constant window")
    return float(ac @ bc) / denominator


def _holdout_mse(design: np.ndarray, target: np.ndarray, n_train: int, ridge: float) -> float:
    """Ridge fit on the first ``n_train`` rows (intercept unpenalised); MSE on the rest."""
    columns = design.shape[1]
    penalty_rows = math.sqrt(n_train * ridge) * np.eye(columns)[1:]
    fit_x = np.vstack([design[:n_train], penalty_rows])
    fit_y = np.concatenate([target[:n_train], np.zeros(columns - 1)])
    beta = np.linalg.lstsq(fit_x, fit_y, rcond=None)[0]
    residual = target[n_train:] - design[n_train:] @ beta
    mse = float(np.mean(residual * residual))
    if not math.isfinite(mse):
        raise ValueError("holdout MSE is non-finite")
    return mse


def _prediction_gain(series: np.ndarray, ridge: float) -> tuple[float | None, bool]:
    """Return ``(gain, floor)`` for one-step prediction from the two previous values.

    Standardisation uses the mean and population SD of the first half of the trace,
    ``series[: N // 2]``, which lies entirely before the holdout targets' own values.
    Targets are rows ``t = 2 .. N-1``; the first ``(N-2) // 2`` rows train, the rest test.
    """
    n = series.size
    head = series[: n // 2]
    sd_head = float(head.std())
    if not (math.isfinite(sd_head) and sd_head > 0):
        raise ValueError("first-half SD must be positive and finite")
    z = (series - float(head.mean())) / sd_head
    rows = n - 2
    n_train = rows // 2
    if n_train < _CUBIC_COLUMNS:
        raise ValueError("too few samples for the prediction fit")

    lag1 = z[1:-1]
    lag2 = z[:-2]
    target = z[2:]
    linear = np.column_stack([np.ones(rows), lag1, lag2])
    cubic = np.column_stack(
        [
            linear,
            lag1**2,
            lag1 * lag2,
            lag2**2,
            lag1**3,
            lag1**2 * lag2,
            lag1 * lag2**2,
            lag2**3,
        ]
    )
    mse_linear = _holdout_mse(linear, target, n_train, ridge)
    if mse_linear <= PREDICTION_FLOOR:
        return None, True
    mse_cubic = _holdout_mse(cubic, target, n_train, ridge)
    return 1.0 - mse_cubic / mse_linear, False


def trace_metrics(x: np.ndarray, cfg: Mapping) -> dict:
    """Return ``sd``, ``lag1``, ``peak``, ``gain`` and ``floor`` for one retained trace.

    ``sd`` is the population SD of the whole trace. ``lag1`` is the Pearson correlation
    at lag one. ``peak`` is the maximum Pearson correlation over lags
    ``peak_lag_min .. peak_lag_max``. ``gain`` is ``1 - MSE_cubic / MSE_linear`` on the
    held-out rows, or ``None`` when ``floor`` is true (linear holdout MSE at or below
    :data:`PREDICTION_FLOOR` in standardised units). Raises ``ValueError`` for invalid
    traces: non-finite, constant, too short or with undefined correlations.
    """
    series = _finite_series(x, min_size=3)
    n = series.size
    lag_min, lag_max = int(cfg["peak_lag_min"]), int(cfg["peak_lag_max"])
    if not 1 <= lag_min <= lag_max < n - 1:
        raise ValueError("peak lags must satisfy 1 <= min <= max < N-1")
    sd = float(series.std())
    if not (math.isfinite(sd) and sd > 0):
        raise ValueError("constant trace has no lagged correlation")
    lag1 = _pearson(series[:-1], series[1:])
    peak = max(_pearson(series[:-k], series[k:]) for k in range(lag_min, lag_max + 1))
    gain, floor = _prediction_gain(series, float(cfg["ridge"]))
    return {"sd": sd, "lag1": lag1, "peak": peak, "gain": gain, "floor": floor}


def logistic_diagnostic(x: np.ndarray, r: float) -> dict:
    """Return ``exponent`` and ``lag4_residual`` for a logistic trace with rate ``r``.

    ``exponent`` is the mean of ``log|r (1 - 2 x_t)|`` over the retained states, the
    orbit average of the log absolute derivative. ``lag4_residual`` is the maximum
    absolute difference between values four steps apart. Raises ``ValueError`` if the
    exponent is non-finite (for example, a state at the critical point ``x = 1/2``).
    """
    series = _finite_series(x, min_size=_LAG_FOUR + 1)
    rate = float(r)
    if not (math.isfinite(rate) and rate > 0):
        raise ValueError("logistic rate must be positive and finite")
    with np.errstate(divide="ignore"):
        exponent = float(np.mean(np.log(np.abs(rate * (1.0 - 2.0 * series)))))
    if not math.isfinite(exponent):
        raise ValueError("logistic exponent is non-finite")
    residual = float(np.max(np.abs(series[_LAG_FOUR:] - series[:-_LAG_FOUR])))
    return {"exponent": exponent, "lag4_residual": residual}


def impulse(cfg: Mapping, params: Mapping) -> tuple[dict, np.ndarray]:
    """Deterministic impulse responses from ``x = h = 0`` at each configured amplitude.

    The impulse is the forcing at the first step, so the first arriving state is
    ``tanh(amplitude)``. Returns ``(summary, trajectories)``. ``trajectories`` has shape
    ``(2, impulse_steps + 1)`` with index 0 the zero initial state. Summary fields:

    - ``radius``: spectral radius of the origin Jacobian ``[[g, -b], [alpha, 1-alpha]]``.
    - ``complex``: True iff its eigenvalues are a complex-conjugate pair.
    - ``sign_changes``: per amplitude, strict sign changes among arriving states with
      ``|x| >= 1e-8``.
    - ``early_rms`` and ``late_rms``: per amplitude, RMS of the first and last quarter
      of the arriving states.
    - ``normalized_difference``: RMS over arriving states of
      ``x_1 / a_1 - x_2 / a_2``, the difference between the responses per unit input.
    """
    g, b, alpha = float(params["g"]), float(params["b"]), float(params["alpha"])
    if not all(math.isfinite(v) for v in (g, b, alpha)):
        raise ValueError("impulse parameters must be finite")
    steps = int(cfg["impulse_steps"])
    if steps < 4:
        raise ValueError("impulse_steps must be at least 4")
    amplitudes = [float(a) for a in cfg["impulse_amplitudes"]]
    if len(amplitudes) != 2 or not all(math.isfinite(a) and a != 0.0 for a in amplitudes):
        raise ValueError("impulse needs exactly two finite, nonzero amplitudes")

    trajectories = np.empty((2, steps + 1), dtype=np.float64)
    for index, amplitude in enumerate(amplitudes):
        forcing = np.zeros(steps, dtype=np.float64)
        forcing[0] = amplitude
        trajectories[index], _ = simulate(0.0, 0.0, forcing, g=g, b=b, alpha=alpha)
    arrivals = trajectories[:, 1:]

    quarter = steps // 4
    kept = [row[np.abs(row) >= _SIGN_TOLERANCE] for row in arrivals]
    sign_changes = [
        int(np.count_nonzero(np.sign(values[1:]) * np.sign(values[:-1]) < 0)) for values in kept
    ]
    early = [float(np.sqrt(np.mean(row[:quarter] ** 2))) for row in arrivals]
    late = [float(np.sqrt(np.mean(row[-quarter:] ** 2))) for row in arrivals]
    per_unit = arrivals[0] / amplitudes[0] - arrivals[1] / amplitudes[1]

    trace = g + (1.0 - alpha)
    determinant = g * (1.0 - alpha) + b * alpha
    summary = {
        "radius": linear_spectral_radius(g, b, alpha),
        "complex": bool(trace * trace - 4.0 * determinant < 0.0),
        "sign_changes": sign_changes,
        "early_rms": early,
        "late_rms": late,
        "normalized_difference": float(np.sqrt(np.mean(per_unit * per_unit))),
    }
    return summary, trajectories
