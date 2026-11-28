"""Milestone 1J calibration: a smooth, positive-radius revised circle, fitted and validated on probes.

The revised circle keeps the archived 1H circle (radius ``Rbar``, contraction ``rho``, rotation ``omega``) on the
unforced cycle and adds, in polar coordinates, a fitted amplitude-to-phase twist and fitted angular and
multiplicative radial responses to the input. Offsets and innovations enter through bounded tanh features, so there
is no clipping and no radius floor. This module fits and validates only; it generates no phase-kick trajectories.

``original`` is ``(Rbar, rho, omega, u)`` as in 1I. ``settings`` is the calibration config (keys ``harmonics``,
``offset_scale``, ``innovation_scale`` are used by the step). Coefficients are ``(twist, angular, log_radial)`` with
shapes ``(3, 2h+1)``, ``(5, 2h+1)``, ``(5, 2h+1)``.

Non-finite values never raise in the response fit: they yield NaN errors, failed gates and ``None`` in the report.
"""
from __future__ import annotations

import argparse
import json
import platform
from pathlib import Path
from typing import Any

import numpy as np

from .discrimination_core import Anchor, digest, evolve, rng, unique_drives
from .geometry_math import to_modal
from .noise_response_fit import (_basis, _candidate_step, _clean, _grid, _measure,
                                 _original_step, _passes, _relative)
from .oscillator_comparison import advance
from .presentation import LOGO_SVG, _copy_logo_svg

__all__ = ['fit_and_validate', 'response_gates', 'revised_step', 'run']

TARGETS = ('twist', 'angular', 'radial')
TWIST_FEATURES, INPUT_FEATURES = 3, 5


def _twist_design(d, phi, harmonics):
    d, phi = np.broadcast_arrays(d, phi)
    feats = np.stack([d, d**2, d**3], axis=-1)
    basis = _basis(phi, harmonics)
    return (feats[..., :, None] * basis[..., None, :]).reshape(*d.shape, -1)


def _input_design(d, v, phi, harmonics):
    d, v, phi = np.broadcast_arrays(d, v, phi)
    feats = np.stack([v, v * d, v * d**2, v**2, v**3], axis=-1)
    basis = _basis(phi, harmonics)
    return (feats[..., :, None] * basis[..., None, :]).reshape(*d.shape, -1)


def revised_step(z, xi, original, coefficients, settings):
    """Advance revised-circle states one step; ``z`` and ``xi`` broadcast. Float64/complex128 or longdouble."""
    z, xi = np.asarray(z), np.asarray(xi)
    work = np.result_type(z.dtype, xi.dtype, np.complex128)
    z = z.astype(work, copy=False)
    real = z.real.dtype.type
    xi = xi.astype(real, copy=False)
    z, xi = np.broadcast_arrays(z, xi)
    radius, rho, omega = (real(v) for v in original[:3])
    harmonics = int(settings['harmonics'])
    scale_d, scale_v = real(settings['offset_scale']), real(settings['innovation_scale'])
    twist_c, angular_c, radial_c = (np.asarray(c, dtype=real).reshape(-1) for c in coefficients)
    r = np.abs(z)
    phi = np.where(r == 0, real(0), np.angle(z))
    with np.errstate(over='ignore'):
        d = scale_d * np.tanh((r / radius - 1) / scale_d)
    v = np.where(np.isfinite(xi), scale_v * np.tanh(xi / scale_v), np.nan)
    twist = _twist_design(d, phi, harmonics) @ twist_c
    inputs = _input_design(d, v, phi, harmonics)
    angle = phi + omega + twist + inputs @ angular_c
    new_radius = (radius + rho * (r - radius)) * np.exp(inputs @ radial_c)
    return (new_radius * np.exp(1j * angle)).astype(work, copy=False)


def response_gates(errors, limit):
    """Per-target held-out gate: finite and at most ``limit`` (exactly the limit passes)."""
    return {t: _passes(errors[t], limit) for t in TARGETS}


def _solve(rows, target):
    y = np.asarray(target, dtype=np.float64).reshape(-1)
    if not (np.isfinite(rows).all() and np.isfinite(y).all()):
        return np.full(rows.shape[1], np.nan), 0
    try:
        coef, _, rank, _ = np.linalg.lstsq(rows, y, rcond=None)
    except np.linalg.LinAlgError:
        return np.full(rows.shape[1], np.nan), 0
    return coef, int(rank)


