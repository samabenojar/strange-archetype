"""Run the frozen 001L rematch, or verify and extend its saved primary analysis."""
import argparse
import json
import platform
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np

from .circle_factorial import DESIGN as FACTORIAL_DESIGN, arm_steps
from .discrimination_core import digest, rng, unique_drives
from .geometry_math import from_modal, to_modal
from .noise_response import audit, decision, metrics, system_path
from .noise_response_fit import _candidate_step, _clean, _grid, _measure, _relative
from .phase_rematch import _circle_path, _minimum_arrival, response_gates, revised_step
from .phase_rematch_confirmation import (
    FROZEN_HASHES, _extrapolation, _load_frozen, _revised_audit, _revised_path, _verify,
)
from .phase_retention import masked_mean


SEED = 4171800569
VALIDATION_SEED = 742680637
BLOCKS = 1024
BATCH = 32
RESAMPLES = 50_000
FAMILY_TAIL = .05 / 6
MARGINS = dict(difference_margin=.20, equivalence_margin=.10)
WINDOWS = ((1, 64), (65, 128), (129, 256), (257, 512), (513, 768), (769, 1024))
PROTOCOL_HASH = 'd1a285d54ae38358702c1102e24bfce1156523ddb17090ff0b3fbe2cfe300a0d'
MODELS = ('candidate', 'revised')
AXES = (1, 2, 3)


@dataclass
class FrozenModels:
    cfg: dict
    anchor: object
    params: dict
    original: tuple
    scale: float
    coeff: tuple
    settings: dict
    calibration: dict

    @property
    def radius(self):
        return self.original[0]

    @property
    def floor(self):
        return self.radius * self.cfg['challenge']['minimum_phase_radius_relative']

    @property
    def angle(self):
        return self.cfg['challenge']['kick_rad']

    def circle_step(self, z, xi):
        return revised_step(z, xi, self.original, self.coeff, self.settings)

    def candidate_path(self, start, xi):
        return system_path('candidate', start, xi, self.cfg, self.anchor, self.params,
                           self.original, self.scale, ())[:2]

    def path(self, name, start, xi):
        if name == 'candidate':
            return self.candidate_path(start, xi)
        return _revised_path(start, xi, self.original, self.coeff, self.settings), None

    def starts(self):
        phases = self.cfg['challenge']['phases']
        phi = np.arange(phases) * (2 * np.pi / phases)
        directions = np.exp(1j * (phi[:, None] + np.array([0, -self.angle, self.angle])))
        return dict(candidate=from_modal(self.anchor.ref.radius_at(phi)[:, None] * directions, self.anchor.q),
                    revised=self.radius * directions)


def load_models(protocol):
    _verify(protocol, PROTOCOL_HASH)
    experiments = protocol.parent.parent
    prior = experiments / '001j-phase-rematch' / 'confirmation.json'
    _verify(prior, FROZEN_HASHES[prior.name])
    cfg = json.loads(prior.read_text())
    models = FrozenModels(cfg, *_load_frozen(prior, cfg))
    prior_configs = ('001g-phase-retention/config.json', '001h-oscillator/config.json',
                     '001i-noise-response/config.json')
    seeds = [json.loads((experiments / name).read_text())['seed'] for name in prior_configs]
    seeds.extend((cfg['seed'], models.settings['seed'], FACTORIAL_DESIGN['seed'], SEED, VALIDATION_SEED))
    if len(set(seeds)) != len(seeds):
        raise ValueError('historical, development and confirmation roots must be distinct')
    return models


