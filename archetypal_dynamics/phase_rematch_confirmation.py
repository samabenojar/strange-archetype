"""Execute the frozen 001J confirmation without refitting or replacing any archive."""
import argparse
import json
import platform
from hashlib import sha256
from pathlib import Path
from typing import Any

import numpy as np

from . import phase_rematch
from .discrimination_core import Anchor, digest, rng, unique_drives
from .geometry_math import from_modal
from .noise_response import audit, decision, metrics, summarize, system_path
from .phase_retention import masked_mean
from .presentation import LOGO_SVG, _copy_logo_svg


MODELS = ('candidate', 'original', 'revised')
WINDOWS = ('benchmark', 'primary')
AXES = (1, 2, 3)
HERE = Path(__file__).resolve().parent
FROZEN_HASHES = {
    'confirmation.json': '4c8cb6a5aec595f031afcfcd8a96f92bde66ecb6855fb020cad17413e90afbc4',
    'protocol.md': '66a02d6e467a370dacf4002c68f9ddcde2aadbe0641b1ff20630d6d9b43b7061',
}


def _json(path):
    return json.loads(path.read_text())


def _verify(path, expected):
    actual = digest(path)
    if actual != expected:
        raise ValueError(f'SHA-256 mismatch: {path}')
    return actual


def _load_frozen(config, cfg):
    root = config.parent
    base_path = root / cfg['base_config']
    base_hash = _verify(base_path, cfg['base_config_sha256'])
    base = _json(base_path)
    for key in ('candidate', 'reference', 'original_circle', 'challenge', 'inference', 'precision'):
        if cfg[key] != base[key]:
            raise ValueError(f'confirmation setting differs from 1I: {key}')
    if tuple(cfg['models']) != MODELS or cfg['confirmation_executed']:
        raise ValueError('not a frozen three-model confirmation specification')
    ref = base_path.parent / base['reference']['directory']
    original_path = base_path.parent / base['original_circle']['summary']
    original_hash = _verify(original_path, base['original_circle']['sha256'])
    reference_hashes = {k: _verify(ref / k, v) for k, v in base['reference']['sha256'].items()}
    dep = dict(base_config=base_hash, original_summary=original_hash, reference=reference_hashes)

    pin = cfg['calibration']
    summary_path, manifest_path = (root / pin[k] for k in ('summary', 'manifest'))
    _verify(summary_path, pin['summary_sha256'])
    _verify(manifest_path, pin['manifest_sha256'])
    calibration, manifest = _json(summary_path), _json(manifest_path)
    if manifest['dependencies'] != dep:
        raise ValueError('calibration dependencies differ from confirmation dependencies')
    for name, sha in manifest['artifacts'].items():
        _verify(manifest_path.parent / name, sha)
    for name, sha in manifest['sources'].items():
        _verify(HERE / name, sha)
    source_pin = cfg['revised_step_source']
    source = (root / source_pin['path']).resolve()
    if source != Path(phase_rematch.__file__).resolve() or manifest['sources'].get(source.name) != source_pin['sha256']:
        raise ValueError('imported revised step is not the pinned implementation')
    for gate in ('eligible_for_confirmation', 'probe_gate_passed', 'natural_gate_passed'):
        if pin[gate] is not True or calibration[gate] is not True:
            raise ValueError(f'three-model confirmation blocked: {gate}')
    if pin['blocked'] or cfg['seed'] in (base['seed'], manifest['seed']):
        raise ValueError('confirmation is blocked or its seed is not fresh')

    settings = _json(manifest_path.parent / 'config.json')
    width = 2 * settings['harmonics'] + 1
    coeff = tuple(np.asarray(calibration['coefficients'][k], dtype=np.float64)
                  for k in ('twist', 'angular', 'log_radial'))
    if any(a.shape != (rows, width) or not np.isfinite(a).all()
           for a, rows in zip(coeff, (3, 5, 5), strict=True)):
        raise ValueError('invalid archived coefficient arrays')
    archived = _json(original_path)
    circle, modal_input = archived['circle'], archived['deterministic']['modal_input']
    radius, rho, omega, scale = (circle[k] for k in ('radius', 'rho', 'rotation', 'input_multiplier'))
    if calibration['base_circle'] != dict(radius=radius, rho=rho, rotation=omega, modal_input=modal_input,
                                         input_multiplier=scale):
        raise ValueError('archived controls disagree')
    params = {k: cfg['candidate'][k] for k in ('g', 'b', 'alpha')}
    anchor = Anchor(ref, dict(model=dict(params, candidate_g=params['g']),
                              reference=dict(cfg['reference'], phase_count=cfg['challenge']['phases']),
                              perturbation={'radial_fraction': 0.}))
    gap = abs(anchor.mean_radius - radius)
    if not np.isfinite(gap) or gap > cfg['precision']['kick_tolerance']:
        raise ValueError('reference mean radius differs from the archived radius')
    return anchor, params, (radius, rho, omega, complex(*modal_input)), scale, coeff, settings, calibration


