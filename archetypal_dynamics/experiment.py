"""Preregistered experiment, pair-level decisions, and replay artifacts."""

import csv
import hashlib
from decimal import Decimal
from fractions import Fraction
from importlib.metadata import version
import json
import math
from pathlib import Path
import platform
from statistics import median
import sys

import numpy as np

from .analysis import (
    Recurrence, error_gate, iaaft, joint_decision, margin_exceeded, recurrence, sign_test_tail,
    wilson_interval,
)
from .model import linear_spectral_radius, simulate

CONTROLS = ('linear', 'ablated', 'shuffle', 'iaaft')
STREAMS = {0: 'initial states', 1: 'innovations', 2: 'shuffle', 3: 'IAAFT permutation'}


def load_config(raw):
    cfg = json.loads(raw, parse_float=Decimal, parse_constant=lambda token: Decimal(token))
    if not isinstance(cfg, dict):
        raise ValueError('config must be a JSON object')

    def number(value, key):
        if type(value) not in (int, Decimal) or not math.isfinite(float(value)):
            raise ValueError(f'{key} must contain finite numbers')
        return float(value)

    if not isinstance(cfg['experiment_id'], str) or not cfg['experiment_id'].strip():
        raise ValueError('experiment_id must be a nonempty string')
    for key in ('seed', 'burn', 'pairs', 'samples', 'length', 'iaaft_max_iter'):
        minimum = 0 if key in ('seed', 'burn') else 1
        if type(cfg[key]) is not int or cfg[key] < minimum:
            raise ValueError(f'{key} must be an integer >= {minimum}')
    if cfg['length'] > cfg['samples']:
        raise ValueError('length must not exceed samples')
    for key in ('g', 'b', 'alpha', 'sigma', 'epsilon', 'effect_margin',
                'test_level', 'iaaft_max_error'):
        value = cfg[key]
        cfg[key] = number(value, key)
        if key == 'effect_margin':
            cfg[key] = Fraction(value)
    for key in ('g_grid', 'sigma_grid'):
        values = cfg[key]
        if not isinstance(values, list) or not values:
            raise ValueError(f'{key} must be a nonempty array')
        cfg[key] = [number(value, key) for value in values]
        if len(set(cfg[key])) != len(values):
            raise ValueError(f'{key} must not contain duplicates')
    if cfg['g'] not in cfg['g_grid'] or cfg['sigma'] not in cfg['sigma_grid']:
        raise ValueError('baseline must appear in the grid')
    if cfg['b'] < 0 or not 0 < cfg['alpha'] < 1 or min(cfg['sigma_grid']) <= 0:
        raise ValueError('require b >= 0, 0 < alpha < 1, and positive sigma values')
    for key in ('epsilon', 'effect_margin', 'iaaft_max_error'):
        if not 0 <= cfg[key] <= 1:
            raise ValueError(f'{key} must be in [0, 1]')
    if not 0 < cfg['test_level'] < 1:
        raise ValueError('test_level must be in (0, 1)')
    for g in cfg['g_grid']:
        radius = linear_spectral_radius(g, cfg['b'], cfg['alpha'])
        if not radius < 1:
            raise ValueError(f'unstable linear dynamics at g={g}: spectral radius {radius}')
    return cfg


def rng(seed, pair, member, stream):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, pair, member, stream])))


def paired_differences(scores, control, pairs):
    differences, missing = [], []
    for pair in range(pairs):
        full, other = scores[pair, 'full'], scores[pair, control]
        differences.append(full.S - other.S if full.valid and other.valid else None)
        for condition, score in (('full', full), (control, other)):
            if not score.valid:
                missing.append({'pair': pair, 'condition': condition, 'reason': score.reason})
    return differences, missing


def sensitivity_cell(g, sigma, scores, pairs):
    differences, missing = paired_differences(scores, 'linear', pairs)
    return {'g': g, 'sigma': sigma, 'median_difference': None if missing else median(differences),
            'missing': missing}


