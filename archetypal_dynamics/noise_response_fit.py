"""Deterministic response probes, frozen least-squares fits and held-out gates for 001I.

Targets are measured on the candidate two-state map at the candidate reference radius.
The matched circle adds a fitted twist, angular input response and radial input response
to the original 1H circle. Probes are deterministic and draw no random numbers.

Conventions:
- ``original`` is ``(radius, rho, rotation, modal_input)``. ``modal_input`` is the archived
  1H complex ``deterministic.modal_input`` (unscaled). The original circle is driven by
  ``advance(z, (sigma*scale)*xi, original)``, where ``scale`` is the archived noise multiplier
  passed to ``fit_response`` as a keyword.
- ``rules`` is the ``response_fit`` section of the frozen config. Keys used here:
  ``harmonics``, ``amplitude_argument_clip``, ``radius_floor_relative``.
- Non-finite values never raise. They yield NaN errors, failed gates and ``None`` in the
  report, so every failure stays visible in the archive.
"""
from __future__ import annotations

import numpy as np

from .oscillator_comparison import advance, candidate_step


__all__ = ['fit_response', 'matched_step']

TARGETS = ('twist', 'angular', 'radial')
SYSTEMS = ('original', 'matched')
OUTCOMES = ('zero', 'unforced', 'forced')


def _basis(phases, harmonics):
    """Fixed Fourier basis [1, cos phi, sin phi, ...] along the last axis."""
    phases = np.asarray(phases)
    columns = [np.ones_like(phases)]
    for k in range(1, harmonics + 1):
        columns.append(np.cos(k * phases))
        columns.append(np.sin(k * phases))
    return np.stack(columns, axis=-1)


def matched_step(z, xi, original, coefficients, rules):
    """Advance matched-circle states one step.

    ``z`` (complex modal states) and ``xi`` (standardised innovations) broadcast together.
    Arithmetic runs at the wider of complex128 and the dtype of ``z``; clongdouble states
    give clongdouble output for extended-precision audits. Coefficients and control values
    are cast to the matching real dtype, so float64 fits replay exactly in wider precision.

    Returns ``(output, offset_clipped, radius_floored)``. The two boolean arrays have the
    broadcast shape; their union identifies steps with either intervention.
    """
    work = np.result_type(np.asarray(z).dtype, np.complex128)
    real = np.finfo(work).dtype.type
    zc = np.asarray(z, dtype=work)
    x = np.asarray(xi, dtype=real)
    shape = np.broadcast_shapes(zc.shape, x.shape)
    zc, x = np.broadcast_to(zc, shape), np.broadcast_to(x, shape)

    radius, rho, rotation = (real(v) for v in original[:3])
    twist, angular, radial = (np.asarray(c, dtype=real) for c in coefficients)
    lo, hi = (real(v) for v in rules['amplitude_argument_clip'])
    floor = real(rules['radius_floor_relative']) * radius

    phase = np.angle(zc)
    basis = _basis(phase, rules['harmonics'])
    r = np.abs(zc)
    raw = r / radius - 1
    d = np.clip(raw, lo, hi)
    clipped = (raw < lo) | (raw > hi)

    tw = np.einsum('...k,k->...', basis, twist)
    a, b, c = (np.einsum('...k,k->...', basis, row) for row in angular)
    ra, rb, rc = (np.einsum('...k,k->...', basis, row) for row in radial)
    angle_in = x * (a + d * b) + x * x * c
    radius_in = x * (ra + d * rb) + x * x * rc

    raw_radius = radius + rho * (r - radius) + radius * radius_in
    floored = raw_radius < floor
    arrival = np.where(floored, floor, raw_radius)
    out = arrival * np.exp(1j * (phase + rotation + d * tw + angle_in))
    return out.astype(work, copy=False), clipped, floored


def _grid(count, shift, radii, innovations):
    phases = (np.arange(count) + shift) * (2 * np.pi / count)
    return dict(phases=phases,
                radii=np.asarray(radii, dtype=np.float64),
                innovations=np.asarray(innovations, dtype=np.float64))


