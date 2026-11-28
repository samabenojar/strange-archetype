"""Run the frozen Milestone 1B measurement and mechanism diagnostics."""

import argparse
import hashlib
from importlib.metadata import version
import json
import math
from pathlib import Path
import platform
from statistics import median
import sys

import numpy as np

from .analysis import iaaft, recurrence, wilson_interval
from .diagnostic_core import (
    BENCHMARKS, benchmark, impulse, logistic_diagnostic, phase_surrogate, raw_recurrence,
    stream_rng, trace_metrics,
)
from .experiment import write_csv, write_json
from .model import linear_spectral_radius, simulate

METRICS = ('S', 'sd', 'lag1', 'peak', 'gain')
PARAMETERS = ('g', 'b', 'alpha', 'sigma')
PAIR_FIELDS = ['experiment', 'group', 'condition', 'pair', 'D', 'K', 'exact', *METRICS,
               'floor_members', 'recurrence_reason', 'trace_reason']
AUDIT_FIELDS = ['group', 'mode', 'length', 'epsilon', 'pair', 'D', 'K', 'S', 'reason']


def read_config(raw):
    cfg = json.loads(raw)

    def numeric(value, key, lower, upper, *, strict=False):
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f'{key} must be a finite number')
        if not (lower < value < upper if strict else lower <= value <= upper):
            raise ValueError(f'{key} out of range')
        return value

    def integer(key, minimum):
        value = cfg[key]
        if type(value) is not int or value < minimum:
            raise ValueError(f'{key} must be an integer >= {minimum}')

    if not isinstance(cfg, dict):
        raise ValueError('config must be an object')
    for key in ('seed', 'burn', 'max_false_positives'):
        integer(key, 0)
    for key in ('pairs', 'period', 'recurrence_length', 'peak_lag_min', 'peak_lag_max',
                'min_successes', 'iaaft_max_iter'):
        integer(key, 1)
    for key in ('samples', 'impulse_steps'):
        integer(key, 4 if key == 'impulse_steps' else 32)
    if not (cfg['peak_lag_min'] <= cfg['peak_lag_max'] < cfg['samples'] - 1):
        raise ValueError('lag range must leave at least two observations')
    if cfg['recurrence_length'] > cfg['samples'] or max(cfg['min_successes'], cfg['max_false_positives']) > cfg['pairs']:
        raise ValueError('window or count larger than sample size')
    for key in ('recurrence_epsilon', 'periodicity_threshold', 'prediction_gain_threshold', 'iaaft_max_error'):
        numeric(cfg[key], key, 0, 1)
    for key in ('ar_gain', 'ridge'):
        numeric(cfg[key], key, 0, 1, strict=True)
    for key in ('chaotic_r', 'cycle_r'):
        numeric(cfg[key], key, 0, 4)
    for key in ('lengths', 'epsilons', 'impulse_amplitudes'):
        values = cfg[key]
        if not isinstance(values, list) or not values:
            raise ValueError(f'{key} must be a nonempty list')
        if key == 'lengths':
            if any(type(v) is not int or not 1 <= v <= cfg['samples'] for v in values):
                raise ValueError('lengths must be positive supported windows')
        else:
            for v in values:
                numeric(v, key, 0, 1 if key == 'epsilons' else math.inf, strict=key == 'impulse_amplitudes')
        if len(set(values)) != len(values):
            raise ValueError(f'duplicate {key}')
    if len(cfg['impulse_amplitudes']) != 2:
        raise ValueError('need two impulse amplitudes')
    for key in ('baseline', 'sweep'):
        if not isinstance(cfg[key], dict) or set(cfg[key]) != set(PARAMETERS):
            raise ValueError(f'{key} must supply g, b, alpha, sigma')
    bounds = {'g': (-math.inf, math.inf, False), 'b': (0, math.inf, False),
              'alpha': (0, 1, True), 'sigma': (0, math.inf, True)}
    for key in PARAMETERS:
        base = numeric(cfg['baseline'][key], key, *bounds[key][:2], strict=bounds[key][2])
        variants = cfg['sweep'][key]
        if not isinstance(variants, list) or not variants:
            raise ValueError(f'sweep {key} must be a nonempty list')
        for v in variants:
            numeric(v, key, *bounds[key][:2], strict=bounds[key][2])
        if len(set([base, *variants])) != len(variants) + 1:
            raise ValueError(f'duplicate sweep {key}')
    return cfg


