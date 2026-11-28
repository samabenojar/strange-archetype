"""Milestone 1F secondary sweep over the frozen gains and noise levels.

Each gain/noise cell combines two descriptive parts:

* a natural run of the original nonlinear map from the initial box, with origin spectrum,
  modal RMS (whole run and each half), origin occupancy, amplitude-band occupancy and
  circular phase dispersion at the frozen lags;
* the anchor challenge driven by independent secondary innovations.

Natural starts and innovations are shared across cells within a replicate. Challenge
innovations are shared across cells within a replicate and phase. The applied forcing is
``noise * innovations``, so the archived base innovations and noise grid reproduce every
cell exactly.

A cell that cannot be computed is kept as an invalid row with its reason, and the rest of
the sweep is still reported. Phase dispersion uses only intervals whose two endpoint radii
exceed ``phase_radius_floor_relative * mean_radius`` (strictly), as the protocol states;
empty lags are reported as None rather than as zero.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from archetypal_dynamics.discrimination_core import (
    challenge,
    challenge_drives,
    evolve,
    rng,
    unique_drives,
)
from archetypal_dynamics.geometry_math import eigenvalues, to_modal

__all__ = ['run_sweep']

NATURAL_COHORT = 2
CHALLENGE_COHORT = 3
ARCHIVE = 'sweep.npz'
ROW_KEYS = (
    'gain', 'sigma', 'valid', 'reason', 'pole_real', 'pole_imag', 'pole_modulus',
    'modal_rms', 'first_rms', 'second_rms', 'origin_fraction', 'band_fraction',
    'phase_dispersion', 'phase_valid', 'challenge_inward', 'challenge_outward',
    'challenge_asymmetry', 'challenge_shadow_band_fraction',
)


def _lags(cfg):
    return [int(lag) for lag in cfg['secondary']['phase_lags']]


def _number(value):
    value = float(value)
    return value if math.isfinite(value) else None


def _series(values):
    return np.array([np.nan if v is None else v for v in values], dtype=np.float64)


def _natural_drives(cfg, replicates):
    s = cfg['secondary']
    box = s['initial_box']
    starts = np.stack([rng(cfg, NATURAL_COHORT, r, 0, 0).uniform(-box, box, 2)
                       for r in range(replicates)])
    innovations = np.stack([rng(cfg, NATURAL_COHORT, r, 0, 1).standard_normal(s['burn'] + s['samples'])
                            for r in range(replicates)])
    if not unique_drives(innovations):
        raise ValueError('natural innovations are not finite and unique')
    seeds = np.array([[[cfg['seed'], NATURAL_COHORT, r, 0, stream] for stream in (0, 1)]
                      for r in range(replicates)], dtype=np.int64)
    return starts, innovations, seeds


def _challenge_drives(cfg, replicates):
    innovations = challenge_drives(cfg, CHALLENGE_COHORT, replicates)
    if not unique_drives(innovations):
        raise ValueError('sweep challenge innovations are not finite and unique')
    phases = innovations.shape[1]
    seeds = np.array([[[cfg['seed'], CHALLENGE_COHORT, r, p, 1] for p in range(phases)]
                      for r in range(replicates)], dtype=np.int64)
    return innovations, seeds


def _natural(cfg, anchor, starts, innovations, sigma, params):
    """Per-run natural-run summaries; arrivals are the retained samples after burn-in."""
    s = cfg['secondary']
    lags = _lags(cfg)
    states = evolve(starts, sigma*innovations, params, burn=s['burn'])[:, 1:]
    if not np.isfinite(states).all():
        raise ValueError('nonfinite natural states')
    z = to_modal(states, anchor.q)
    radius = np.abs(z)
    phase = np.angle(z)
    lo, hi = cfg['calibration']['support_ratio_band']
    amplitude = anchor.amplitude(z)
    band = (amplitude >= lo) & (amplitude <= hi)
    origin = radius <= s['origin_radius_relative']*anchor.mean_radius
    squared = radius**2
    half = s['samples']//2
    floor = s['phase_radius_floor_relative']*anchor.mean_radius
    resultant = np.zeros((len(starts), len(lags)), dtype=np.complex128)
    count = np.zeros((len(starts), len(lags)), dtype=np.int64)
    for i, lag in enumerate(lags):
        valid = (radius[:, :-lag] > floor) & (radius[:, lag:] > floor)
        turn = np.exp(1j*(phase[:, lag:]-phase[:, :-lag]))
        resultant[:, i] = np.where(valid, turn, 0).sum(axis=1)
        count[:, i] = valid.sum(axis=1)
    return dict(modal_ms=squared.mean(axis=1), first_ms=squared[:, :half].mean(axis=1),
                second_ms=squared[:, half:].mean(axis=1), origin=origin.mean(axis=1),
                band=band.mean(axis=1), resultant=resultant, count=count)


def _cell(cfg, anchor, natural_drive, challenge_innovations, gain, sigma, prefix):
    s = cfg['secondary']
    lags = _lags(cfg)
    samples = s['samples']
    starts, innovations = natural_drive
    params = dict(g=float(gain), b=float(cfg['model']['b']), alpha=float(cfg['model']['alpha']))
    reasons, arrays = [], {}
    row = {key: None for key in ROW_KEYS}
    row.update(gain=float(gain), sigma=float(sigma))

    pole = eigenvalues(float(gain), cfg['model'])[0]
    row.update(pole_real=_number(pole.real), pole_imag=_number(pole.imag), pole_modulus=_number(abs(pole)))

    try:
        natural = _natural(cfg, anchor, starts, innovations, sigma, params)
    except ValueError as exc:
        natural = None
        reasons.append(f'natural: {exc}')
    if natural is not None:
        runs = len(starts)
        count = natural['count'].sum(axis=0)
        total = natural['resultant'].sum(axis=0)
        row.update(
            modal_rms=_number(np.sqrt(natural['modal_ms'].mean())),
            first_rms=_number(np.sqrt(natural['first_ms'].mean())),
            second_rms=_number(np.sqrt(natural['second_ms'].mean())),
            origin_fraction=_number(natural['origin'].mean()),
            band_fraction=_number(natural['band'].mean()),
            phase_dispersion=[_number(1-abs(t/n)) if n else None for t, n in zip(total, count, strict=True)],
            phase_valid=[_number(n/(runs*(samples-lag))) for n, lag in zip(count, lags, strict=True)],
        )
        arrays.update({f'{prefix}_natural_{key}': value for key, value in natural.items()})

    try:
        _, summary, block_scores = challenge(anchor, challenge_innovations, params, sigma, cfg)
    except ValueError as exc:
        reasons.append(f'challenge: {exc}')
    else:
        primary = summary['windows'][0]
        row.update(challenge_inward=_number(primary['inward']),
                   challenge_outward=_number(primary['outward']),
                   challenge_asymmetry=_number(primary['asymmetry']),
                   challenge_shadow_band_fraction=_number(summary['shadow_band_fraction']))
        arrays[f'{prefix}_challenge_block_scores'] = block_scores
        arrays[f'{prefix}_challenge_windows'] = np.array(
            [[w['first'], w['last'], w['inward'], w['outward'], w['asymmetry']] for w in summary['windows']],
            dtype=np.float64)
        arrays.update({f'{prefix}_challenge_{key}': _series(values)
                       for key, values in summary['curves'].items()})

    row.update(valid=not reasons, reason='; '.join(reasons) or None)
    return row, arrays


def run_sweep(cfg, anchor, out):
    """Run the secondary sweep, archive replay inputs and per-cell arrays, and return one row per cell."""
    s = cfg['secondary']
    lags = _lags(cfg)
    if any(not 0 < lag < s['samples'] for lag in lags):
        raise ValueError('phase lags must lie in (0, samples)')
    out = Path(out)
    path = out/ARCHIVE
    if path.exists():
        raise FileExistsError(f'refusing to overwrite {path}')

    natural_starts, natural_innovations, natural_seeds = _natural_drives(cfg, s['replicates'])
    challenge_innovations, challenge_seeds = _challenge_drives(cfg, s['replicates'])
    arrays = dict(
        seed=np.int64(cfg['seed']),
        gain_grid=np.array(s['gain_grid'], dtype=np.float64),
        noise_grid=np.array(s['noise_grid'], dtype=np.float64),
        phase_lags=np.array(lags, dtype=np.int64),
        natural_starts=natural_starts,
        natural_innovations=natural_innovations,
        natural_seeds=natural_seeds,
        challenge_innovations=challenge_innovations,
        challenge_seeds=challenge_seeds,
        secondary_json=json.dumps(s, sort_keys=True),
        model_json=json.dumps(cfg['model'], sort_keys=True),
    )
    rows = []
    for gi, gain in enumerate(s['gain_grid']):
        for ni, sigma in enumerate(s['noise_grid']):
            row, cell_arrays = _cell(cfg, anchor, (natural_starts, natural_innovations),
                                     challenge_innovations, gain, sigma, f'g{gi}_n{ni}')
            rows.append(row)
            arrays.update(cell_arrays)
    arrays['rows_json'] = json.dumps(rows, sort_keys=True, allow_nan=False)

    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, **arrays)
    return rows