def _revised_path(starts, xi, original, coeff, settings):
    shape = np.broadcast_shapes(starts.shape, xi.shape[:-1])
    return phase_rematch._circle_path(lambda z, x: phase_rematch.revised_step(z, x, original, coeff, settings),
                                      np.broadcast_to(starts, shape), xi, 0)


def _revised_audit(start, xi, path, anchor, original, coeff, settings, floor, tolerance):
    if np.finfo(np.longdouble).nmant <= np.finfo(np.float64).nmant:
        return dict(valid=False, state_max=None, eligible_equal=None, positive_radii=None)
    q = anchor.q.astype(np.clongdouble)
    state = start.astype(np.clongdouble)
    origin = (*map(np.longdouble, original[:3]), np.clongdouble(original[3]))
    wide_coeff = tuple(a.astype(np.longdouble) for a in coeff)
    drive = xi.astype(np.longdouble)
    error, mask_equal, positive = 0., True, True
    for t in range(path.shape[-1]):
        normal = path[..., t]
        delta = from_modal(state - normal, q)
        if not np.isfinite(delta).all():
            return dict(valid=False, state_max=None, eligible_equal=False, positive_radii=False)
        error = max(error, float(np.abs(delta).max()))
        radii = np.abs(state)
        positive &= bool((radii > 0).all())
        wide, ref = radii >= floor, np.abs(normal) >= floor
        mask_equal &= np.array_equal(wide[:, 1:] & wide[:, :1], ref[:, 1:] & ref[:, :1])
        if t < xi.shape[-1]:
            state = phase_rematch.revised_step(state, drive[:, t, None], origin, wide_coeff, settings)
    return dict(valid=mask_equal and positive and error <= tolerance, state_max=error,
                eligible_equal=mask_equal, positive_radii=positive)


def _extrapolation(path, xi, radius, settings):
    rows = []
    for z, drive in zip(path, xi, strict=True):
        offset = np.abs(np.abs(z[..., :-1]) / radius - 1) > settings['support_diagnostic_offset_abs']
        innovation = np.abs(drive) > settings['support_diagnostic_innovation_abs']
        rows.append((offset.mean(), innovation.mean(), (offset | innovation[:, None, :]).mean()))
    return dict(zip(('offset', 'innovation', 'union'), np.asarray(rows).T, strict=True))


def _challenge(cfg, anchor, params, original, scale, coeff, settings, out):
    c = cfg['challenge']
    blocks, phases, steps = (c[k] for k in ('blocks', 'phases', 'steps'))
    angle, radius = c['kick_rad'], original[0]
    floor = c['minimum_phase_radius_relative'] * radius
    tol = cfg['precision']['kick_tolerance']
    phi = np.arange(phases) * (2 * np.pi / phases)
    directions = np.exp(1j * (phi[:, None] + np.array([0, -angle, angle])))
    expected_candidate = anchor.ref.radius_at(phi)[:, None] * directions
    candidate = from_modal(expected_candidate, anchor.q)
    circles = radius * directions
    xi = np.stack([rng(cfg, 1, b, p).standard_normal(steps) for b in range(blocks) for p in range(phases)])
    xi = xi.reshape(blocks, phases, steps)
    unique = unique_drives(xi)
    windows = [tuple(c[f'{k}_inclusive']) for k in WINDOWS] + [tuple(w) for w in c['descriptive_inclusive']]
    descriptive = {w: {} for w in sorted(windows)}
    records, curves, payload, archive = {}, {}, {}, {}

    def replay(name, start, innovations):
        if name == 'revised':
            return _revised_path(start, innovations, original, coeff, settings), None
        z, physical, _, _ = system_path(name, start, innovations, cfg, anchor, params, original, scale, ())
        return z, physical

    for name in MODELS:
        start = candidate if name == 'candidate' else circles
        expected = expected_candidate if name == 'candidate' else circles
        path, physical = replay(name, start, xi[:, :, None, :])
        finite = path.shape == (blocks, phases, 3, steps + 1) and bool(np.isfinite(path).all())
        initial = path[..., 0]
        shadow = initial[..., :1]
        kick = bool(np.allclose(initial, expected, atol=tol, rtol=0)
                    and np.allclose(np.abs(initial[..., 1:]), np.abs(shadow), atol=tol, rtol=0)
                    and np.allclose(np.angle(initial[..., 1:] / shadow), [-angle, angle], atol=tol, rtol=0))
        zero, zero_physical = replay(name, start[:, [0, 0]], xi[:1, :, None, :])
        zero_kick = bool(np.array_equal(zero[:, :, 0], zero[:, :, 1]) and np.isfinite(zero).all()
                         and np.allclose(zero[:, :, 0], path[:1, :, 0], atol=tol, rtol=0))
        del zero, zero_physical
        precision = dict(valid=False, state_max=None, eligible_equal=None)
        if finite:
            if name == 'revised':
                precision = _revised_audit(start, xi[0], path[0], anchor, original, coeff, settings, floor,
                                           cfg['precision']['state_absolute_tolerance'])
            else:
                precision = audit(name, start, xi[0], path[0], None if physical is None else physical[0], None,
                                  anchor, cfg, params, original, scale, ())
        del physical, initial, shadow
        gates = dict(finite=finite, kick=kick, zero_kick=zero_kick, precision=precision['valid'])
        record: dict[str, Any] = dict(gates=gates, precision=precision)
        if name == 'revised':
            gates['positive_radii'] = finite and bool((np.abs(path) > 0).all())
            if finite:
                fractions = _extrapolation(path, xi, radius, settings)
                archive.update({f'revised_{k}_fraction': values for k, values in fractions.items()})
                record['extrapolation'] = {k: dict(max_fraction=float(v.max()), mean_fraction=float(v.mean()))
                                           for k, v in fractions.items()}
        records[name] = record
        if not finite:
            for region in descriptive.values():
                region[name] = dict.fromkeys(('alignment', 'circular', 'reversals', 'eligibility', 'amplitude'))
            continue
        data = metrics(path, radius, floor, angle)
        del path
        curves[name] = summarize(data, (0, 1, 2))
        for i, (first, last) in enumerate(windows):
            region = {k: a[..., first:last + 1] for k, a in data.items()}
            descriptive[first, last][name] = summarize(region, (0, 1, 2, 3))
            if i < len(WINDOWS):
                payload[WINDOWS[i], name] = (region['alignment'].copy(), region['eligibility'].copy(),
                                             region['amplitude'].mean(axis=AXES))
            del region
        del data
    np.savez_compressed(out / 'challenge-inputs.npz', candidate_starts=candidate, circle_starts=circles,
                        mode=anchor.q, innovations=xi, **archive)
    return (dict(unique=unique, models=records, curves=curves), payload,
            [dict(first=a, last=b, models=m) for (a, b), m in descriptive.items()])