def baseline_summary(cfg, scores, errors):
    pairs = cfg['pairs']
    contrasts, rows = {}, []
    for control in CONTROLS:
        differences, missing = paired_differences(scores, control, pairs)
        rows.extend({'pair': pair, 'control': control, 'difference': delta}
                    for pair, delta in enumerate(differences))
        entry = dict.fromkeys(('median_difference', 'k', 'tail', 'success_proportion', 'wilson_95'))
        entry.update(pairs=pairs, missing=missing)
        if not missing:
            k = 0
            for pair in range(pairs):
                full, other = scores[pair, 'full'], scores[pair, control]
                k += margin_exceeded(full.K, full.D, other.K, other.D, cfg['effect_margin'])
            entry.update(median_difference=median(differences), k=k, tail=sign_test_tail(k, pairs),
                         success_proportion=k / pairs, wilson_95=wilson_interval(k, pairs))
        contrasts[control] = entry

    invalid = [{'pair': pair, 'condition': condition, 'reason': score.reason}
               for (pair, condition), score in scores.items() if not score.valid]
    indexed = []
    for pair in range(pairs):
        for member in range(2):
            error, iterations, reason = errors.get((pair, member), (None, None, 'missing spectrum error'))
            if error is None or not math.isfinite(error):
                error, reason = None, reason or 'missing or nonfinite spectrum error'
            indexed.append({'pair': pair, 'member': member, 'error': error, 'iterations': iterations,
                            'reason': reason})
    finite = [row['error'] for row in indexed if row['error'] is not None]
    above = sum(error > cfg['iaaft_max_error'] for error in finite)
    missing = 2*pairs - len(finite)
    spectrum_ok = error_gate([row['error'] for row in indexed], cfg['iaaft_max_error'])
    gate = not invalid and spectrum_ok
    quality = {'gate_passed': gate, 'invalid_baseline': invalid, 'surrogate_errors': indexed,
               'finite': len(finite), 'total': 2*pairs, 'median': median(finite) if finite else None,
               'maximum': max(finite, default=None), 'above_threshold': above, 'missing': missing}
    without_match = [pair for pair in range(pairs) if scores[pair, 'full'].valid
                     and scores[pair, 'full'].K == scores[pair, 'full'].exact]
    decision = joint_decision(baseline_valid=not invalid, gate_passed=spectrum_ok,
                              tails=[c['tail'] for c in contrasts.values()],
                              k_exceeds_exact_all=not without_match, test_level=cfg['test_level'])
    return {'decision': decision, 'contrasts': contrasts, 'quality': quality,
            'full_pairs_without_nonidentical_match': without_match}, rows


def simulate_cell(cfg, g, sigma, z, initial, baseline):
    pairs, _, transitions = z.shape
    burn, samples = cfg['burn'], cfg['samples']
    retained = slice(burn + 1, burn + samples + 1)
    arrays = {'z': z, 'e': sigma * z}
    mechanisms = ('full', 'linear', 'ablated') if baseline else ('full', 'linear')
    conditions = (*mechanisms, 'shuffle', 'iaaft') if baseline else mechanisms
    scores, errors = {}, {}
    for condition in mechanisms:
        for state in ('x', 'h'):
            arrays[f'{condition}_{state}'] = np.empty((pairs, 2, transitions + 1))
    if baseline:
        for condition in ('shuffle', 'iaaft'):
            arrays[f'{condition}_x'] = np.full((pairs, 2, samples), np.nan)

    for pair in range(pairs):
        invalid = {}
        for member in range(2):
            idx = pair, member
            for condition in mechanisms:
                x, h = simulate(*initial[idx], arrays['e'][idx], g=g,
                                b=0 if condition == 'ablated' else cfg['b'], alpha=cfg['alpha'],
                                linear=condition == 'linear')
                arrays[f'{condition}_x'][idx] = x
                arrays[f'{condition}_h'][idx] = h
                if not all(np.isfinite(series).all() for series in (arrays['e'][idx], x, h)):
                    invalid.setdefault(condition, []).append(f'member {member}: nonfinite simulation')
            if baseline:
                x = arrays['full_x'][idx][retained]
                arrays['shuffle_x'][idx] = rng(cfg['seed'], *idx, 2).permutation(x)
                try:
                    surrogate, iterations, error = iaaft(x, rng(cfg['seed'], *idx, 3),
                                                         max_iter=cfg['iaaft_max_iter'])
                except ValueError as exc:
                    errors[idx] = None, None, str(exc)
                    invalid.setdefault('iaaft', []).append(f'member {member}: {exc}')
                else:
                    arrays['iaaft_x'][idx] = surrogate
                    errors[idx] = error, iterations, None
        for condition in conditions:
            reason = list(invalid.get(condition, ()))
            if condition in ('shuffle', 'iaaft'):
                reason.extend(invalid.get('full', ()))
            if reason:
                score = Recurrence(None, None, None, None, False, '; '.join(reason))
            else:
                traces = arrays[f'{condition}_x'][pair]
                if condition in mechanisms:
                    traces = traces[:, retained]
                score = recurrence(*traces, length=cfg['length'], epsilon=cfg['epsilon'])
            scores[pair, condition] = score
    return arrays, scores, errors