def _errors(measure, target):
    return {t: _relative(measure[t], target[t]) for t in TARGETS}


def fit_and_validate(cfg, anchor, params, original, input_multiplier):
    """Fit the revised circle on fit probes; gate it on held-out probes. Returns ``(coefficients, report, arrays)``.

    ``cfg`` is the calibration config plus ``sigma`` (the candidate noise level). ``coefficients`` is None when the
    fit is unavailable; the report then lists the ``missing`` fields and is invalid.
    """
    sigma = float(cfg['sigma'])
    radius, rho, omega = (float(v) for v in original[:3])
    control = (radius, rho, omega, complex(original[3]))
    count, harmonics = int(cfg['phase_count']), int(cfg['harmonics'])
    fit = _grid(count, cfg['fit_phase_shift_cells'], cfg['fit_offsets'], cfg['fit_innovations'])
    val = _grid(count, cfg['validation_phase_shift_cells'], cfg['validation_offsets'],
                cfg['validation_innovations'])
    grids = {'fit': fit, 'validation': val}
    width = 2 * harmonics + 1
    candidate = _candidate_step(anchor, params, sigma)
    measured = {(n, 'candidate'): _measure(candidate, anchor.ref.radius_at(g['phases']), radius, g)
                for n, g in grids.items()}
    cand = measured[('fit', 'candidate')]
    scale_d, scale_v = cfg['offset_scale'], cfg['innovation_scale']
    d = scale_d * np.tanh(fit['radii'] / scale_d)
    v = scale_v * np.tanh(fit['innovations'] / scale_v)
    phases = fit['phases']
    twist_rows = _twist_design(d[None, :], phases[:, None], harmonics).reshape(-1, TWIST_FEATURES * width)
    input_rows = _input_design(d[None, :, None], v[None, None, :], phases[:, None, None],
                               harmonics).reshape(-1, INPUT_FEATURES * width)
    with np.errstate(divide='ignore', invalid='ignore'):
        log_radial = np.log(np.abs(cand['forced']) / np.abs(cand['unforced'])[:, :, None])
    twist_c, twist_rank = _solve(twist_rows, cand['twist'])
    angular_c, angular_rank = _solve(input_rows, cand['angular'])
    radial_c, radial_rank = _solve(input_rows, log_radial)
    ranks = dict(twist=twist_rank, angular=angular_rank, radial=radial_rank)
    required = dict(twist=TWIST_FEATURES * width, angular=INPUT_FEATURES * width, radial=INPUT_FEATURES * width)
    flat = (twist_c, angular_c, radial_c)
    finite = bool(all(np.isfinite(c).all() for c in flat))
    arrays: dict[str, Any] = {f'{n}_{k}': a for n, g in grids.items() for k, a in
                              (('phases', g['phases']), ('offsets', g['radii']), ('innovations', g['innovations']))}
    arrays['original_control'] = np.array([radius, rho, omega, control[3].real, control[3].imag])
    arrays['log_radial_target_fit'] = log_radial

    available = finite and ranks == required
    missing = [] if available else ['coefficients', 'revised probes', 'revised natural validation']
    report: dict[str, Any] = dict(
        valid=False, fit_available=available, missing=missing, ranks=ranks, required_ranks=required,
        limits=dict(response_error_max=cfg['response_error_max'],
                    probe_min_radius_relative=cfg['probe_min_radius_relative']),
        base_circle=dict(radius=radius, rho=rho, rotation=omega,
                         modal_input=[control[3].real, control[3].imag],
                         input_multiplier=input_multiplier))
    candidate_ok = all(np.isfinite(m[t]).all() for m in measured.values() for t in TARGETS)
    coefficients = None
    steps = {'original': _original_step(control, sigma, float(input_multiplier))}
    if available:
        coefficients = (twist_c.reshape(TWIST_FEATURES, width), angular_c.reshape(INPUT_FEATURES, width),
                        radial_c.reshape(INPUT_FEATURES, width))

        def revised(z, xi):
            out = revised_step(z, xi, control, coefficients, cfg)
            flags = np.zeros(out.shape, dtype=bool)
            return out, flags, flags

        steps['revised'] = revised
    base = np.full(count, radius)
    for n, g in grids.items():
        for label, step in steps.items():
            measured[(n, label)] = _measure(step, base, radius, g)
    errors = {label: {n: _errors(measured[(n, label)], measured[(n, 'candidate')]) for n in grids}
              for label in steps}
    arrivals = {label: _minimum_arrival(radius, [measured[(n, label)] for n in grids])
                for label in ('candidate', *steps)}
    held = errors.get('revised', {}).get('validation')
    held_gates = response_gates(held, cfg['response_error_max']) if held is not None else {}
    floor = cfg['probe_min_radius_relative']
    gates = dict(fit_full_rank=ranks == required, fit_finite=finite,
                 candidate_targets_finite=bool(candidate_ok),
                 candidate_arrival=_arrival_passes(arrivals['candidate'], floor),
                 revised_arrival=_arrival_passes(arrivals['revised'], floor) if available else False,
                 **{f'revised_{t}': held_gates.get(t, False) for t in TARGETS})
    report.update(valid=bool(all(gates.values())), gates=gates, held_out_errors=held,
                  fit_errors=errors.get('revised', {}).get('fit'),
                  original_control_errors_diagnostic=errors['original'],
                  minimum_arrival_radius=arrivals,
                  coefficients=dict(zip(('twist', 'angular', 'log_radial'),
                                        (c.tolist() for c in coefficients), strict=True)) if coefficients else None,
                  grids={n: dict(phases=g['phases'].tolist(), offsets=g['radii'].tolist(),
                                 innovations=g['innovations'].tolist()) for n, g in grids.items()})
    if coefficients:
        arrays.update(twist_coefficients=coefficients[0], angular_coefficients=coefficients[1],
                      log_radial_coefficients=coefficients[2])
    for (n, label), m in measured.items():
        for k, a in m.items():
            if not k.startswith(('clipped', 'floored')):
                arrays[f'{n}_{label}_{k}'] = np.asarray(a)
    return coefficients, report, arrays


