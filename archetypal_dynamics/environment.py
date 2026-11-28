"""Execute the frozen 1E experiment; reporting reads its artifacts separately."""
import argparse
import hashlib
import json
import math
import platform
import sys
from importlib.metadata import version
from pathlib import Path

import numpy as np

from .confirmation_core import matched_resonator
from .environment_metrics import (
    Polygon, durable_return, geometry_counts, geometry_record, pair_decision,
    pair_flags, peak_return_excess, temporal_record, total_variation,
)
from .experiment import write_csv
from .geometry_math import from_modal, modal_basis, to_modal
from .geometry_metrics import RadialReference
from .model import linear_spectral_radius, simulate


CONDITIONS = ('candidate', 'baseline', 'linear', 'ablated')
ENDPOINTS = ('B', 'C', *CONDITIONS[1:])


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read_config(raw):
    c = json.loads(raw)
    decimals = json.loads(raw, parse_float=str)
    for key in ('seed', 'pairs', 'burn', 'samples', 'polygon_vertices', 'phase_count', 'recovery_steps',
                'recovery_hold', 'sectors', 'temporal_lag', 'temporal_min_lag', 'acf_horizon'):
        if type(c[key]) is not int or c[key] < (0 if key in ('seed', 'burn') else 1):
            raise ValueError(f'invalid {key}')
    for key in ('initial_box', 'reference_gap_max', 'reference_defect_max', 'reference_center_min',
                'fine_distance_max', 'precision_distance_max', 'recovery_tolerance', 'tight_tube',
                'primary_tube', 'min_tube_occupancy', 'min_sector_mass', 'history_tv_max',
                'control_margin', 'scaled_return_radius', 'temporal_control_margin', 'test_level'):
        if type(c[key]) not in (float, int) or not math.isfinite(c[key]) or c[key] <= 0:
            raise ValueError(f'invalid {key}')
    if tuple(c[k] for k in ('candidate_g', 'baseline_g', 'b', 'alpha', 'nominal_sigma')) != (1.2, .95, .6, .15, .5):
        raise ValueError('model or nominal drive does not match the reference design')
    sigmas, impulses = c['sigmas'], c['impulses']
    if (any(type(v) not in (float, int) or not math.isfinite(v) for v in sigmas + impulses)
            or sigmas != sorted(set(sigmas)) or sigmas[0] != 0 or .5 not in sigmas
            or not any(0 < v < .5 for v in sigmas) or max(sigmas) <= .5
            or len(set(impulses)) != len(impulses) or not min(impulses) < 0 < max(impulses)
            or 0 in impulses or c['samples'] <= max(c['acf_horizon'], c['temporal_lag'], 1)
            or c['temporal_min_lag'] > c['acf_horizon']
            or c['polygon_vertices'] < 3 or c['recovery_hold'] > c['recovery_steps']
            or c['tight_tube'] >= c['primary_tube'] or not 0 < c['test_level'] < 1
            or not 0 < c['initial_box'] <= 1 or c['sectors']*c['min_sector_mass'] > 1
            or max(c['min_tube_occupancy'], c['control_margin'], c['temporal_control_margin'], c['history_tv_max']) > 1):
        raise ValueError('inconsistent experiment grid or tolerances')
    c['temporal_control_margin'] = str(decimals['temporal_control_margin'])
    c['control_margin'] = str(decimals['control_margin'])
    return c


def member_rng(seed, cell, pair, member, stream):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, cell, pair, member, stream])))


def path(start, forcing, params, *, linear=False):
    return np.column_stack(simulate(*start, forcing, **params, linear=linear))