def median_finite(values):
    observed = [float(v) for v in values if v is not None and math.isfinite(v)]
    return median(observed) if observed else None


def pair_measure(x, cfg, experiment, group, condition, pair):
    result = recurrence(*x, length=cfg['recurrence_length'], epsilon=cfg['recurrence_epsilon'])
    rows, reasons = [], []
    for member, trace in enumerate(x):
        try:
            rows.append(trace_metrics(trace, cfg))
        except ValueError as exc:
            reasons.append(f'member {member}: {exc}')
    output = {'experiment': experiment, 'group': group, 'condition': condition, 'pair': pair,
              'D': result.D, 'K': result.K, 'exact': result.exact, 'S': result.S,
              'recurrence_reason': result.reason, 'trace_reason': '; '.join(reasons) or None,
              'floor_members': sum(bool(row['floor']) for row in rows)}
    for key in METRICS[1:]:
        vals = [row[key] for row in rows]
        output[key] = float(sum(vals) / 2) if len(vals) == 2 and None not in vals else None
    return output


def medians(rows):
    return {key: median_finite(row[key] for row in rows) for key in METRICS}


def difference(left, right, key):
    return [a[key] - b[key] if a[key] is not None and b[key] is not None else None
            for a, b in zip(left, right, strict=True)]


def check(values, passed, cfg, *, reason=None):
    pairs = cfg['pairs']
    if reason or len(values) != pairs or any(v is None or not math.isfinite(v) for v in values):
        return {'successes': None, 'pairs': pairs, 'interval': None, 'median': median_finite(values),
                'reason': reason or 'missing or invalid pair-level measurement'}
    k = sum(bool(passed(v)) for v in values)
    return {'successes': k, 'pairs': pairs, 'interval': list(wilson_interval(k, pairs)),
            'median': median_finite(values), 'reason': None}


def criterion(checks, acceptance, *, reasons=()):
    invalid = [*reasons, *(f'{label}: {row["reason"]}' for label, row in checks.items() if row['reason'])]
    status = ('inconclusive' if invalid else 'supported' if all(acceptance[label](v['successes'])
              for label, v in checks.items()) else 'unsupported')
    return {'status': status, 'checks': checks, 'reasons': invalid}