def _candidate_step(anchor, params, sigma):
    def step(z, xi):
        out = candidate_step(z, sigma * xi, anchor, params)
        return out, np.zeros(out.shape, dtype=bool), np.zeros(out.shape, dtype=bool)
    return step


def _original_step(control, sigma, scale):
    def step(z, xi):
        out = advance(z, (sigma * xi) * scale, control)
        return out, np.zeros(out.shape, dtype=bool), np.zeros(out.shape, dtype=bool)
    return step


def _matched_step_fn(control, coefficients, rules):
    def step(z, xi):
        return matched_step(z, xi, control, coefficients, rules)
    return step


def _measure(step, base, norm, grid):
    """Unforced and forced one-step responses on a (phase, offset, innovation) grid.

    ``base`` is the zero-offset radius per phase; probes start at ``base*(1+d)``. Angles
    are principal arguments of complex ratios. Radial responses are divided by ``norm``.
    Clamp flags are returned per outcome so counts stay exact.
    """
    phases, radii, xi = grid['phases'], grid['radii'], grid['innovations']
    p, d, x = phases.size, radii.size, xi.size
    unit = np.exp(1j * phases)
    zero_z = (base * unit)[:, None]
    start_z = (base[:, None] * (1 + radii)[None, :]) * unit[:, None]

    free_zero, c0, f0 = step(zero_z, np.zeros((p, 1)))
    free, cd, fd = step(start_z, np.zeros((p, d)))
    forced, cf, ff = step(np.broadcast_to(start_z[:, :, None], (p, d, x)),
                          np.broadcast_to(xi, (p, d, x)))

    with np.errstate(divide='ignore', invalid='ignore'):
        twist = np.angle(free / free_zero)
        angular = np.angle(forced / free[:, :, None])
        radial = (np.abs(forced) - np.abs(free)[:, :, None]) / norm

    return dict(twist=twist, angular=angular, radial=radial,
                unforced_zero=free_zero[:, 0], unforced=free, forced=forced,
                clipped_zero=c0[:, 0], clipped_unforced=cd, clipped_forced=cf,
                floored_zero=f0[:, 0], floored_unforced=fd, floored_forced=ff)


def _twist_rows(basis, radii):
    return (radii[None, :, None] * basis[:, None, :]).reshape(-1, basis.shape[1])


def _input_rows(basis, radii, innovations):
    """Columns [xi*b, xi*d*b, xi^2*b] so the 3x basis reshape is A, B, C."""
    x = innovations[None, None, :, None]
    d = radii[None, :, None, None]
    b = basis[:, None, None, :]
    parts = np.broadcast_arrays(x * b, x * d * b, x * x * b)
    return np.concatenate(parts, axis=-1).reshape(-1, 3 * basis.shape[1])


def _solve(rows, target):
    y = np.asarray(target, dtype=np.float64).reshape(-1)
    if not (np.isfinite(rows).all() and np.isfinite(y).all()):
        return np.full(rows.shape[1], np.nan), 0
    coefficients, _, rank, _ = np.linalg.lstsq(rows, y, rcond=None)
    return coefficients, int(rank)


def _predict(grid, basis, coefficients):
    """Regression surface on a grid, used only as an in-sample diagnostic."""
    twist, angular, radial = coefficients
    d = grid['radii'][None, :, None]
    x = grid['innovations'][None, None, :]
    tw = (basis @ twist)[:, None] * grid['radii'][None, :]

    def response(profile):
        a, b, c = (basis @ row for row in profile)
        return x * (a[:, None, None] + d * b[:, None, None]) + x * x * c[:, None, None]

    return dict(twist=tw, angular=response(angular), radial=response(radial))


def _relative(pred, target):
    """||pred - target|| / ||target||; NaN when any value is non-finite or the denominator is not positive."""
    pred = np.asarray(pred, dtype=np.float64)
    target = np.asarray(target, dtype=np.float64)
    if not (np.isfinite(pred).all() and np.isfinite(target).all()):
        return float('nan')
    scale = float(np.linalg.norm(target))
    if not (np.isfinite(scale) and scale > 0.0):
        return float('nan')
    return float(np.linalg.norm(pred - target) / scale)


def _target_errors(pred, target):
    return {t: _relative(pred[t], target[t]) for t in TARGETS}