def write_csv(path, fields, rows):
    with path.open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, payload):
    path.write_text(json.dumps(payload, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def run(config_path, out):
    config_raw = config_path.read_bytes()
    protocol_raw = config_path.with_name('protocol.md').read_bytes()
    if not protocol_raw.decode('utf-8').strip():
        raise ValueError('protocol.md must be nonempty UTF-8 text')
    cfg = load_config(config_raw)
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError(f'output must be absent or an empty directory: {out}')
    from .presentation import publish

    out.mkdir(parents=True, exist_ok=True)
    (out / 'config.json').write_bytes(config_raw)
    (out / 'protocol.md').write_bytes(protocol_raw)
    pairs = cfg['pairs']
    initial = np.empty((pairs, 2, 2))
    z = np.empty((pairs, 2, cfg['burn'] + cfg['samples']))
    for pair in range(pairs):
        for member in range(2):
            initial[pair, member] = rng(cfg['seed'], pair, member, 0).uniform(-1, 1, 2)
            z[pair, member] = rng(cfg['seed'], pair, member, 1).standard_normal(z.shape[-1])
    sensitivity, score_rows, cells = [], [], []
    for gi, g in enumerate(cfg['g_grid']):
        for si, sigma in enumerate(cfg['sigma_grid']):
            cell = f'g{gi}-sigma{si}'
            nominal = (g, sigma) == (cfg['g'], cfg['sigma'])
            arrays, scores, errors = simulate_cell(cfg, g, sigma, z, initial, nominal)
            np.savez_compressed(out / f'{cell}.npz', **arrays)
            cells.append({'cell': cell, 'g': g, 'sigma': sigma, 'baseline': nominal, 'file': f'{cell}.npz'})
            sensitivity.append(sensitivity_cell(g, sigma, scores, pairs))
            for (pair, condition), score in scores.items():
                row = {'cell': cell, 'g': g, 'sigma': sigma, 'pair': pair, 'condition': condition,
                       **score._asdict()}
                if condition == 'iaaft':
                    for member in range(2):
                        error, iterations, _ = errors[pair, member]
                        row[f'iaaft_error_{member}'] = error if error is not None and math.isfinite(error) else None
                        row[f'iaaft_iterations_{member}'] = iterations
                score_rows.append(row)
            if nominal:
                baseline, baseline_scores = arrays, scores
                summary, contrasts = baseline_summary(cfg, scores, errors)
    summary['sensitivity'] = sensitivity
    write_csv(out / 'scores.csv', ['cell', 'g', 'sigma', 'pair', 'condition', 'D', 'K', 'exact', 'S',
                                  'valid', 'reason', 'iaaft_error_0', 'iaaft_iterations_0',
                                  'iaaft_error_1', 'iaaft_iterations_1'], score_rows)
    write_csv(out / 'contrasts.csv', ['pair', 'control', 'difference'], contrasts)
    write_json(out / 'summary.json', summary)
    files = {name: Path(__file__).with_name(name).read_bytes() for name in
             ('model.py', 'analysis.py', 'experiment.py', 'presentation.py', '__main__.py')}
    files.update({'config.json': config_raw, 'protocol.md': protocol_raw})
    write_json(out / 'manifest.json', {
        'experiment_id': cfg['experiment_id'], 'sha256': {name: hashlib.sha256(data).hexdigest()
                                                          for name, data in files.items()},
        'python': sys.version, 'platform': platform.platform(),
        'dependencies': {name: version(name) for name in ('numpy', 'matplotlib')},
        'rng': {'generator': 'PCG64', 'seed_sequence': ['seed', 'pair', 'member', 'stream'],
                'streams': STREAMS, 'index_base': 0},
        'axes': ['pair', 'member', 'time'], 'cells': cells,
    })
    publish(out, cfg, summary, baseline, baseline_scores)
    return summary['decision']