def probe_validation(models):
    settings = models.settings
    candidate_step = _candidate_step(models.anchor, models.params, models.cfg['candidate']['sigma'])
    errors, radii, strengths, finite, archive = {}, {}, {}, True, {}

    def revised_probe(z, xi):
        value = models.circle_step(z, xi)
        no_hard_clamp = np.zeros(value.shape, dtype=bool)
        return value, no_hard_clamp, no_hard_clamp

    for label in ('fit', 'validation'):
        grid = _grid(settings['phase_count'], settings[f'{label}_phase_shift_cells'],
                     settings[f'{label}_offsets'], settings[f'{label}_innovations'])
        candidate = _measure(candidate_step, models.anchor.ref.radius_at(grid['phases']), models.radius, grid)
        revised = _measure(revised_probe, np.full(len(grid['phases']), models.radius), models.radius, grid)
        errors[label] = {key: _relative(revised[key], candidate[key]) for key in ('twist', 'angular', 'radial')}
        archive.update({f'{label}_{key}': array for key, array in grid.items()})
        radii[label], strengths[label] = {}, {}
        for name, data in (('candidate', candidate), ('revised', revised)):
            radii[label][name] = _minimum_arrival(models.radius, [data])
            strengths[label][name] = {}
            for key in ('twist', 'angular', 'radial'):
                array = data[key]
                finite &= bool(np.isfinite(array).all())
                strengths[label][name][key] = float(np.sqrt(np.mean(array**2)))
                archive[f'{label}_{name}_{key}'] = array
    gates = response_gates(errors['validation'], settings['response_error_max'])
    gates['finite_responses'] = finite
    gates['probe_arrivals'] = bool(all(value is not None and value >= settings['probe_min_radius_relative']
                                       for row in radii.values() for value in row.values()))

    radius, rho, omega, _ = models.original
    phi = np.arange(16) * np.pi / 8
    radial_grid = radius * np.array([0., .15, .5, 1., 1.5, 3.])
    wide_starts = radial_grid[:, None] * np.exp(1j * phi)
    free = models.circle_step(wide_starts, 0.)
    tol = models.cfg['precision']['kick_tolerance']
    gates['unforced_radial_law'] = bool(np.allclose(np.abs(free), (radius + rho * (radial_grid - radius))[:, None],
                                                  atol=tol, rtol=0))
    gates['on_circle_rotation'] = bool(np.allclose(np.angle(free[3] / wide_starts[3]), omega, atol=tol, rtol=0))
    out_of_grid = models.circle_step(wide_starts[..., None], np.array([-1e6, -6., 0., 6., 1e6]))
    gates['positive_out_of_grid_arrivals'] = bool(np.isfinite(out_of_grid).all() and (np.abs(out_of_grid) > 0).all())
    physical = np.array([[.4, -.2], [-.35, .55]])
    _, path = models.candidate_path(physical, np.zeros((2, 1)))
    expected = np.stack((np.tanh(1.2 * physical[:, 0] - .6 * physical[:, 1]),
                         .85 * physical[:, 1] + .15 * physical[:, 0]), axis=-1)
    gates['autonomous_candidate_update'] = bool(np.allclose(path[:, 1], expected, atol=tol, rtol=0))
    record = dict(valid=all(gates.values()), gates=gates, errors=errors, minimum_arrivals=radii, rms=strengths,
                  hard_clamps='absent by construction')
    return record, archive


def natural_validation(models):
    settings = models.settings
    seed = {'seed': VALIDATION_SEED}
    n, burn, retained = (settings[key] for key in ('natural_runs', 'natural_burn', 'natural_samples'))
    box = settings['natural_start_box']
    starts = np.stack([rng(seed, 0, index, stream=0).uniform(-box, box, 2) for index in range(n)])
    xi = np.stack([rng(seed, 0, index).standard_normal(burn + retained) for index in range(n)])
    unique = unique_drives(xi)
    archive = dict(starts=starts, innovations=xi)
    records = {}
    candidate_rms = None
    for name, start in (('candidate', starts), ('revised', to_modal(starts, models.anchor.q))):
        path, _ = models.path(name, start, xi)
        radii = np.abs(path)
        analyzed = radii[:, burn + 1:]
        energy = (analyzed**2).mean(axis=1)
        rms = float(np.sqrt(energy.mean()))
        if name == 'candidate':
            candidate_rms = rms
        error = abs(rms / candidate_rms - 1) if candidate_rms else float('inf')
        low, high = np.asarray(settings['support_band']) * models.radius
        support = ((low <= analyzed) & (analyzed <= high)).mean(axis=1)
        gates = dict(finite=bool(np.isfinite(path).all() and analyzed.shape == (n, retained)),
                     rms_agreement=bool(error <= settings['natural_rms_error_max']),
                     support=bool(support.mean() >= settings['support_min']))
        if name == 'revised':
            gates['positive_radii'] = bool((radii > 0).all())
        offset = np.abs(radii[:, burn:-1] / models.radius - 1) > settings['support_diagnostic_offset_abs']
        innovation = np.abs(xi[:, burn:]) > settings['support_diagnostic_innovation_abs']
        fractions = dict(offset=offset.mean(axis=1), innovation=innovation.mean(axis=1),
                         union=(offset | innovation).mean(axis=1))
        records[name] = dict(gates=gates, rms=rms, relative_rms_error=error,
                             band_fraction=float(support.mean()),
                             feature_excursions={k: dict(mean=float(v.mean()), maximum=float(v.max()))
                                                 for k, v in fractions.items()})
        archive.update({f'{name}_{k}': v for k, v in dict(energy=energy, support=support, **fractions).items()})
    return dict(valid=unique and all(all(r['gates'].values()) for r in records.values()),
                unique_innovations=unique, models=records), archive


