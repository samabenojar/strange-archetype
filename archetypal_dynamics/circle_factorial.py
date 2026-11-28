"""Run the frozen 001K circle factorial."""
import argparse
from functools import partial
import json
from pathlib import Path

import numpy as np

from .discrimination_core import digest, rng, unique_drives
from .geometry_math import from_modal
from .noise_response import circle_step, decision, metrics, summarize
from .phase_rematch import _circle_path, revised_step
from .phase_rematch_confirmation import FROZEN_HASHES, _extrapolation, _load_frozen, _verify
from .phase_retention import masked_mean


DESIGN = {'seed': 712098341}
PROTOCOL_HASH = '556245d2e88122706212870cf80301a6d5c1b500a70d035c3ed33562ad498cdd'
CONTRASTS = {
    'noise_without_twist': {'noise_only': 1, 'original': -1},
    'noise_with_twist': {'full_revised': 1, 'twist_only': -1},
    'twist_without_revised_noise': {'twist_only': 1, 'original': -1},
    'twist_with_revised_noise': {'full_revised': 1, 'noise_only': -1},
    'interaction': {'full_revised': 1, 'twist_only': -1, 'noise_only': -1, 'original': 1},
}
AXES = (1, 2, 3)


def arm_steps(cfg, original, scale, coeff, settings):
    twist, angular, radial = coeff
    revised = partial(revised_step, original=original, coefficients=coeff, settings=settings)

    def additive(z, xi):
        return circle_step('original', z, xi, cfg, original, scale, ())[0]

    def twist_only(z, xi):
        unforced = revised(z, np.zeros_like(xi))
        return unforced + ((cfg['candidate']['sigma'] * xi) * scale) * original[3]

    return {
        'original': additive,
        'noise_only': partial(revised, coefficients=(np.zeros_like(twist), angular, radial)),
        'twist_only': twist_only,
        'full_revised': revised,
    }


def precision_gate(step, start, innovations, path, q, floor, tolerance):
    if np.finfo(np.longdouble).nmant <= np.finfo(np.float64).nmant:
        return {'valid': False, 'state_max': None, 'eligible_equal': None}
    state = start.astype(np.clongdouble)
    drive = innovations.astype(np.longdouble)
    mode = q.astype(np.clongdouble)
    error, equal, positive = 0., True, True
    for t, normal in enumerate(np.moveaxis(path, -1, 0)):
        delta = from_modal(state - normal, mode)
        if not np.isfinite(delta).all():
            return {'valid': False, 'state_max': None, 'eligible_equal': False}
        error = max(error, float(np.abs(delta).max()))
        radii = np.abs(state)
        positive &= bool((radii > 0).all())
        wide, reference = radii >= floor, np.abs(normal) >= floor
        equal &= np.array_equal(wide[:, 1:] & wide[:, :1], reference[:, 1:] & reference[:, :1])
        if t < drive.shape[-1]:
            state = step(state, drive[:, t, None])
    return {'valid': positive and equal and error <= tolerance, 'state_max': error,
            'eligible_equal': equal}


def measure(step, starts, innovations, q, radius, settings, cfg):
    challenge = cfg['challenge']
    angle = challenge['kick_rad']
    floor = challenge['minimum_phase_radius_relative'] * radius
    tol = cfg['precision']['kick_tolerance']
    batched = np.broadcast_to(starts, (len(innovations), *starts.shape))
    path = _circle_path(step, batched, innovations[:, :, None, :], 0)
    finite = bool(np.isfinite(path).all())
    initial = path[..., 0]
    shadow = initial[..., :1]
    zero_starts = starts[:, [0, 0]][None, ...]
    zero = _circle_path(step, zero_starts, innovations[:1, :, None, :], 0)
    gates = {
        'finite': finite,
        'kick': bool(np.allclose(initial, starts, rtol=0, atol=tol)
                     and np.allclose(np.abs(initial[..., 1:]), np.abs(shadow), rtol=0, atol=tol)
                     and np.allclose(np.angle(initial[..., 1:] / shadow), [-angle, angle], rtol=0, atol=tol)),
        'zero_kick': bool(np.isfinite(zero).all() and np.array_equal(zero[:, :, 0], zero[:, :, 1])
                          and np.allclose(zero[:, :, 0], path[:1, :, 0], rtol=0, atol=tol)),
    }
    record = {'gates': gates}
    if not finite:
        return record, None, {}, None
    precision = precision_gate(step, starts, innovations[0], path[0], q, floor,
                               cfg['precision']['state_absolute_tolerance'])
    radii = np.abs(path) / radius
    low, high = settings['support_band']
    support = ((low <= radii[..., :-1]) & (radii[..., :-1] <= high)).mean(axis=AXES)
    gates.update(positive_radii=bool((radii > 0).all()), precision=precision['valid'],
                 support=bool((support >= settings['support_min']).all()))
    fractions = _extrapolation(path, innovations, radius, settings)
    record.update(precision=precision, min_support=float(support.min()),
                  feature_excursions={key: float(values.mean()) for key, values in fractions.items()})
    first, last = challenge['benchmark_inclusive']
    benchmark = summarize(metrics(path[..., first:last + 1], radius, floor, angle), (0, *AXES))
    first, last = challenge['primary_inclusive']
    primary = metrics(path[..., first:last + 1], radius, floor, angle)
    record['primary'] = summarize(primary, (0, *AXES))
    return record, primary, dict(support=support, **fractions), benchmark


