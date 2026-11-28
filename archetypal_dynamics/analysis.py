"""Sustained cross-run recurrence, IAAFT surrogates and the frozen decision primitives.

Recurrence works on empirical midrank quantiles of each retained series, so a match
means similar relative state, not similar raw amplitude. Exact raw equality is
counted separately and only among sustained windows.
"""

from __future__ import annotations

import math
from fractions import Fraction
from typing import NamedTuple, Sequence

import numpy as np

__all__ = [
    "Recurrence",
    "midranks",
    "recurrence",
    "recurrence_matrices",
    "iaaft",
    "WILSON_Z",
    "wilson_interval",
    "sign_test_tail",
    "margin_exceeded",
    "error_gate",
    "joint_decision",
    "INCONCLUSIVE",
    "SUPPORTED",
    "NOT_SUPPORTED",
]

WILSON_Z = 1.959963984540054

INCONCLUSIVE = "inconclusive"
SUPPORTED = "supported"
NOT_SUPPORTED = "not supported"


class Recurrence(NamedTuple):
    """Recurrence counts for one pair of series.

    Invalid analyses carry ``None`` for counts and score. ``D == 0`` is a valid
    analysis with ``S = None`` and reason ``"no close starts"``.
    """

    D: int | None
    K: int | None
    exact: int | None
    S: float | None
    valid: bool
    reason: str | None


def midranks(x: np.ndarray) -> np.ndarray:
    """Empirical midrank quantiles ``(average_one_based_rank - 0.5) / N``.

    Tied values share the average of their ranks, so the output does not depend on
    how ties are ordered internally.
    """
    values = np.asarray(x, dtype=np.float64)
    if values.ndim != 1 or values.size == 0:
        raise ValueError("midranks needs a non-empty one-dimensional series")
    if not np.all(np.isfinite(values)):
        raise ValueError("midranks needs finite values")
    n = values.size
    order = np.argsort(values, kind="stable")
    ranked = values[order]
    edges = np.r_[0, 1 + np.flatnonzero(ranked[1:] != ranked[:-1]), n]
    quantiles = np.empty(n, dtype=np.float64)
    quantiles[order] = np.repeat((edges[:-1] + edges[1:]) / (2 * n), np.diff(edges))
    return quantiles


def _checked_pair(
    x: np.ndarray, y: np.ndarray, length: int, epsilon: float
) -> tuple[np.ndarray, np.ndarray, int, float]:
    a = np.asarray(x, dtype=np.float64)
    b = np.asarray(y, dtype=np.float64)
    if a.ndim != 1 or a.shape != b.shape:
        raise ValueError("x and y must be one-dimensional series of equal length")
    if isinstance(length, bool) or not isinstance(length, (int, np.integer)) or length < 1:
        raise ValueError("length must be a positive integer")
    eps = float(epsilon)
    if not math.isfinite(eps) or eps < 0:
        raise ValueError("epsilon must be a finite non-negative number")
    return a, b, int(length), eps


def _invalid_reason(a: np.ndarray, b: np.ndarray, length: int) -> str | None:
    if a.size < length:
        return "insufficient samples"
    if not (np.all(np.isfinite(a)) and np.all(np.isfinite(b))):
        return "nonfinite trace"
    if np.all(a == a[0]) or np.all(b == b[0]):
        return "constant trace"
    return None


def _all_offsets(matrix: np.ndarray, starts: int, length: int) -> np.ndarray:
    """Intersect the start-shifted slices for offsets 0..length-1."""
    out = matrix[:starts, :starts].copy()
    for offset in range(1, length):
        out &= matrix[offset : offset + starts, offset : offset + starts]
    return out