def innovations(models, blocks=BLOCKS, *, seed=SEED):
    c = models.cfg['challenge']
    phases, steps = c['phases'], c['steps']
    return np.stack([rng({'seed': seed}, 1, b, p).standard_normal(steps)
                     for b in range(blocks) for p in range(phases)]).reshape(blocks, phases, steps)


def challenge_checks(models, name, start, xi, path, physical):
    cfg = models.cfg
    tol = cfg['precision']['kick_tolerance']
    expected = to_modal(start, models.anchor.q) if name == 'candidate' else start
    initial = path[..., 0]
    shadow = initial[..., :1]
    zero, _ = models.path(name, start[:, [0, 0]], xi[:1, :, None, :])
    if name == 'candidate':
        precision = audit(name, start, xi[0], path[0], physical[0], None,
                          models.anchor, cfg, models.params, models.original, models.scale, ())
    else:
        precision = _revised_audit(start, xi[0], path[0], models.anchor, models.original,
                                   models.coeff, models.settings, models.floor,
                                   cfg['precision']['state_absolute_tolerance'])
    gates = dict(
        kick=bool(np.allclose(initial, expected, atol=tol, rtol=0)
                  and np.allclose(np.abs(initial[..., 1:]), np.abs(shadow), atol=tol, rtol=0)
                  and np.allclose(np.angle(initial[..., 1:] / shadow),
                                  [-models.angle, models.angle], atol=tol, rtol=0)),
        zero_kick=bool(np.array_equal(zero[:, :, 0], zero[:, :, 1])
                       and np.allclose(zero[:, :, 0], path[:1, :, 0], atol=tol, rtol=0)),
        precision=precision['valid'],
    )
    return dict(gates=gates, precision=precision)


def diagnostics(path, models):
    data = metrics(path, models.radius, models.floor, models.angle)
    angle = np.angle(path)
    offset = np.angle(np.exp(1j * (angle[:, :, 1:] - angle[:, :, :1]))) * np.array([-1, 1])[None, None, :, None]
    wrap = np.zeros_like(data['reversals'])
    wrap[..., 1:] = np.abs(np.diff(offset, axis=-1)) > np.pi
    wrap_eligible = np.zeros_like(wrap)
    wrap_eligible[..., 1:] = data['eligibility'][..., 1:] & data['eligibility'][..., :-1]
    advance = np.zeros_like(angle)
    advance[..., 1:] = np.angle(np.exp(1j * np.diff(angle, axis=-1)))
    data.update(offset_cosine=np.cos(offset), offset_sine=np.sin(offset), wrap=wrap, wrap_eligible=wrap_eligible,
                shadow_advance=advance[:, :, 0], kick_advance=advance[:, :, 1:])
    return data


def block_metrics(data, first, last):
    window = slice(first, last + 1)
    elig = data['eligibility'][..., window]
    rows = {k: masked_mean(data[k][..., window], elig, AXES)
            for k in ('alignment', 'circular', 'reversals', 'offset_cosine', 'offset_sine')}
    rows['angular_dispersion'] = 1 - np.hypot(rows.pop('offset_cosine'), rows.pop('offset_sine'))
    rows.update(eligibility=elig.mean(axis=AXES), amplitude=data['amplitude'][..., window].mean(axis=AXES),
                wrap=masked_mean(data['wrap'][..., window], data['wrap_eligible'][..., window], AXES),
                shadow_advance=data['shadow_advance'][..., window].mean(axis=(1, 2)),
                kick_advance=data['kick_advance'][..., window].mean(axis=AXES))
    return rows