def _minimum_arrival(radius, measures):
    radii = [np.abs(m[k]) for m in measures for k in ('unforced_zero', 'unforced', 'forced')]
    return min(float(r.min()) for r in radii) / radius if all(np.isfinite(r).all() for r in radii) else np.nan


def _arrival_passes(minimum, floor):
    return bool(np.isfinite(minimum) and minimum >= floor)


def _circle_path(step, starts, noise, burn):
    steps = noise.shape[-1]
    state = starts
    out = np.empty((*starts.shape, steps - burn + 1), dtype=np.complex128)
    if burn == 0:
        out[..., 0] = state
    for t in range(steps):
        state = step(state, noise[..., t])
        if t + 1 >= burn:
            out[..., t + 1 - burn] = state
    return out


def natural_validation(cfg, anchor, params, original, input_multiplier, coefficients, out):
    """Independent driven-amplitude validation. Nothing here is used to fit or select anything."""
    n, burn, samples = int(cfg['natural_runs']), int(cfg['natural_burn']), int(cfg['natural_samples'])
    box, sigma = cfg['natural_start_box'], float(cfg['sigma'])
    radius = float(original[0])
    control = (radius, float(original[1]), float(original[2]), complex(original[3]))
    starts = np.stack([rng(cfg, 0, i, stream=0).uniform(-box, box, 2) for i in range(n)])
    noise = np.stack([rng(cfg, 0, i, stream=1).standard_normal(burn + samples) for i in range(n)])
    unique = unique_drives(noise)
    modal = to_modal(starts, anchor.q)
    lo, hi = radius * np.asarray(cfg['support_band'])
    paths = {
        'candidate': to_modal(evolve(starts, sigma * noise, params, burn=burn), anchor.q),
        'original': _circle_path(lambda z, x: advance(z, (sigma * x) * input_multiplier, control),
                                 modal, noise, burn),
    }
    if coefficients is not None:
        paths['revised'] = _circle_path(lambda z, x: revised_step(z, x, control, coefficients, cfg),
                                        modal, noise, burn)
    input_outside = np.abs(noise[:, burn:]) > cfg['support_diagnostic_innovation_abs']
    by_input = input_outside.mean(axis=1)
    models: dict[str, Any] = {}
    archive: dict[str, Any] = {}
    for name, path in paths.items():
        radii = np.abs(path[:, 1:])
        finite = bool(radii.shape == (n, samples) and np.isfinite(radii).all()
                      and np.isfinite(path).all())
        energy = (radii**2).mean(axis=1) if finite else None
        band = ((radii >= lo) & (radii <= hi)).mean(axis=1) if finite else None
        rms = float(np.sqrt(energy.mean())) if energy is not None else None
        target = models['candidate']['rms'] if name != 'candidate' else rms
        err = abs(rms / target - 1) if rms is not None and target else None
        fraction = float(band.mean()) if band is not None else None
        before = np.abs(path[:, :-1]) / radius - 1
        offset_outside = np.abs(before) > cfg['support_diagnostic_offset_abs']
        by_offset = offset_outside.mean(axis=1)
        union = (offset_outside | input_outside).mean(axis=1)
        gates = dict(finite=finite, band_occupancy=bool(fraction is not None and fraction >= cfg['support_min']))
        if name != 'candidate':
            gates['rms_agreement'] = err is not None and _passes(err, cfg['natural_rms_error_max'])
        if name == 'revised':
            gates['positive_retained_radii'] = bool(finite and (radii > 0).all())
        models[name] = dict(rms=rms, relative_rms_error=err, band_fraction=fraction, finite=finite,
                            gates=gates, valid=unique and all(gates.values()),
                            extrapolation=dict(
                                offset_max_fraction=float(by_offset.max()), input_max_fraction=float(by_input.max()),
                                union_max_fraction=float(union.max()), offset_mean_fraction=float(by_offset.mean()),
                                input_mean_fraction=float(by_input.mean()), union_mean_fraction=float(union.mean())))
        if finite:
            archive[f'{name}_mean_square'] = energy
            archive[f'{name}_band_fraction'] = band
        archive[f'{name}_offset_fraction'] = by_offset
        archive[f'{name}_input_fraction'] = by_input
        archive[f'{name}_union_fraction'] = union
    np.savez_compressed(out / 'natural-validation.npz', starts=starts, innovations=noise, **archive)
    return dict(unique=unique, valid=unique and coefficients is not None and all(m['valid'] for m in models.values()),
                missing=[] if coefficients is not None else ['revised'], models=models)