def checked_precision(start, forcing, params, expected_distances, polygon, selection, tolerance):
    if np.finfo(np.longdouble).nmant <= np.finfo(np.float64).nmant:
        return dict(valid=False, max_distance_difference=None, reason='longdouble not wider than float64')
    g, b, alpha = (np.longdouble(str(params[key])) for key in ('g', 'b', 'alpha'))
    extended = np.empty((len(forcing)+1, 2), dtype=np.longdouble)
    extended[0] = start
    for i, value in enumerate(forcing):
        x, h = extended[i]
        extended[i+1] = np.tanh(g*x-b*h+np.longdouble(value)), (1-alpha)*h+alpha*x
    if not np.isfinite(extended).all():
        return dict(valid=False, max_distance_difference=None, reason='nonfinite extended trajectory')
    discrepancy = float(np.max(np.abs(polygon.distances(extended[selection])-expected_distances)))
    return dict(valid=discrepancy <= tolerance, max_distance_difference=discrepancy,
                reason=None if discrepancy <= tolerance else 'extended-distance discrepancy exceeds tolerance')


def read_reference(directory, cfg, params, q):
    archived = json.loads((directory/'config.json').read_text())
    summary = json.loads((directory/'summary.json').read_text())
    n, k = archived['candidate_burn'], archived['candidate_block']
    with np.load(directory/'candidate.npz') as f:
        block = f['paths'][0, n+1:n+k+1]
    if block.shape != (k, 2) or not np.isfinite(block).all():
        raise ValueError('archived geometry has missing or nonfinite states')
    z = to_modal(block, q)
    ref = RadialReference(z)
    count = cfg['polygon_vertices']
    angles = 2*np.pi*np.arange(2*count)/(2*count)
    fine = Polygon(from_modal(ref.radius_at(angles)*np.exp(1j*angles), q))
    polygon = Polygon(fine.vertices[::2].copy())
    x, h = polygon.vertices.T
    g, b, alpha = (params[key] for key in ('g', 'b', 'alpha'))
    mapped = np.column_stack((np.tanh(g*x-b*h), (1-alpha)*h+alpha*x))
    center = float(polygon.distances([[0, 0]])[0])
    defect = float(polygon.distances(mapped).max())
    reasons = []
    if any(archived[key] != cfg[key] for key in ('candidate_g', 'b', 'alpha')):
        reasons.append('archived model parameters mismatch')
    if summary['candidate']['attraction'] != 'supported' or summary['precision']['candidate'] != 'supported':
        reasons.append('required 1D attraction or precision support absent')
    if ref.max_gap > cfg['reference_gap_max'] or center < cfg['reference_center_min'] or defect > cfg['reference_defect_max']:
        reasons.append('reference coverage, center distance or one-step defect gate failed')
    return block, z, polygon, fine, dict(valid=not reasons, reasons=reasons, modal_gap=float(ref.max_gap),
                                         center_distance=center, map_defect=defect)