def curve_totals(data):
    mask = data['eligibility']
    rows = {k: np.where(mask, data[k], 0).sum(axis=(0, 1, 2))
            for k in ('alignment', 'circular', 'reversals')}
    rows['counts'] = mask.sum(axis=(0, 1, 2))
    return rows


def interval(values, tail, *, seed=SEED):
    values = np.asarray(values)
    if values.ndim != 1 or len(values) < 2 or not np.isfinite(values).all():
        return None
    generator = rng({'seed': seed}, 2, stream=0)
    n = len(values)
    means = np.empty(RESAMPLES)
    for start in range(0, RESAMPLES, 512):
        stop = min(start + 512, RESAMPLES)
        picks = generator.integers(n, size=(stop - start, n))
        means[start:stop] = values[picks].mean(axis=1)
    lo, hi = np.quantile(means, [tail, 1 - tail], method='linear')
    return dict(mean=float(values.mean()), lower=float(lo), upper=float(hi), sd=float(values.std(ddof=1)))


def scores(models, xi, *, batch=BATCH):
    accumulated, curves, checks = {}, {}, {}
    starts = models.starts()
    for begin in range(0, len(xi), batch):
        draw = xi[begin:begin + batch]
        data, saved = {}, {}
        for name in MODELS:
            start = starts[name]
            path, physical = models.path(name, start, draw[:, :, None, :])
            if not begin:
                checks[name] = challenge_checks(models, name, start, draw, path, physical)
            del physical
            gates = checks[name]['gates']
            expected_shape = (len(draw), *start.shape[:2], draw.shape[-1] + 1)
            gates['finite'] = (gates.get('finite', True) and path.shape == expected_shape
                               and bool(np.isfinite(path).all()))
            if name == 'revised':
                gates['positive_radii'] = gates.get('positive_radii', True) and bool((np.abs(path) > 0).all())
                saved.update({f'revised_excursion_{k}': v for k, v in
                              _extrapolation(path, draw, models.radius, models.settings).items()})
            data[name] = diagnostics(path, models)
            for key, values in curve_totals(data[name]).items():
                label = f'{name}_{key}'
                curves[label] = curves.get(label, 0) + values
            del path
        for first, last in WINDOWS:
            prefix = f'{first}_{last}'
            for name in MODELS:
                saved.update({f'{prefix}_{name}_{k}': v for k, v in block_metrics(data[name], first, last).items()})
            window = slice(first, last + 1)
            joint = (data['candidate']['eligibility'] & data['revised']['eligibility'])[..., window]
            saved[f'{prefix}_joint_eligibility'] = joint.mean(axis=AXES)
            for key in ('alignment', 'circular', 'reversals'):
                difference = (data['candidate'][key][..., window].astype(float)
                              - data['revised'][key][..., window])
                saved[f'{prefix}_paired_{key}'] = masked_mean(difference, joint, AXES)
        for key, array in saved.items():
            accumulated.setdefault(key, []).append(array)
    for name in MODELS:
        counts = curves.pop(f'{name}_counts')
        for key in ('alignment', 'circular', 'reversals'):
            label = f'{name}_{key}'
            curves[label] = np.divide(curves[label], counts, out=np.full(counts.shape, np.nan), where=counts > 0)
    blocks = {key: np.concatenate(values) for key, values in accumulated.items()}
    return blocks, curves, checks


