"""Imposed one-state update with a geometric memory and its identity-response control.

With forcing e[t] supplied by the caller (sigma * z[t] in the experiment):

    u[t]   = g*x[t] - b*h[t] + e[t]
    x[t+1] = tanh(u[t])            (linear control: x[t+1] = u[t])
    h[t+1] = (1-alpha)*h[t] + alpha*x[t]

Both right-hand sides read the old state. h is a geometric-kernel memory of past x:

    h[t] = (1-alpha)**t * h[0] + alpha * sum_{k<t} (1-alpha)**(t-1-k) * x[k]

so the contribution of each past sample decays by a factor of (1-alpha) per step.
Feedback sign (b >= 0 subtracts memory) and the decay rate are imposed, not
learned. tanh keeps x in [-1, 1]; for x and h initially in that interval, the
nonlinear update keeps h there too by convex combination. The equations do not
adapt their own architecture.
"""

from __future__ import annotations

import numpy as np

__all__ = ["simulate", "linear_spectral_radius"]


def simulate(
    x0: float,
    h0: float,
    forcing: np.ndarray,
    *,
    g: float,
    b: float,
    alpha: float,
    linear: bool = False,
) -> tuple[np.ndarray, np.ndarray]:
    """Return ``(x, h)``, each of length ``len(forcing) + 1``, index 0 holding the initial state.

    Pure loop into preallocated arrays. Non-finite inputs propagate; they are not
    rejected here so the caller can record them as invalid analyses.
    """
    e = np.asarray(forcing, dtype=np.float64)
    if e.ndim != 1:
        raise ValueError("forcing must be one-dimensional")
    steps = e.shape[0]
    x = np.empty(steps + 1, dtype=np.float64)
    h = np.empty(steps + 1, dtype=np.float64)
    x[0] = x0
    h[0] = h0
    for t in range(steps):
        u = g * x[t] - b * h[t] + e[t]
        x[t + 1] = u if linear else np.tanh(u)
        h[t + 1] = (1.0 - alpha) * h[t] + alpha * x[t]
    return x, h


def linear_spectral_radius(g: float, b: float, alpha: float) -> float:
    """Spectral radius of the homogeneous linear map (x, h) -> (g*x - b*h, alpha*x + (1-alpha)*h).

    Stability of the identity-response control requires a value below 1. A value
    below 1 does not preclude oscillatory autocorrelation.
    """
    matrix = np.array([[g, -b], [alpha, 1.0 - alpha]], dtype=np.float64)
    return float(np.max(np.abs(np.linalg.eigvals(matrix))))