def _infer(cfg, challenge, payload, calibration, out):
    c, h = cfg['challenge'], cfg['inference']
    n = c['blocks']
    indices = rng(cfg, 2, stream=0).integers(n, size=(h['bootstrap_resamples'], n))
    q = h['family_alpha'] / (2 * h['interval_count'])
    archive = {}

    def interval(tag, values):
        if values is None:
            return None
        archive[tag] = values
        if values.shape != (n,) or not np.isfinite(values).all():
            return None
        lo, hi = np.quantile(values[indices].mean(axis=1), [q, 1 - q], method='linear')
        return dict(mean=float(values.mean()), lower=float(lo), upper=float(hi))

    reports = {}
    support = calibration['natural']['models']
    floors = calibration['response']['minimum_arrival_radius']
    minimum = calibration['response']['limits']['probe_min_radius_relative']
    for label in WINDOWS:
        first, last = c[f'{label}_inclusive']
        rows = {name: payload.get((label, name)) for name in MODELS}
        base = rows['candidate']
        candidate_min = None
        cand = None
        if base is not None:
            elig = base[1].mean(axis=AXES)
            archive[f'{label}_candidate_eligible'] = elig
            candidate_min = float(elig.min())
            cand = interval(f'{label}_candidate_alignment', masked_mean(base[0], base[1], AXES))
        amp = {name: interval(f'{label}_{name}_amplitude', row[2] if row is not None else None)
               for name, row in rows.items()}
        contrasts = {}
        for control in MODELS[1:]:
            reasons = []
            for name in ('candidate', control):
                if not support[name]['valid']:
                    reasons.append(f'{name}: natural amplitude/support gate failed')
                reasons.extend(f'{name}: {gate} gate failed' for gate, passed in
                               challenge['models'][name]['gates'].items() if not passed)
                bound = amp[name]
                if bound is None or bound['upper'] >= c['maximum_amplitude_error_upper_bound']:
                    reasons.append(f'{name}: amplitude-error interval failed')
            if not challenge['unique']:
                reasons.append('challenge innovations invalid or duplicated')
            if control == 'revised' and not calibration['response']['valid']:
                reasons.append('revised held-out probe gate failed')
            if control == 'original' and any(floors.get(k) is None or floors[k] < minimum
                                             for k in ('candidate', 'original')):
                reasons.append('candidate or original probe-arrival gate failed')
            threshold = c['minimum_eligible_fraction_each_block']
            if cand is None or candidate_min is None or candidate_min < threshold:
                reasons.append('candidate-only phase eligibility or score failed')
            joint_min, contrast = None, None
            ctrl = rows[control]
            if base is not None and ctrl is not None:
                mask = base[1] & ctrl[1]
                eligible = mask.mean(axis=AXES)
                archive[f'{label}_{control}_joint_eligible'] = eligible
                joint_min = float(eligible.min())
                scores = masked_mean(base[0] - ctrl[0], mask, AXES)
                contrast = interval(f'{label}_{control}_contrast', scores)
            if joint_min is None or joint_min < threshold or contrast is None:
                reasons.append('joint phase eligibility or score failed')
            contrasts[control] = dict(interval=contrast, decision=decision(contrast, reasons, h), valid=not reasons,
                                      reasons=reasons, min_joint_eligible=joint_min)
        reports[label] = dict(first=first, last=last, candidate=cand, amplitude=amp, contrasts=contrasts,
                              min_candidate_eligible=candidate_min)
    np.savez_compressed(out / 'block-scores.npz', **archive)
    return reports