def impulse_run(cfg, params, q, block, z, polygon, fine, reference_valid, out):
    rows, paths, distances, shadows, drives = [], [], [], [], []
    tail = cfg['recovery_hold']
    tolerance = cfg['recovery_tolerance']
    zero = np.zeros(cfg['recovery_steps'])
    for phi, target in enumerate(2*np.pi*np.arange(cfg['phase_count'])/cfg['phase_count']):
        index = int(np.argmin(np.abs(np.angle(z*np.exp(-1j*target)))))
        start = block[index]
        shadow = path(start, zero, params)
        shadows.append(shadow)
        for impulse in cfg['impulses']:
            e = zero.copy()
            e[0] = impulse
            states = path(start, e, params)
            valid = bool(np.isfinite(states).all() and np.isfinite(shadow).all())
            primary = polygon.distances(states) if valid else np.full(len(states), np.nan)
            alternate = fine.distances(states) if valid else primary
            error = float(np.max(np.abs(primary-alternate))) if valid else None
            eligible = valid and bool(primary[0] <= tolerance and alternate[0] <= tolerance)
            audit = (checked_precision(start, e, params, primary, polygon, slice(None), cfg['precision_distance_max'])
                     if valid and phi == 0 else None)
            passed_gate = eligible and error <= cfg['fine_distance_max'] and (audit is None or audit['valid'])
            first = durable_return(primary, tolerance, tail) if eligible else None
            fine_first = durable_return(alternate, tolerance, tail) if eligible else None
            phase_end = (float(np.angle(to_modal(states[-1], q)/to_modal(shadow[-1], q)))
                         if valid and np.all(np.any(np.stack((states[-1], shadow[-1])) != 0, axis=1)) else None)
            rows.append(dict(phase=phi, target=float(target), actual=float(np.angle(z[index]) % (2*np.pi)),
                             reference_index=index, impulse=impulse, valid=bool(passed_gate),
                             peak=float(primary[1:].max()) if valid else None, recovery=first,
                             fine_recovery=fine_first, phase_end=phase_end, fine_error=error, precision=audit,
                             reason=None if passed_gate else 'nonfinite, off-reference start or numerical disagreement'))
            drives.append(e)
            distances.append(primary)
            paths.append(states)
    np.savez_compressed(out/'impulses.npz', paths=paths, distance=distances, shadows=shadows, forcing=drives)
    write_csv(out/'impulses.csv', list(rows[0]), rows)
    decision = 'inconclusive'
    if reference_valid and all(r['valid'] and ((r['recovery'] is None) == (r['fine_recovery'] is None)) for r in rows):
        decision = 'supported' if all(r['recovery'] is not None for r in rows) else 'unsupported'
    return dict(status=decision, successes=sum(r['recovery'] is not None and r['valid'] for r in rows), trials=len(rows), rows=rows)