def _pct(x):
    return 'n/a' if x is None else f'{100 * x:.2f}%'


def _report(summary):
    r, nat = summary['response'], summary['natural']
    lines = [f'![J4RVIS logo]({LOGO_SVG})', '', '# 1J calibration report', '',
             f"Eligible for confirmation: **{summary['eligible_for_confirmation']}**. "
             'This reports calibration and validation only. No phase-kick trajectory was generated and nothing here '
             'is a phase-retention result.', '', '## Held-out response errors (limit '
             f"{_pct(r['limits']['response_error_max'])})", '',
             '| Target | Revised (held-out) | Revised (fit) | Original (held-out, diagnostic) |', '|---|---|---|---|']
    held = r.get('held_out_errors') or {}
    fit = r.get('fit_errors') or {}
    orig = (r.get('original_control_errors_diagnostic') or {}).get('validation') or {}
    for t in TARGETS:
        lines.append(f'| {t} | {_pct(held.get(t))} | {_pct(fit.get(t))} | {_pct(orig.get(t))} |')
    lines += ['', 'Response gates: ' + ', '.join(f'{k}={v}' for k, v in r['gates'].items()), '']
    if r.get('missing'):
        lines += ['Missing: ' + ', '.join(r['missing']), '']
    lines += ['## Natural validation', '', f"Unique drives: {nat['unique']}. Valid: {nat['valid']}.", '',
              '| Model | RMS | RMS error vs candidate | Band occupancy | Valid |', '|---|---|---|---|---|']
    for k, m in nat['models'].items():
        rms = 'n/a' if m['rms'] is None else f"{m['rms']:.5f}"
        lines.append(f"| {k} | {rms} | {_pct(m['relative_rms_error'])} | {_pct(m['band_fraction'])} | {m['valid']} |")
    lines += ['', '### Extrapolation (descriptive, not clamp rates)', '',
              '| Model | Offset >.24 max | Input >3 max | Union max | Union mean |', '|---|---|---|---|---|']
    for k, m in nat['models'].items():
        e = m['extrapolation']
        lines.append(f"| {k} | {_pct(e['offset_max_fraction'])} | {_pct(e['input_max_fraction'])} | "
                     f"{_pct(e['union_max_fraction'])} | {_pct(e['union_mean_fraction'])} |")
    return '\n'.join(lines) + '\n'


