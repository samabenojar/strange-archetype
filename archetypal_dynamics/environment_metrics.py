"""Full-state geometry and independent-pair measurements for Milestone 1E."""
from fractions import Fraction

import numpy as np

from .analysis import margin_exceeded, sign_test_tail, wilson_interval


class Polygon:
    """Closed polygon in physical coordinates; distance includes segment interiors."""

    def __init__(self, vertices):
        self.vertices = np.asarray(vertices, dtype=np.float64)
        if (self.vertices.ndim != 2 or self.vertices.shape[1] != 2 or len(self.vertices) < 3
                or not np.isfinite(self.vertices).all()):
            raise ValueError('expected at least three finite two-dimensional vertices')
        self.edges = np.roll(self.vertices, -1, axis=0) - self.vertices
        self.edge_norm2 = (self.edges**2).sum(axis=1)
        if np.any(self.edge_norm2 <= 0):
            raise ValueError('zero-length polygon segment')

    def distances(self, states):
        states = np.asarray(states, dtype=np.float64)
        if states.ndim != 2 or states.shape[1] != 2 or not np.isfinite(states).all():
            raise ValueError('expected finite (x,h) states')
        out = np.empty(len(states))
        u, v = self.edges.T
        for first in range(0, len(states), 128):
            x, h = states[first:first+128].T
            dx = x[:, None] - self.vertices[:, 0]
            dh = h[:, None] - self.vertices[:, 1]
            t = np.clip((dx*u + dh*v) / self.edge_norm2, 0, 1)
            dx -= u*t
            dh -= v*t
            dx **= 2
            dh **= 2
            out[first:first+len(x)] = np.sqrt((dx+dh).min(axis=1))
        return out


def durable_return(distance, tolerance, hold):
    """Earliest post-impulse arrival remaining in tolerance through the horizon."""
    last_outside = np.flatnonzero(distance[1:] > tolerance)
    first = int(last_outside[-1]) + 2 if last_outside.size else 1
    return first if len(distance) - first >= hold else None


def total_variation(a, b):
    return float(np.abs(a-b).sum()/2)


def geometry_counts(distance, phase, cfg):
    sectors = cfg['sectors']
    sector = (np.floor((phase % (2*np.pi)) * (sectors/(2*np.pi))).astype(int)) % sectors
    band = (distance > cfg['tight_tube']).astype(int) + (distance > cfg['primary_tube'])
    counts = np.bincount(sector*3 + band, minlength=sectors*3).reshape(sectors, 3)
    return counts


def geometry_record(distance, counts, half_tv):
    quantiles = np.quantile(distance, [.1, .5, .9])
    sector_mass = counts[:, :2].sum(axis=1)/counts.sum()
    return dict(distance_q=quantiles.tolist(), tight_occupancy=float(counts[:, 0].sum()/counts.sum()),
                occupancy=float(sector_mass.sum()), sector_mass=sector_mass.tolist(),
                joint_counts=counts.tolist(), half_tv=half_tv)


def temporal_record(states, lag, horizon, radius):
    x = states[:, 0] - states[:, 0].mean()
    norm = np.linalg.norm(x)
    # Avoid an underflowing variance denominator on decayed deterministic controls.
    if norm > 0:
        x /= norm
    acf = [float(x[i:] @ x[:-i]) if norm > 0 else None for i in range(1, horizon+1)]
    diff = states[lag:] - states[:-lag]
    return dict(return_fraction=float(np.mean(np.sum(diff**2, axis=1) <= radius**2)), acf=acf)


def peak_return_excess(states, shuffled, lags, radius_factor):
    """Max ordered-minus-permuted return fraction at trace-relative scale and its lag."""
    centered = states - states.mean(axis=0)
    variance = float(np.sum(centered**2)/len(states))
    if not np.isfinite(variance) or variance <= 0:
        return None, None
    radius2 = radius_factor**2*variance
    peak, peak_lag = None, None
    for lag in lags:
        ordered = states[lag:] - states[:-lag]
        permuted = shuffled[lag:] - shuffled[:-lag]
        count = (int(np.count_nonzero(np.sum(ordered**2, axis=1) <= radius2))
                 - int(np.count_nonzero(np.sum(permuted**2, axis=1) <= radius2)))
        excess = Fraction(count, len(states)-lag)
        if peak is None or excess > peak:
            peak, peak_lag = excess, lag
    return peak, peak_lag


def pair_flags(counts, excesses, cfg):
    """Two members per condition in candidate, baseline, linear, ablated order."""
    candidate = counts[0]
    answer = dict(B=None, C=None, baseline=None, linear=None, ablated=None)
    if any(v is None for v in candidate):
        return answer, None, {}
    n = cfg['samples']
    candidate_mass = [row[:, :2].sum(axis=1) for row in candidate]
    answer['B'] = all(float(m.sum()/n) > cfg['min_tube_occupancy']
                      and np.all(m/n >= cfg['min_sector_mass']) for m in candidate_mass)
    tv = total_variation(*candidate) / n
    answer['C'] = tv <= cfg['history_tv_max']
    deltas = {}
    kc = int(sum(m.sum() for m in candidate_mass))
    for i, (label, pair) in enumerate(zip(('baseline', 'linear', 'ablated'), counts[1:], strict=True), 1):
        geom_pass = None
        if all(v is not None for v in pair):
            k = int(sum(m[:, :2].sum() for m in pair))
            deltas[f'delta_{label}'] = (kc-k)/(2*n)
            geom_pass = margin_exceeded(kc, 2*n, k, 2*n, Fraction(cfg['control_margin']))
        deltas[f'geometry_pass_{label}'] = geom_pass
        if all(v is not None for v in (*excesses[0], *excesses[i])):
            diff = (sum(excesses[0])-sum(excesses[i]))/2
            time_pass = diff > Fraction(cfg['temporal_control_margin'])
            deltas[f'temporal_delta_{label}'] = float(diff)
            deltas[f'temporal_pass_{label}'] = time_pass
            if geom_pass is not None:
                answer[label] = geom_pass and time_pass
    return answer, tv, deltas


def pair_decision(flags, level, *, valid=True):
    n = len(flags)
    observed = sum(bool(flag) for flag in flags if flag is not None)
    usable = sum(flag is not None for flag in flags)
    record = dict(status='inconclusive', successes=observed, pairs=n, usable=usable, interval=None, tail=None)
    if valid and n and usable == n:
        tail = sign_test_tail(observed, n)
        record.update(status='supported' if tail <= level else 'unsupported',
                      interval=wilson_interval(observed, n), tail=tail)
    return record