def noise_run(cfg, params, q, polygon, fine, out, reference):
    n, burn, samples = (cfg[key] for key in ('pairs', 'burn', 'samples'))
    nsteps = burn+samples
    keep = slice(burn+1, None)
    nominal = cfg['nominal_sigma']
    full = params
    controls = (full, dict(full, g=cfg['baseline_g']), matched_resonator(cfg), dict(full, b=0.))
    stability = linear_spectral_radius(**controls[2])
    if not stability < 1:
        raise ValueError('linear control is unstable')
    cells, all_members, all_pairs = [], [], []
    deterministic_ok = False
    lags = range(cfg['temporal_min_lag'], cfg['acf_horizon']+1)
    for cell, sigma in enumerate(cfg['sigmas']):
        starts = np.empty((n, 2, 2))
        innovation = np.empty((n, 2, nsteps))
        state = np.empty((4, n, 2, nsteps+1, 2))
        distance = np.full((4, n, 2, samples), np.nan)
        flags, alternatives, pair_rows, records = [], [], [], []
        gates = [True]*len(CONDITIONS)
        deterministic_coverage = True
        audit = None
        for pair in range(n):
            counts = [[None, None] for _ in CONDITIONS]
            fine_counts = [[None, None] for _ in CONDITIONS]
            excesses = [[None, None] for _ in CONDITIONS]
            for m in range(2):
                s = member_rng(cfg['seed'], cell, pair, m, 0).uniform(-cfg['initial_box'], cfg['initial_box'], 2)
                z = member_rng(cfg['seed'], cell, pair, m, 1).standard_normal(nsteps)
                starts[pair, m], innovation[pair, m] = s, z
                e = sigma*z
                for i, (label, control) in enumerate(zip(CONDITIONS, controls, strict=True)):
                    states = path(s, e, control, linear=(i == 2))
                    state[i, pair, m] = states
                    take = states[keep]
                    valid = bool(np.isfinite(states).all() and (i == 2 or np.all(np.abs(states) <= 1)))
                    row = dict(sigma=sigma, pair=pair, member=m, condition=label, valid=valid)
                    if valid:
                        d = polygon.distances(take)
                        fd = fine.distances(take)
                        angle = np.angle(to_modal(take, q))
                        distance[i, pair, m] = d
                        c = geometry_counts(d, angle, cfg)
                        fc = geometry_counts(fd, angle, cfg)
                        split = samples//2
                        a = geometry_counts(d[:split], angle[:split], cfg)/split
                        b = geometry_counts(d[split:], angle[split:], cfg)/(samples-split)
                        error = float(np.max(np.abs(d-fd)))
                        counts[i][m], fine_counts[i][m] = c, fc
                        if sigma == 0 and i == 0:
                            deterministic_coverage &= min(c[:, :2].sum(), fc[:, :2].sum())/samples >= .99
                        if sigma == nominal and pair == 0 and m == 0 and i == 0:
                            audit = checked_precision(s, e, control, d, polygon, keep, cfg['precision_distance_max'])
                        shuffled = take[member_rng(cfg['seed'], cell, pair, m, 2+i).permutation(samples)]
                        temporal = temporal_record(take, cfg['temporal_lag'], cfg['acf_horizon'], cfg['primary_tube'])
                        null = temporal_record(shuffled, cfg['temporal_lag'], cfg['acf_horizon'], cfg['primary_tube'])
                        if sigma > 0:
                            excess, peak_lag = peak_return_excess(take, shuffled, lags, cfg['scaled_return_radius'])
                            excesses[i][m] = excess
                            row.update(scaled_return_excess=None if excess is None else float(excess), peak_lag=peak_lag)
                        row.update(geometry_record(d, c, total_variation(a,b)), fine_error=error,
                                   amplitude_q=np.quantile(np.linalg.norm(take, axis=1), [.1,.5,.9]).tolist(),
                                   **temporal, shuffled_return=null['return_fraction'], shuffled_acf=null['acf'],
                                   valid=error <= cfg['fine_distance_max'],
                                   reason=None if error <= cfg['fine_distance_max'] else 'polygon resolutions disagree')
                    else:
                        row['reason'] = 'nonfinite or unbounded nonlinear states'
                    records.append(row)
                    gates[i] &= row['valid']
            result, tv, deltas = pair_flags(counts, excesses, cfg)
            comparison, _, _ = pair_flags(fine_counts, excesses, cfg)
            flags.append(result)
            alternatives.append(comparison)
            cand = [r for r in records[-8:] if r['condition'] == 'candidate']
            pair_rows.append(dict(sigma=sigma, pair=pair, tv=tv, **result,
                                  **deltas,
                                  amplitude_median_diff=(abs(cand[0]['amplitude_q'][1]-cand[1]['amplitude_q'][1])
                                                         if all('amplitude_q' in r for r in cand) else None),
                                  return_diff=(abs(cand[0]['return_fraction']-cand[1]['return_fraction'])
                                               if all('return_fraction' in r for r in cand) else None)))
        drives_valid = bool(np.isfinite(innovation).all() and len(np.unique(innovation.reshape(2*n,-1), axis=0)) == 2*n)
        if sigma == 0:
            deterministic_ok = bool(gates[0] and deterministic_coverage)
        base_gate = reference['valid'] and drives_valid and gates[0] and deterministic_ok and (
            sigma != nominal or audit is not None and audit['valid'])
        decisions = {}
        for label in ENDPOINTS:
            valid = base_gate and (label not in CONDITIONS or gates[CONDITIONS.index(label)])
            normal = pair_decision([r[label] for r in flags], cfg['test_level'], valid=valid)
            refined = pair_decision([r[label] for r in alternatives], cfg['test_level'], valid=valid)
            agree = normal['status'] == refined['status']
            normal.update(fine_status=refined['status'], resolution_agrees=agree)
            if not agree:
                normal.update(status='inconclusive', interval=None, tail=None)
            decisions[label] = normal
        mechanisms = [decisions[key]['status'] for key in CONDITIONS[1:]]
        joint = ('inconclusive' if 'inconclusive' in mechanisms else
                 'supported' if all(v == 'supported' for v in mechanisms) else 'unsupported')
        np.savez_compressed(out/f'noise-{cell}.npz', starts=starts, innovations=innovation, forcing=sigma*innovation,
                            states=state, distances=distance)
        cells.append(dict(index=cell, sigma=sigma, primary=sigma == nominal, decisions=decisions, D=joint,
                          precision=audit, drives_valid=drives_valid, condition_gates=dict(zip(CONDITIONS, gates, strict=True)),
                          deterministic_gate=deterministic_ok))
        all_members.extend(records)
        all_pairs.extend(pair_rows)
    for name, rows in [('members', all_members), ('pairs', all_pairs)]:
        fields = list(dict.fromkeys(k for row in rows for k in row))
        write_csv(out/f'{name}.csv', fields, rows)
        (out/f'{name}.json').write_text(json.dumps(rows, allow_nan=False)+'\n')
    return cells, dict(zip(CONDITIONS, controls, strict=True)), stability