def benchmark_run(cfg, out):
    banks, rows, summaries, audits, quality = {}, {}, {}, [], {}
    for index, name in enumerate(BENCHMARKS):
        shape = cfg['pairs'], 2, cfg['samples']
        bank = {key: np.full(shape, np.nan) for key in ('x', 'shuffle', 'phase')}
        phase_errors = np.full(shape[:2], np.nan)
        signatures = []
        rows[name] = {cond: [] for cond in ('original', 'shuffle', 'phase')}
        failures = []
        for pair in range(cfg['pairs']):
            for member in range(2):
                def rng(stream):
                    return stream_rng(cfg['seed'], index, pair, member, stream)

                x = benchmark(name, cfg, rng(0), rng(1))
                bank['x'][pair, member] = x
                bank['shuffle'][pair, member] = rng(2).permutation(x)
                try:
                    surrogate, error = phase_surrogate(x, rng(3))
                    bank['phase'][pair, member] = surrogate
                    phase_errors[pair, member] = error
                except ValueError as exc:
                    failures.append(f'{pair}/{member}: {exc}')
                if name.startswith('logistic_'):
                    r = cfg['chaotic_r'] if name == 'logistic_chaotic' else cfg['cycle_r']
                    try:
                        sig = logistic_diagnostic(x, r)
                    except ValueError as exc:
                        sig = {'exponent': None, 'lag4_residual': None, 'reason': str(exc)}
                    signatures.append({'pair': pair, 'member': member, **sig})
            for condition, key in (('original', 'x'), ('shuffle', 'shuffle'), ('phase', 'phase')):
                rows[name][condition].append(pair_measure(bank[key][pair], cfg, 'benchmark', name, condition, pair))
            for length in cfg['lengths']:
                for epsilon in cfg['epsilons']:
                    for mode, detector in (('rank', recurrence), ('raw', raw_recurrence)):
                        score = detector(*bank['x'][pair], length=length, epsilon=epsilon)
                        audits.append({'group': name, 'mode': mode, 'length': length, 'epsilon': epsilon,
                                       'pair': pair, 'D': score.D, 'K': score.K, 'S': score.S, 'reason': score.reason})
        generator_failures = []
        for sig in signatures:
            exponent, residual = sig['exponent'], sig['lag4_residual']
            valid = exponent is not None and (.4 < exponent < .9 if name == 'logistic_chaotic'
                                               else exponent < 0 and residual is not None and residual <= 1e-9)
            if not valid:
                generator_failures.append(f"{sig['pair']}/{sig['member']}: {sig.get('reason', 'generator check failed')}")
        phase_valid = np.isfinite(phase_errors) & (phase_errors <= 1e-10)
        failures.extend(f'{p}/{m}: invalid phase spectrum' for p, m in np.argwhere(~phase_valid))
        quality[name] = ('; '.join(generator_failures) or None, '; '.join(failures) or None)
        summary = {key: medians(values) for key, values in rows[name].items()}
        finite = phase_errors[np.isfinite(phase_errors)]
        summary.update(generator={'members': signatures, 'failures': generator_failures},
                       phase_error_max=float(finite.max()) if finite.size else None,
                       phase_missing=int(np.count_nonzero(~phase_valid)),
                       floor={key: sum(row['floor_members'] for row in values) for key, values in rows[name].items()},
                       recurrence_comparisons={}, recurrence_difference={})
        summaries[name] = summary
        np.savez_compressed(out / f'benchmark-{name}.npz', **bank, phase_error=phase_errors)
        banks[name] = bank
    for name, conditions in rows.items():
        comparisons = {'shuffle': conditions['shuffle'], 'phase': conditions['phase'], 'ar1': rows['ar1']['original']}
        for key, reference in comparisons.items():
            delta = difference(conditions['original'], reference, 'S')
            summaries[name]['recurrence_comparisons'][key] = (
                None if any(x is None for x in delta) else sum(x > 0 for x in delta))
            summaries[name]['recurrence_difference'][key] = median_finite(delta)
    grouped = {}
    for row in audits:
        key = row['group'], row['mode'], row['length'], row['epsilon']
        grouped.setdefault(key, []).append(row['S'])
    audit_summary = [{'group': group, 'mode': mode, 'length': length, 'epsilon': epsilon,
                      'median_s': median_finite(values), 'missing': values.count(None)}
                     for (group, mode, length, epsilon), values in grouped.items()]
    return banks, rows, summaries, quality, audits, audit_summary


def benchmark_criteria(cfg, rows, quality):
    positive = lambda k: k >= cfg['min_successes']
    not_positive = lambda k: k < cfg['min_successes']
    negative = lambda k: k <= cfg['max_false_positives']
    above_zero = lambda x: x > 0
    prediction_margin = cfg['prediction_gain_threshold']

    def problems(*items):
        return '; '.join(item for item in items if item) or None

    original = {key: value['original'] for key, value in rows.items()}
    cycles = ('sine', 'logistic_cycle')
    recurrence_periodic = {name: check(difference(original[name], original['iid'], 'S'), above_zero, cfg,
                                       reason=problems(quality[name][0], quality['iid'][0])) for name in cycles}
    phase_groups = ('logistic_chaotic', 'iid', 'ar1')
    recurrence_nonlinear = {name: check(difference(original[name], rows[name]['phase'], 'S'), above_zero, cfg,
                                        reason=problems(*quality[name])) for name in phase_groups}
    acf = {name: check([row['peak'] for row in original[name]], lambda x: x > cfg['periodicity_threshold'],
                       cfg, reason=quality[name][0]) for name in (*cycles, 'iid', 'ar1')}
    predictions = {}
    chaotic = 'logistic_chaotic'
    paired_gain = difference(original[chaotic], rows[chaotic]['phase'], 'gain')
    both = [min(delta, row['gain']) if delta is not None else None
            for delta, row in zip(paired_gain, original[chaotic], strict=True)]
    predictions[chaotic] = check(both, lambda x: x > prediction_margin, cfg, reason=problems(*quality[chaotic]))
    for name in ('iid', 'ar1', 'sine'):
        values = [0.0 if name == 'sine' and row['floor_members'] and not row['trace_reason'] else row['gain']
                  for row in original[name]]
        predictions[name] = check(values, lambda x: x > prediction_margin, cfg, reason=quality[name][0])
    return {
        'recurrence_periodic': criterion(recurrence_periodic, dict.fromkeys(cycles, positive)),
        'recurrence_nonlinear': criterion(recurrence_nonlinear, {'logistic_chaotic': positive, 'iid': not_positive, 'ar1': not_positive}),
        'acf_repetition': criterion(acf, {'sine': positive, 'logistic_cycle': positive, 'iid': negative, 'ar1': negative}),
        'prediction_nonlinear': criterion(predictions, {'logistic_chaotic': positive, 'iid': negative, 'ar1': negative, 'sine': negative}),
    }