def _matrices(
    a: np.ndarray, b: np.ndarray, length: int, epsilon: float
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    starts = a.size - length + 1
    close_all = np.abs(midranks(a)[:, None] - midranks(b)[None, :]) <= epsilon
    raw_all = a[:, None] == b[None, :]
    sustained = _all_offsets(close_all, starts, length)
    exact = sustained & _all_offsets(raw_all, starts, length)
    return close_all[:starts, :starts], sustained, exact


def recurrence_matrices(
    x: np.ndarray, y: np.ndarray, *, length: int, epsilon: float
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return ``(close, sustained, exact_windows)`` boolean matrices over start pairs.

    Shapes are ``(N - length + 1, N - length + 1)``. ``sustained`` is close at every
    offset. ``exact_windows`` is sustained and raw-identical at every offset. Raises
    ``ValueError`` for invalid inputs; use :func:`recurrence` to get a reason instead.
    """
    a, b, length, eps = _checked_pair(x, y, length, epsilon)
    reason = _invalid_reason(a, b, length)
    if reason is not None:
        raise ValueError(reason)
    return _matrices(a, b, length, eps)


def recurrence(x: np.ndarray, y: np.ndarray, *, length: int, epsilon: float) -> Recurrence:
    """Score sustained cross-run recurrence of two retained series.

    ``D`` counts close start pairs. ``K`` counts those close at every offset.
    ``exact`` counts those among ``K`` whose raw windows are identical. ``S = K / D``.
    """
    a, b, length, eps = _checked_pair(x, y, length, epsilon)
    reason = _invalid_reason(a, b, length)
    if reason is not None:
        return Recurrence(None, None, None, None, False, reason)
    close, sustained, exact = _matrices(a, b, length, eps)
    d = int(close.sum())
    if d == 0:
        return Recurrence(0, 0, 0, None, False, "no close starts")
    k = int(sustained.sum())
    return Recurrence(d, k, int(exact.sum()), k / d, True, None)


def _centered_magnitudes(values: np.ndarray) -> np.ndarray:
    return np.abs(np.fft.rfft(values - values.mean()))


def iaaft(
    x: np.ndarray, rng: np.random.Generator, *, max_iter: int
) -> tuple[np.ndarray, int, float]:
    """Iterative amplitude-adjusted Fourier transform surrogate of ``x``.

    Returns ``(surrogate, iterations, spectrum_error)``. The surrogate is a permutation
    of ``x``, so its sorted samples match exactly. ``spectrum_error`` is the relative L2
    difference between centered rFFT magnitudes, normalised by the original magnitudes.
    The loop stops when the projected rank permutation is unchanged or at ``max_iter``.
    Raises ``ValueError`` for invalid input or a non-finite or zero-norm spectrum.
    """
    series = np.asarray(x, dtype=np.float64)
    if series.ndim != 1 or series.size < 2:
        raise ValueError("iaaft needs a one-dimensional series of at least two samples")
    if not np.all(np.isfinite(series)):
        raise ValueError("iaaft input must be finite")
    if np.all(series == series[0]):
        raise ValueError("iaaft input must not be constant")
    if isinstance(max_iter, bool) or not isinstance(max_iter, (int, np.integer)) or max_iter < 1:
        raise ValueError("max_iter must be a positive integer")

    centered_target = _centered_magnitudes(series)
    denominator = float(np.linalg.norm(centered_target))
    if not (math.isfinite(denominator) and denominator > 0):
        raise ValueError("iaaft spectral norm is zero or non-finite")
    target = np.abs(np.fft.rfft(series))
    if not np.isfinite(target).all():
        raise ValueError("iaaft projection spectrum is non-finite")

    sorted_values = np.sort(series)
    current = rng.permutation(series)
    previous_perm: np.ndarray | None = None
    best: np.ndarray | None = None
    best_error = math.inf
    iterations = 0

    for _ in range(int(max_iter)):
        iterations += 1
        spectrum = np.fft.rfft(current)
        magnitude = np.abs(spectrum)
        phase = np.ones_like(spectrum)
        nonzero = magnitude > 0
        phase[nonzero] = spectrum[nonzero] / magnitude[nonzero]
        projected = np.fft.irfft(target * phase, n=series.size)
        perm = np.argsort(projected, kind="stable")

        candidate = np.empty_like(sorted_values)
        candidate[perm] = sorted_values
        error = float(np.linalg.norm(_centered_magnitudes(candidate) - centered_target) / denominator)
        if not math.isfinite(error):
            raise ValueError("iaaft spectrum error is non-finite")
        if error < best_error:
            best, best_error = candidate, error

        if previous_perm is not None and np.array_equal(perm, previous_perm):
            break
        previous_perm = perm
        current = candidate

    assert best is not None  # max_iter >= 1 guarantees one candidate
    return best, iterations, best_error


def wilson_interval(successes: int, trials: int) -> tuple[float, float]:
    """Two-sided 95% Wilson score interval for a proportion. Descriptive only."""
    if isinstance(trials, bool) or trials < 1 or not 0 <= successes <= trials:
        raise ValueError("wilson_interval needs 0 <= successes <= trials and trials >= 1")
    n = float(trials)
    p = successes / n
    z2 = WILSON_Z * WILSON_Z
    denominator = 1.0 + z2 / n
    centre = (p + z2 / (2.0 * n)) / denominator
    half = WILSON_Z * math.sqrt(p * (1.0 - p) / n + z2 / (4.0 * n * n)) / denominator
    return max(0.0, centre - half), min(1.0, centre + half)


def sign_test_tail(successes: int, pairs: int) -> float:
    """Exact one-sided tail ``P(X >= successes)`` for ``X ~ Binomial(pairs, 1/2)``."""
    if isinstance(pairs, bool) or pairs < 1 or not 0 <= successes <= pairs:
        raise ValueError("sign_test_tail needs 0 <= successes <= pairs and pairs >= 1")
    return sum(math.comb(pairs, j) for j in range(successes, pairs + 1)) / 2**pairs


def margin_exceeded(
    full_successes: int,
    full_trials: int,
    control_successes: int,
    control_trials: int,
    margin: Fraction | str,
) -> bool:
    """True iff ``Kf/Df - Kc/Dc > margin`` in exact arithmetic.

    ``margin`` must be a :class:`~fractions.Fraction` or a decimal string such as
    ``"0.02"`` taken from the JSON token. A float is rejected because it cannot
    represent the decimal exactly.
    """
    if isinstance(margin, float):
        raise TypeError("margin must be a Fraction or decimal string, not a float")
    m = Fraction(margin)
    if full_trials < 1 or control_trials < 1:
        raise ValueError("margin_exceeded needs positive denominators")
    # With m/n reduced: Kf/Df - Kc/Dc > m/n  <=>  n*(Kf*Dc - Kc*Df) > m*Df*Dc.
    n, numerator = m.denominator, m.numerator
    return n * (full_successes * control_trials - control_successes * full_trials) > (
        numerator * full_trials * control_trials
    )


def error_gate(errors: Sequence[float | None], max_error: float) -> bool:
    """True iff there is at least one error and every error is finite and <= max_error.

    Missing (``None``) or non-finite errors fail the gate.
    """
    if len(errors) == 0:
        return False
    for error in errors:
        if error is None or not math.isfinite(error) or error > max_error:
            return False
    return True


def joint_decision(
    *,
    baseline_valid: bool,
    gate_passed: bool,
    tails: Sequence[float | None],
    k_exceeds_exact_all: bool,
    test_level: float,
) -> str:
    """Joint decision for the frozen prediction.

    ``inconclusive`` if any baseline analysis is invalid or the surrogate gate fails.
    Otherwise ``supported`` requires every tail at or below ``test_level`` and
    ``K > exact`` for every full-model baseline pair.
    """
    if not baseline_valid or not gate_passed:
        return INCONCLUSIVE
    tails_ok = all(t is not None and t <= test_level for t in tails)
    if tails_ok and k_exceeds_exact_all:
        return SUPPORTED
    return NOT_SUPPORTED