def primary_analysis(blocks, *, checks, unique):
    prefix = '769_1024'
    planned_count = all(np.shape(v) == (BLOCKS,) for v in blocks.values()) and bool(blocks)
    estimates = {'contrast': interval(blocks[f'{prefix}_paired_alignment'], FAMILY_TAIL)}
    reasons = []
    if estimates['contrast'] is None:
        reasons.append('primary contrast unavailable')
    if not planned_count:
        reasons.append('fixed block count failed')
    if not unique:
        reasons.append('independent innovation check failed')
    for name in MODELS:
        reasons.extend(f'{name}: {k}' for k, passed in checks[name]['gates'].items() if not passed)
        amp = interval(blocks[f'{prefix}_{name}_amplitude'], FAMILY_TAIL)
        estimates[f'{name}_amplitude'] = amp
        if amp is None or amp['upper'] >= .10:
            reasons.append(f'{name}: amplitude-error bound failed')
    minimum = {k: float(blocks[f'{prefix}_{k}_eligibility'].min()) for k in ('candidate', 'joint')}
    if any(not np.isfinite(v) or v < .90 for v in minimum.values()):
        reasons.append('phase eligibility failed')
    label = decision(estimates['contrast'], reasons, MARGINS)
    label = {'candidate higher': 'candidate superiority', 'candidate lower': 'revised-circle superiority',
             'equivalent': 'equivalence', 'inconclusive due to validity': 'invalid'}.get(label, label)
    return dict(decision=label, intervals=estimates, minimum_eligibility=minimum, failed_gates=reasons)


def write_json(path, data):
    path.write_text(json.dumps(_clean(data), indent=2, allow_nan=False) + '\n')


def primary_run(protocol, out):
    models = load_models(protocol)
    out.mkdir()
    probes, probe_arrays = probe_validation(models)
    natural, natural_arrays = natural_validation(models)
    write_json(out / 'validation.json', dict(probes=probes, natural=natural, seed=VALIDATION_SEED))
    np.savez_compressed(out / 'probe-responses.npz', **probe_arrays)
    np.savez_compressed(out / 'natural-validation.npz', **natural_arrays)
    if not (probes['valid'] and natural['valid']):
        raise ValueError('calibration failed before holdout generation; see validation.json')
    xi = innovations(models)
    unique = unique_drives(xi)
    if not unique:
        raise ValueError('holdout innovations failed uniqueness or finiteness')
    blocks, curves, checks = scores(models, xi)
    primary = primary_analysis(blocks, checks=checks, unique=unique)
    np.savez_compressed(out / 'block-scores.npz', block=np.arange(len(xi)), **blocks)
    np.savez_compressed(out / 'curves.npz', step=np.arange(xi.shape[-1] + 1), **curves)
    starts = models.starts()
    np.savez_compressed(out / 'challenge-starts.npz', **starts, mode=models.anchor.q)
    write_json(out / 'primary.json', dict(seed=SEED, blocks=len(xi), phases=xi.shape[1], steps=xi.shape[2],
                                        unique_innovations=unique, innovations_sha256=sha256(xi.tobytes()).hexdigest(),
                                        checks=checks, primary=primary))
    write_json(out / 'manifest.json', dict(protocol=digest(protocol), source=digest(Path(__file__)),
                                          python=platform.python_version(), numpy=np.__version__,
                                          longdouble_bits=np.finfo(np.longdouble).nmant + 1,
                                          artifacts={p.name: digest(p) for p in sorted(out.iterdir())}))
    return primary


def verify_primary(out):
    manifest = json.loads((out / 'manifest.json').read_text())
    for name, expected in manifest['artifacts'].items():
        _verify(out / name, expected)
    summary = json.loads((out / 'primary.json').read_text())
    validation = json.loads((out / 'validation.json').read_text())
    if not (manifest['protocol'] == PROTOCOL_HASH and summary['seed'] == SEED
            and summary['blocks'] == BLOCKS and summary['unique_innovations']
            and validation['probes']['valid'] and validation['natural']['valid']):
        raise ValueError('frozen validation, protocol or sample mismatch')
    with np.load(out / 'block-scores.npz') as f:
        if not np.array_equal(f['block'], np.arange(BLOCKS)):
            raise ValueError('independent block IDs do not match protocol')
        primary = primary_analysis(f, checks=summary['checks'], unique=summary['unique_innovations'])
    if primary != summary['primary']:
        raise ValueError('primary result does not match archived blocks')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('primary', 'verify'))
    parser.add_argument('--protocol', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'verify':
        result = verify_primary(args.out)['primary']
    else:
        if args.protocol is None:
            parser.error('--protocol is required for primary')
        result = primary_run(args.protocol, args.out)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