def mechanism_run(cfg, out, validated_prediction):
    base = cfg['baseline']
    pairs, burn, samples = cfg['pairs'], cfg['burn'], cfg['samples']
    retained = slice(burn + 1, burn + samples + 1)
    z = np.empty((pairs, 2, burn + samples))
    initial = np.empty((pairs, 2, 2))
    for pair, member in np.ndindex(pairs, 2):
        initial[pair, member] = stream_rng(cfg['seed'], 5, pair, member, 0).uniform(-1, 1, 2)
        z[pair, member] = stream_rng(cfg['seed'], 5, pair, member, 1).standard_normal(z.shape[-1])
    specs = [('baseline', base)] + [(f'{key}={value:g}', base | {key: value})
                                   for key in PARAMETERS for value in cfg['sweep'][key]]
    banks, summaries, all_rows, errors = {}, [], [], []
    checks = {}
    for cell, params in specs:
        stable = linear_spectral_radius(params['g'], params['b'], params['alpha']) < 1
        conditions = ['full'] + (['linear'] if stable else []) + (['ablated', 'iaaft'] if cell == 'baseline' else [])
        bank = {'z': z, 'e': params['sigma'] * z}
        for cond in conditions:
            prefix = '' if cond == 'full' else f'{cond}_'
            bank[f'{prefix}x'] = np.full((pairs, 2, samples if cond == 'iaaft' else z.shape[-1] + 1), np.nan)
            if cond != 'iaaft':
                bank[f'{prefix}h'] = np.empty_like(bank[f'{prefix}x'])
        rows = {cond: [] for cond in conditions}
        for pair in range(pairs):
            for member in range(2):
                idx = pair, member
                for cond in conditions:
                    prefix = '' if cond == 'full' else f'{cond}_'
                    if cond == 'iaaft':
                        reason = None
                        try:
                            surrogate, iterations, error = iaaft(bank['x'][idx][retained],
                                stream_rng(cfg['seed'], 5, *idx, 4), max_iter=cfg['iaaft_max_iter'])
                            bank['iaaft_x'][idx] = surrogate
                        except ValueError as exc:
                            iterations, error, reason = None, None, str(exc)
                        errors.append({'pair': pair, 'member': member, 'error': error,
                                       'iterations': iterations, 'reason': reason})
                    else:
                        x, h = simulate(*initial[idx], bank['e'][idx], g=params['g'], alpha=params['alpha'],
                                        b=0 if cond == 'ablated' else params['b'], linear=cond == 'linear')
                        bank[f'{prefix}x'][idx], bank[f'{prefix}h'][idx] = x, h
            for cond in conditions:
                prefix = '' if cond == 'full' else f'{cond}_'
                x = bank[f'{prefix}x'][pair]
                if cond != 'iaaft':
                    full_finite = all(np.isfinite(v).all() for v in (x, bank[f'{prefix}h'][pair], bank['e'][pair]))
                    x = x[:, retained] if full_finite else np.full((2, samples), np.nan)
                row = pair_measure(x, cfg, 'mechanism', cell, cond, pair)
                rows[cond].append(row)
                all_rows.append(row)
        impulse_summary, bank['impulses'] = impulse(cfg, params)
        if cell == 'baseline':
            for control in ('linear', 'ablated', 'iaaft'):
                values = [None] * pairs if control not in rows else difference(rows['full'], rows[control], 'gain')
                both = [min(delta, row['gain']) if delta is not None else None
                        for delta, row in zip(values, rows['full'], strict=True)]
                checks[control] = check(both, lambda x: x > cfg['prediction_gain_threshold'], cfg)
                checks[control]['median'] = median_finite(values)
        np.savez_compressed(out / f'mechanism-{cell}.npz', **bank)
        banks[cell] = bank
        summaries.append({'cell': cell, 'parameters': params, 'metrics': {k: medians(v) for k, v in rows.items()},
                          'impulse': impulse_summary, 'linear_missing': None if stable else 'origin spectral radius >= 1',
                          'missing': {key: {metric: sum(r[metric] is None for r in values) for metric in METRICS}
                                      for key, values in rows.items()}})
    finite = [row['error'] for row in errors if row['error'] is not None and math.isfinite(row['error'])]
    above = sum(error > cfg['iaaft_max_error'] for error in finite)
    missing = 2*pairs - len(finite)
    gate_reasons = []
    if not validated_prediction:
        gate_reasons.append('nonlinear prediction did not pass the benchmark criterion')
    if above or missing:
        gate_reasons.append(f'IAAFT quality gate failed: {above} above threshold, {missing} missing/nonfinite')
    quality = {'errors': errors, 'median': median_finite(finite), 'maximum': max(finite, default=None),
               'above': above, 'missing': missing}
    decision = criterion(checks, dict.fromkeys(checks, lambda k: k >= cfg['min_successes']), reasons=gate_reasons)
    return banks, summaries, all_rows, quality, decision