def _report(summary):
    lines = [f'![J4RVIS logo]({LOGO_SVG})', '', '# 1J confirmation results', '',
             'Candidate minus control signed alignment. Intervals use the frozen 12-interval adjustment.', '',
             '| Window | Control | Estimate [adjusted interval] | Decision |', '|---|---|---|---|']
    notes = []
    for label, window in summary['windows'].items():
        for name, row in window['contrasts'].items():
            i = row['interval']
            estimate = 'n/a' if i is None else f"{i['mean']:+.4f} [{i['lower']:+.4f}, {i['upper']:+.4f}]"
            lines.append(f"| {label} ({window['first']}–{window['last']}) | {name} | {estimate} | {row['decision']} |")
            if row['reasons']:
                notes.append(f"- {label}, {name}: {'; '.join(row['reasons'])}")
    if notes:
        lines += ['', 'Failed gates:', '', *notes]
    lines += ['', '## Independent calibration: natural amplitudes', '',
              '| Model | Pooled RMS | RMS error | Band occupancy |', '|---|---|---|---|']
    for name, row in summary['natural_validation']['models'].items():
        err = '0.00% (reference)' if name == 'candidate' else f"{row['relative_rms_error']:.2%}"
        lines.append(f"| {name} | {row['rms']:.5f} | {err} | {row['band_fraction']:.2%} |")
    lines += ['', 'Absolute alignment, circular separation, principal-angle reversals, and revised feature '
              'extrapolation are descriptive; see `summary.json`.']
    return '\n'.join(lines) + '\n'


def run(config, out):
    config, out = Path(config), Path(out)
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError('output directory is not empty or is not a directory')
    root = config.parent
    inputs = {name: (root / name).read_bytes() for name in ('protocol.md', 'protocol-correction.md')}
    inputs['confirmation.json'] = config.read_bytes()
    for name, expected in FROZEN_HASHES.items():
        if sha256(inputs[name]).hexdigest() != expected:
            raise ValueError(f'frozen SHA-256 mismatch: {name}')
    cfg = json.loads(inputs['confirmation.json'])
    anchor, params, original, scale, coeff, settings, calibration = _load_frozen(config, cfg)
    out.mkdir(parents=True, exist_ok=True)
    for name, data in inputs.items():
        (out / name).write_bytes(data)
    challenge, payload, descriptive = _challenge(cfg, anchor, params, original, scale, coeff, settings, out)
    windows = _infer(cfg, challenge, payload, calibration, out)
    summary = dict(confirmation_executed=True, seed=cfg['seed'], windows=windows, challenge=challenge,
                   descriptive=descriptive, natural_validation=calibration['natural'], probe_validation=calibration['response'])
    (out / 'summary.json').write_text(json.dumps(summary, indent=2, allow_nan=False) + '\n')
    (out / 'report.md').write_text(_report(summary))
    _copy_logo_svg(out)
    dependencies = _json(root / cfg['calibration']['manifest'])
    sources = dict(dependencies['sources'])
    sources.update({k: digest(HERE / k) for k in ('phase_rematch_confirmation.py', 'noise_response.py')})
    manifest = dict(seed=cfg['seed'], python=platform.python_version(), numpy=np.__version__, platform=platform.platform(),
                    longdouble_mantissa_bits=np.finfo(np.longdouble).nmant + 1, sources=sources,
                    dependencies=dict(dependencies['dependencies'],
                                      calibration_summary=cfg['calibration']['summary_sha256'],
                                      calibration_manifest=cfg['calibration']['manifest_sha256']),
                    artifacts={p.name: digest(p) for p in sorted(out.iterdir()) if p.is_file()})
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    summary = run(args.config, args.out)
    for label, window in summary['windows'].items():
        for name, result in window['contrasts'].items():
            print(f"{label} {name}: {result['decision']}")


if __name__ == '__main__':
    main()