def run(config, reference, out):
    if out.exists() and any(out.iterdir()):
        raise ValueError('output directory is not empty')
    raw = config.read_bytes()
    protocol = config.with_name('protocol.md').read_bytes()
    cfg = read_config(raw)
    params = dict(g=cfg['candidate_g'], b=cfg['b'], alpha=cfg['alpha'])
    q = modal_basis(params['g'], cfg)
    out.mkdir(parents=True, exist_ok=True)
    (out/'config.json').write_bytes(raw)
    (out/'protocol.md').write_bytes(protocol)
    reference_files = ('config.json', 'summary.json', 'candidate.npz', 'manifest.json')
    fingerprints = {name:digest(reference/name) for name in reference_files if (reference/name).is_file()}
    try:
        block, z, polygon, fine, ref = read_reference(reference, cfg, params, q)
    except (OSError, ValueError, KeyError, IndexError) as exc:
        summary = dict(reference=dict(valid=False, reasons=[str(exc)]),
                       decisions=dict.fromkeys('ABCD', 'inconclusive'), cells=[])
    else:
        np.savez_compressed(out/'reference.npz', vertices=polygon.vertices, fine_vertices=fine.vertices, block=block)
        impulse = impulse_run(cfg, params, q, block, z, polygon, fine, ref['valid'], out)
        cells, controls, stability = noise_run(cfg, params, q, polygon, fine, out, ref)
        nominal = next(cell for cell in cells if cell['primary'])
        summary = dict(reference=ref, impulse=impulse, cells=cells, controls=controls, linear_radius=stability,
                       decisions=dict(A=impulse['status'], B=nominal['decisions']['B']['status'],
                                      C=nominal['decisions']['C']['status'], D=nominal['D']))
    (out/'summary.json').write_text(json.dumps(summary, indent=2, allow_nan=False)+'\n')
    package = Path(__file__).parent
    names = ('environment', 'environment_metrics', 'environment_report', 'model', 'analysis', 'experiment',
             'geometry_math', 'geometry_metrics', 'confirmation_core')
    manifest = dict(seed=cfg['seed'], stream_scheme='PCG64: [seed, noise_index, pair, member, stream]',
                    python=platform.python_version(), platform=platform.platform(), numpy=np.__version__,
                    matplotlib=version('matplotlib'), longdouble_mantissa_bits=np.finfo(np.longdouble).nmant+1,
                    sources={f'{name}.py':digest(package/f'{name}.py') for name in names},
                    reference=fingerprints, replay_config=cfg,
                    artifacts={p.name:digest(p) for p in sorted(out.iterdir()) if p.is_file()})
    (out/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('config', 'reference', 'out'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        summary = run(args.config, args.reference, args.out)
    except (OSError, TypeError, ValueError, KeyError, IndexError) as exc:
        print(f'001E: {exc}', file=sys.stderr)
        return 2
    print(json.dumps(summary['decisions']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