def run(config, out):
    config = Path(config)
    out = Path(out)
    cfg = json.loads(config.read_text())
    protocol = config.with_name('calibration-protocol.md')
    if out.exists() and any(out.iterdir()):
        raise ValueError('output directory is not empty')
    base_path = config.parent / cfg['base_config']
    if digest(base_path) != cfg['base_config_sha256']:
        raise ValueError('1I base config fingerprint mismatch')
    base = json.loads(base_path.read_text())
    root = base_path.parent
    old = root / base['original_circle']['summary']
    if digest(old) != base['original_circle']['sha256']:
        raise ValueError('archived 1H summary fingerprint mismatch')
    archived = json.loads(old.read_text())
    circle = archived['circle']
    original = (circle['radius'], circle['rho'], circle['rotation'], complex(*archived['deterministic']['modal_input']))
    scale = circle['input_multiplier']
    if not (all(np.isfinite(v) for v in (*original[:3], scale, original[3].real, original[3].imag))
            and original[0] > 0 and 0 < original[1] < 1 and original[2] > 0 and scale > 0):
        raise ValueError('archived circle parameters are not positive and finite with 0 < rho < 1')
    params = {k: base['candidate'][k] for k in ('g', 'b', 'alpha')}
    reference = root / base['reference']['directory']
    anchor = Anchor(reference, dict(model=dict(params, candidate_g=params['g']),
                                    reference=dict(base['reference'], phase_count=base['challenge']['phases']),
                                    perturbation={'radial_fraction': 0.}))
    if not _passes(abs(anchor.mean_radius - original[0]), base['precision']['kick_tolerance']):
        raise ValueError('archived circle radius differs from the reference mean')
    cfg['sigma'] = base['candidate']['sigma']
    out.mkdir(parents=True, exist_ok=True)
    (out / 'config.json').write_bytes(config.read_bytes())
    (out / 'calibration-protocol.md').write_bytes(protocol.read_bytes())
    coefficients, response, arrays = fit_and_validate(cfg, anchor, params, original, scale)
    np.savez_compressed(out / 'response-probes.npz', **arrays)
    natural = natural_validation(cfg, anchor, params, original, scale, coefficients, out)
    eligible = response['valid'] and natural['valid']
    summary = dict(eligible_for_confirmation=eligible, response=response, natural=natural,
                   probe_gate_passed=response['valid'], natural_gate_passed=natural['valid'],
                   base_circle=response['base_circle'],
                   coefficients=response.get('coefficients'))
    (out / 'summary.json').write_text(json.dumps(_clean(summary), indent=2, allow_nan=False) + '\n')
    (out / 'report.md').write_text(_report(summary))
    _copy_logo_svg(out)
    package = Path(__file__).parent
    files = ('phase_rematch', 'noise_response_fit', 'discrimination_core', 'geometry_math', 'oscillator_comparison',
             'geometry_metrics', 'model', 'phase_retention', 'presentation', 'analysis')
    manifest = dict(seed=cfg['seed'], python=platform.python_version(), numpy=np.__version__,
                    platform=platform.platform(), solver='numpy.linalg.lstsq(rcond=None)',
                    sources={f'{k}.py': digest(package / f'{k}.py') for k in files},
                    dependencies=dict(base_config=digest(base_path), original_summary=digest(old),
                                      reference={k: digest(reference / k) for k in base['reference']['sha256']}),
                    artifacts={f.name: digest(f) for f in sorted(out.iterdir()) if f.is_file() and f.name != 'manifest.json'})
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    a = parser.parse_args()
    s = run(a.config, a.out)
    print(f"probe gates: {s['probe_gate_passed']}; natural gates: {s['natural_gate_passed']}; "
          f"eligible_for_confirmation: {s['eligible_for_confirmation']}")


if __name__ == '__main__':
    main()