def infer(records, primary, innovations, cfg, archive):
    count = innovations.shape[0]
    indices = rng(DESIGN, 2, stream=0).integers(count, size=(50000, count))
    quantile = 0.05 / 18

    def interval(key, values):
        archive[key] = values
        if not np.isfinite(values).all():
            return None
        lower, upper = np.quantile(values[indices].mean(axis=1), [quantile, 1 - quantile])
        return dict(mean=float(values.mean()), lower=float(lower), upper=float(upper))

    unique = unique_drives(innovations)
    amplitudes = {name: interval(f'{name}_amplitude', data['amplitude'].mean(axis=AXES))
                  for name, data in primary.items()}
    contrasts = {}
    for name, weights in CONTRASTS.items():
        reasons = [] if unique else ['invalid or duplicated innovations']
        for arm in weights:
            reasons.extend(f'{arm}: {gate}' for gate, valid in records[arm]['gates'].items() if not valid)
            bound = amplitudes.get(arm)
            if bound is None or bound['upper'] >= cfg['challenge']['maximum_amplitude_error_upper_bound']:
                reasons.append(f'{arm}: amplitude error')
        estimate, minimum = None, None
        if weights.keys() <= primary.keys():
            mask = np.logical_and.reduce([primary[arm]['eligibility'] for arm in weights])
            eligible = mask.mean(axis=AXES)
            archive[f'{name}_eligible'] = eligible
            minimum = float(eligible.min())
            scores = sum(weight * primary[arm]['alignment'] for arm, weight in weights.items())
            estimate = interval(name, masked_mean(scores, mask, AXES))
        if estimate is None or minimum < cfg['challenge']['minimum_eligible_fraction_each_block']:
            reasons.append('joint eligibility or score gate failed')
        outcome = {'candidate higher': 'meaningful positive effect',
                   'candidate lower': 'meaningful negative effect'}
        label = decision(estimate, reasons, cfg['inference'])
        contrasts[name] = dict(interval=estimate, minimum_eligibility=minimum,
                               decision=outcome.get(label, label), failed_gates=reasons)
    return dict(unique_innovations=unique, amplitude_intervals=amplitudes, contrasts=contrasts)


def run(protocol, out):
    _verify(protocol, PROTOCOL_HASH)
    archived = protocol.parent.parent / '001j-phase-rematch' / 'confirmation.json'
    _verify(archived, FROZEN_HASHES['confirmation.json'])
    cfg = json.loads(archived.read_text())
    anchor, _, original, scale, coeff, settings, _ = _load_frozen(archived, cfg)
    challenge = cfg['challenge']
    blocks, phases, steps = (challenge[key] for key in ('blocks', 'phases', 'steps'))
    angle = challenge['kick_rad']
    radius = original[0]
    phi = np.arange(phases) * (2 * np.pi / phases)
    starts = radius * np.exp(1j * (phi[:, None] + np.array([0, -angle, angle])))
    out.mkdir(parents=False, exist_ok=False)
    innovations = np.stack([rng(DESIGN, 1, b, p).standard_normal(steps)
                            for b in range(blocks) for p in range(phases)]).reshape(blocks, phases, steps)
    records, primary, archive = {}, {}, {}
    for name, step in arm_steps(cfg, original, scale, coeff, settings).items():
        record, data, diagnostics, benchmark = measure(step, starts, innovations, anchor.q, radius, settings, cfg)
        records[name] = dict(record, benchmark=benchmark)
        if data is not None:
            primary[name] = {key: data[key] for key in ('amplitude', 'alignment', 'eligibility')}
        archive.update({f'{name}_{key}': values for key, values in diagnostics.items()})
    summary = dict(arms=records, **infer(records, primary, innovations, cfg, archive))
    np.savez_compressed(out / 'challenge-inputs.npz', starts=starts, innovations=innovations, mode=anchor.q)
    np.savez_compressed(out / 'block-scores.npz', **archive)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2, allow_nan=False) + '\n')
    artifacts = {path.name: digest(path) for path in sorted(out.iterdir())}
    manifest = dict(**DESIGN, protocol=PROTOCOL_HASH, archived_config=digest(archived),
                    source=digest(Path(__file__)), numpy=np.__version__, artifacts=artifacts)
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--protocol', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    run(args.protocol, args.out)


if __name__ == '__main__':
    main()