def _by_input(pred, target, innovations):
    out = {}
    for k, level in enumerate(innovations):
        out[f'{level:g}'] = {t: _relative(pred[t][:, :, k], target[t][:, :, k]) for t in ('angular', 'radial')}
    return out


def _clamp_counts(m):
    clip = [np.asarray(m[f'clipped_{k}'], dtype=bool) for k in OUTCOMES]
    floor = [np.asarray(m[f'floored_{k}'], dtype=bool) for k in OUTCOMES]
    return dict(offset_clipped=int(sum(np.count_nonzero(c) for c in clip)),
                radius_floored=int(sum(np.count_nonzero(f) for f in floor)),
                any=int(sum(np.count_nonzero(c | f) for c, f in zip(clip, floor, strict=True))),
                steps=int(sum(c.size for c in clip)))


def _minimum_arrival(radius, measures):
    values = [np.abs(m[k]).ravel() for m in measures for k in ('unforced_zero', 'unforced', 'forced')]
    return float(np.min(np.concatenate(values))) / radius


def _finite(measure):
    return all(np.isfinite(measure[t]).all() for t in TARGETS)


def _passes(value, limit):
    return bool(np.isfinite(value) and value <= limit)


def _clean(obj):
    """Replace non-finite floats with None and numpy scalars with Python scalars for JSON."""
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    if isinstance(obj, (bool, np.bool_)):
        return bool(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        return float(obj) if np.isfinite(obj) else None
    return obj


def _describe(grid):
    return dict(phases=grid['phases'].tolist(), relative_radii=grid['radii'].tolist(),
                innovations=grid['innovations'].tolist())


def fit_response(cfg, anchor, params, original, *, scale):
    """Fit the matched-circle response from deterministic probes and gate it on held-out probes.

    ``scale`` is the archived 1H noise multiplier applied to the original circle's input.

    Returns ``(coefficients, report, arrays)``:
    - ``coefficients``: ``(twist, angular, radial)`` with shapes ``(7,)``, ``(3, 7)``, ``(3, 7)``.
      Angular and radial rows are the coefficients of A, B and C in
      ``xi*(A + d*B) + xi^2*C``.
    - ``report``: JSON-safe summary with ``valid``, ``gates``, ``per_model`` (keys ``original``
      and ``matched``), ``fit`` diagnostics and the coefficient lists.
    - ``arrays``: string-keyed float64, complex and boolean arrays for ``np.savez``, holding
      every probe response, arrival and clamp flag by phase, offset and innovation.
    """
    rules = cfg['response_fit']
    sigma = float(cfg['candidate']['sigma'])
    radius, rho, rotation = (float(v) for v in original[:3])
    control = (radius, rho, rotation, complex(original[3]))
    count, harmonics = int(rules['phases_per_split']), int(rules['harmonics'])
    fit = _grid(count, 0.0, rules['fit_relative_radii'], rules['fit_innovations'])
    val = _grid(count, rules['validation_phase_shift_in_cells'],
                rules['validation_relative_radii'], rules['validation_innovations'])
    grids = {'fit': fit, 'validation': val}
    bases = {name: _basis(grid['phases'], harmonics) for name, grid in grids.items()}
    width = bases['fit'].shape[1]

    candidate = _candidate_step(anchor, params, sigma)
    candidate_base = {name: anchor.ref.radius_at(grid['phases']) for name, grid in grids.items()}
    measured = {('fit', 'candidate'): _measure(candidate, candidate_base['fit'], radius, fit)}

    cand = measured[('fit', 'candidate')]
    twist_coef, twist_rank = _solve(_twist_rows(bases['fit'], fit['radii']), cand['twist'])
    input_rows = _input_rows(bases['fit'], fit['radii'], fit['innovations'])
    angular_coef, angular_rank = _solve(input_rows, cand['angular'])
    radial_coef, radial_rank = _solve(input_rows, cand['radial'])
    coefficients = (twist_coef, angular_coef.reshape(3, width), radial_coef.reshape(3, width))
    required = dict(twist=width, angular=3 * width, radial=3 * width)
    ranks = dict(twist=twist_rank, angular=angular_rank, radial=radial_rank)
    measured[('validation', 'candidate')] = _measure(candidate, candidate_base['validation'], radius, val)
    steps = {'original': _original_step(control, sigma, float(scale)),
             'matched': _matched_step_fn(control, coefficients, rules)}
    circle_base = np.full(count, radius)
    for name, grid in grids.items():
        for label, step in steps.items():
            measured[(name, label)] = _measure(step, circle_base, radius, grid)

    target = {name: measured[(name, 'candidate')] for name in grids}
    regression = _predict(fit, bases['fit'], coefficients)
    regression_errors = _target_errors(regression, target['fit'])

    per_model, errors = {}, {}
    for label in SYSTEMS:
        fitted, held = measured[('fit', label)], measured[('validation', label)]
        errors[label] = _target_errors(held, target['validation'])
        per_model[label] = dict(
            relative_errors=errors[label],
            fit_relative_errors=_target_errors(fitted, target['fit']),
            validation_by_input=_by_input(held, target['validation'], val['innovations']),
            validation_profile_mean={t: held[t].mean(axis=0).tolist() for t in ('twist', 'angular', 'radial')},
            minimum_arrival_radius=_minimum_arrival(radius, [fitted, held]),
            probe_clamps=dict(fit=_clamp_counts(fitted), validation=_clamp_counts(held)),
        )

    arrivals = {label: _minimum_arrival(radius, [measured[(name, label)] for name in grids])
                for label in ('candidate',) + SYSTEMS}
    matched_clamps = per_model['matched']['probe_clamps']
    fit_coefficients = (twist_coef, angular_coef, radial_coef)
    gates = dict(
        fit_full_rank=ranks == required,
        fit_finite=bool(all(np.isfinite(c).all() for c in fit_coefficients)),
        candidate_targets_finite=all(_finite(measured[(name, 'candidate')]) for name in grids),
        candidate_arrival=bool(np.isfinite(arrivals['candidate']) and
                               arrivals['candidate'] >= rules['minimum_probe_arrival_radius_relative']),
        matched_arrival=bool(np.isfinite(arrivals['matched']) and
                             arrivals['matched'] >= rules['minimum_probe_arrival_radius_relative']),
        matched_targets=all(_passes(errors['matched'][t], rules['maximum_relative_rmse']) for t in TARGETS),
        matched_clamp_free=matched_clamps['fit']['any'] == 0 and matched_clamps['validation']['any'] == 0,
    )

    report = dict(
        valid=bool(all(gates.values())),
        gates=gates,
        limits=dict(maximum_relative_rmse=rules['maximum_relative_rmse'],
                    minimum_probe_arrival_radius_relative=rules['minimum_probe_arrival_radius_relative']),
        original=dict(radius=radius, rho=rho, rotation=rotation,
                      modal_input=[control[3].real, control[3].imag]),
        fit=dict(ranks=ranks, required_ranks=required, regression_relative_errors=regression_errors),
        coefficients=dict(twist=np.asarray(twist_coef).tolist(),
                          angular=coefficients[1].tolist(),
                          radial=coefficients[2].tolist()),
        target=dict(minimum_arrival_radius=arrivals['candidate'],
                    validation_profile_mean={t: target['validation'][t].mean(axis=0).tolist()
                                             for t in ('twist', 'angular', 'radial')}),
        per_model=per_model,
        grids={name: _describe(grid) for name, grid in grids.items()},
    )
    report = _clean(report)

    arrays = {
        'twist_coefficients': np.asarray(coefficients[0], dtype=np.float64),
        'angular_coefficients': np.asarray(coefficients[1], dtype=np.float64),
        'radial_coefficients': np.asarray(coefficients[2], dtype=np.float64),
        'original_control': np.array([radius, rho, rotation, control[3].real, control[3].imag]),
    }
    for name, grid in grids.items():
        arrays[f'{name}_phases'] = grid['phases']
        arrays[f'{name}_relative_radii'] = grid['radii']
        arrays[f'{name}_innovations'] = grid['innovations']
    for (name, label), measure in measured.items():
        for key, value in measure.items():
            arrays[f'{name}_{label}_{key}'] = np.asarray(value)
    return coefficients, report, arrays