def run(config_path, out):
    files = {'config.json': config_path.read_bytes(), **{name: config_path.with_name(name).read_bytes()
             for name in ('protocol.md', 'measurement-audit.md')}}
    cfg = read_config(files['config.json'])
    for name in ('protocol.md', 'measurement-audit.md'):
        if not files[name].decode('utf-8').strip():
            raise ValueError(f'{name} is empty')
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError(f'output must be an absent or empty directory: {out}')
    from .diagnostic_report import publish

    out.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (out / name).write_bytes(data)
    banks, rows, descriptions, quality, audits, audit_summary = benchmark_run(cfg, out)
    criteria = benchmark_criteria(cfg, rows, quality)
    mechanism, cells, mechanism_rows, surrogate_quality, criteria['mechanism'] = mechanism_run(
        cfg, out, criteria['prediction_nonlinear']['status'] == 'supported')
    summary = {'criteria': criteria, 'benchmark': descriptions, 'audit': audit_summary,
               'cells': cells, 'iaaft': surrogate_quality}
    write_csv(out / 'pair-metrics.csv', PAIR_FIELDS, [r for group in rows.values() for condition in group.values()
                                                    for r in condition] + mechanism_rows)
    write_csv(out / 'recurrence-audit.csv', AUDIT_FIELDS, audits)
    write_json(out / 'summary.json', summary)
    files.update({name: Path(__file__).with_name(name).read_bytes() for name in (
        'diagnostics.py', 'diagnostic_core.py', 'diagnostic_report.py', 'model.py', 'analysis.py',
        'experiment.py', 'presentation.py')})
    write_json(out / 'manifest.json', {'sha256': {name: hashlib.sha256(data).hexdigest() for name, data in files.items()},
        'python': sys.version, 'platform': platform.platform(),
        'dependencies': {d: version(d) for d in ('numpy', 'matplotlib')},
        'rng': {'generator': 'PCG64', 'entropy': ['seed', 'group', 'pair', 'member', 'stream'],
                'groups': [*BENCHMARKS, 'mechanism'], 'streams': ['initial', 'Gaussian', 'shuffle', 'phase', 'IAAFT']},
        'arrays': {'benchmark': {name: f'benchmark-{name}.npz' for name in banks},
                   'mechanism': {cell: f'mechanism-{cell}.npz' for cell in mechanism},
                   'axes': ['pair', 'member', 'time'], 'impulse_axes': ['amplitude', 'time']}})
    publish(out, cfg, summary, banks, mechanism)
    return criteria


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    try:
        criteria = run(args.config, args.out)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        print(f'{parser.prog}: {exc}', file=sys.stderr)
        return 1
    for name, result in criteria.items():
        print(f'{name}: {result["status"]}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
