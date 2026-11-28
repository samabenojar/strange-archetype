"""Run the frozen Milestone 1C mechanism confirmation."""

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

from .analysis import iaaft, recurrence, sign_test_tail, wilson_interval
from .confirmation_core import (
    calibration_path, calibration_snr, matched_resonator, oscillation, stability,
)
from .diagnostic_core import stream_rng, trace_metrics
from .experiment import write_csv, write_json
from .model import simulate

CONTROLS = ('linear', 'ablated', 'baseline', 'iaaft')
MECHANISMS = ('candidate', *CONTROLS[:-1])
METRICS = ('S', 'gain', 'lag1', 'peak', 'sd')


def load_config(data):
    cfg = json.loads(data)
    if not isinstance(cfg, dict):
        raise ValueError('config must be a JSON object')
    minima = dict(seed=0, burn=0, zero_burn=0, pairs=1, samples=32, zero_block=8,
                  recurrence_samples=2, recurrence_length=2, peak_lag_min=1,
                  peak_lag_max=1, oscillation_crossings_min=1, min_successes=1,
                  max_false_positives=0, iaaft_max_iter=1)
    for key, lower in minima.items():
        if type(cfg[key]) is not int or cfg[key] < lower:
            raise ValueError(f'{key} must be an integer >= {lower}')

    def number(value, key, lower=0, upper=math.inf, *, inclusive=False):
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f'{key} must be finite and numeric')
        if not (lower <= value <= upper if inclusive else lower < value < upper):
            raise ValueError(f'{key} is outside its allowed range')

    for key in ('baseline_g', 'candidate_g', 'perturbation', 'primary_sigma',
                'primary_calibration_strength', 'ridge', 'oscillation_rms_min'):
        number(cfg[key], key)
    for key in ('alpha', 'test_level'):
        number(cfg[key], key, 0, 1)
    number(cfg['b'], 'b', inclusive=True)
    for key in ('gain_margin', 'iaaft_max_error', 'recurrence_epsilon', 'oscillation_peak_min'):
        number(cfg[key], key, 0, 1, inclusive=True)
    for key in ('noise_levels', 'calibration_strengths', 'oscillation_rms_ratio'):
        vals = cfg[key]
        if not isinstance(vals, list) or not vals:
            raise ValueError(f'{key} must be a nonempty list')
        for val in vals:
            number(val, key)
        if len(set(vals)) != len(vals):
            raise ValueError(f'{key} must not contain duplicates')
    ratios = cfg['oscillation_rms_ratio']
    if len(ratios) != 2 or not ratios[0] <= 1 <= ratios[1]:
        raise ValueError('oscillation RMS ratio requires lower and upper bounds around one')
    if cfg['primary_sigma'] not in cfg['noise_levels'] or cfg['primary_calibration_strength'] not in cfg['calibration_strengths']:
        raise ValueError('nominal noise and calibration strength must be present')
    if not cfg['recurrence_length'] <= cfg['recurrence_samples'] <= cfg['samples']:
        raise ValueError('invalid recurrence window or sample count')
    if not cfg['peak_lag_min'] <= cfg['peak_lag_max'] < min(cfg['samples'], cfg['zero_block']) - 1:
        raise ValueError('ACF lag range must fit with at least two observations')
    if max(cfg['min_successes'], cfg['max_false_positives']) > cfg['pairs'] or cfg['perturbation'] > .1:
        raise ValueError('invalid pair thresholds or initial perturbation')
    if cfg['candidate_g'] <= cfg['baseline_g']:
        raise ValueError('candidate gain must exceed baseline gain')
    return cfg


def finite_median(values):
    kept = [float(v) for v in values if v is not None and math.isfinite(v)]
    return median(kept) if kept else None


def count(flags, n):
    k = sum(bool(flag) for flag in flags) if len(flags) == n and None not in flags else None
    return {'k': k, 'pairs': n, 'wilson_95': list(wilson_interval(k, n)) if k is not None else None}


def forced_contrast(candidate, control, cfg):
    n, margin = cfg['pairs'], cfg['gain_margin']
    flags, missing, differences = [], [], []
    for i, (a, b) in enumerate(zip(candidate, control, strict=True)):
        x, y = a['gain'], b['gain']
        if x is None or y is None:
            missing.append(f"pair {i}: " + '; '.join(row['gain_reason'] or 'undefined gain'
                                                    for row in (a, b) if row['gain'] is None))
            flags.append(None)
        else:
            differences.append(x - y)
            flags.append(x > margin and x - y > margin)
    result = count(flags, n)
    k = result['k']
    return {**result, 'tail': sign_test_tail(k, n) if k is not None else None,
            'median_difference': finite_median(differences) if k is not None else None,
            'missing': missing}


def joint_decision(calibration, forced, unforced):
    reasons = []
    if calibration != 'supported':
        reasons.append('nominal noisy calibration did not pass')
    if forced == 'inconclusive':
        reasons.append('nominal forced gain or IAAFT quality was invalid')
    if unforced == 'inconclusive':
        reasons.append('unforced confirmation had invalid records')
    if reasons:
        return 'inconclusive', reasons
    return ('supported' if forced == unforced == 'supported' else 'unsupported'), []


def designs(cfg, linear):
    memory = {'b': cfg['b'], 'alpha': cfg['alpha']}
    return {'candidate': dict(g=cfg['candidate_g'], **memory),
            'linear': dict(linear=True, **linear),
            'ablated': dict(g=cfg['candidate_g'], b=0.0, alpha=cfg['alpha']),
            'baseline': dict(g=cfg['baseline_g'], **memory)}


def inputs(cfg, cohort, steps):
    start = np.empty((cfg['pairs'], 2, 2))
    z = None if cohort == 2 else np.empty((cfg['pairs'], 2, steps))
    for p, m in np.ndindex(start.shape[:2]):
        start[p, m] = stream_rng(cfg['seed'], cohort, p, m, 0).uniform(-.9, .9, 2)
        if z is not None:
            z[p, m] = stream_rng(cfg['seed'], cohort, p, m, 1).standard_normal(steps)
    return start, z


def member_metrics(x, cfg):
    try:
        values = trace_metrics(x, cfg)
    except (ValueError, np.linalg.LinAlgError) as exc:
        return dict.fromkeys(METRICS[1:]) | {'reason': str(exc)}
    return {key: float(values[key]) if values[key] is not None and math.isfinite(values[key]) else None
            for key in METRICS[1:]} | {'reason': 'linear holdout MSE at floor' if values['floor'] else None}


def average_members(values, key):
    a, b = (row[key] for row in values)
    return (a + b) / 2 if a is not None and b is not None else None


def calibration_run(cfg, out, linear):
    burn, samples, n = cfg['burn'], cfg['samples'], cfg['pairs']
    start, z = inputs(cfg, 0, burn + samples)
    retained = slice(burn + 1, burn + samples + 1)
    cells, records, archives = [], [], []
    for si, sigma in enumerate(cfg['noise_levels']):
        e = sigma * z
        bank = {'z': z, 'e': e, 'linear_x': np.empty((*z.shape[:2], e.shape[-1]+1)),
                'linear_h': np.empty((*z.shape[:2], e.shape[-1]+1))}
        negative = []
        for p in range(n):
            members = []
            for m in range(2):
                x, h = simulate(*start[p, m], e[p, m], **linear, linear=True)
                bank['linear_x'][p, m], bank['linear_h'][p, m] = x, h
                if all(np.isfinite(v).all() for v in (x, h, e[p, m])):
                    members.append(member_metrics(x[retained], cfg))
                else:
                    members.append(dict.fromkeys(METRICS[1:]) | {'reason': 'nonfinite resonator states or input'})
            negative.append(members)
        for ai, strength in enumerate(cfg['calibration_strengths']):
            key = f'positive_{ai}_x'
            bank[key] = np.full_like(bank['linear_x'], np.nan)
            actual, null, snrs, sds, pos_flags, neg_flags = [], [], [], [], [], []
            for p in range(n):
                positive, snr = [], []
                for m in range(2):
                    try:
                        x = calibration_path(start[p, m, 0], e[p, m], strength)
                    except ValueError as exc:
                        positive.append(dict.fromkeys(METRICS[1:]) | {'reason': str(exc)})
                        snr.append(None)
                        continue
                    bank[key][p, m] = x
                    positive.append(member_metrics(x[retained], cfg))
                    try:
                        value = calibration_snr(x, sigma, strength, burn=burn, samples=samples)
                    except ValueError:
                        value = None
                    snr.append(value if value is not None and math.isfinite(value) else None)
                g_pos = average_members(positive, 'gain')
                g_neg = average_members(negative[p], 'gain')
                sd_pos = average_members(positive, 'sd')
                snr_pair = sum(snr)/2 if None not in snr else None
                actual.append(g_pos)
                null.append(g_neg)
                sds.append(sd_pos)
                snrs.append(snr_pair)
                reasons = [f'{name} {m}: {row["reason"] or "invalid gain"}'
                           for name, vals in (('positive', positive), ('linear', negative[p]))
                           for m, row in enumerate(vals) if row['gain'] is None]
                if snr_pair is None:
                    reasons.append('invalid calibration signal-to-noise ratio')
                margin = cfg['gain_margin']
                pos = None if reasons else g_pos > margin and g_pos-g_neg > margin
                neg = None if g_neg is None else g_neg > margin
                pos_flags.append(pos)
                neg_flags.append(neg)
                records.append({'sigma': sigma, 'strength': strength, 'pair': p, 'positive_gain': g_pos,
                                'negative_gain': g_neg, 'positive_sd': sd_pos, 'snr': snr_pair,
                                'detected': pos, 'false_positive': neg, 'reason': '; '.join(reasons) or None})
            pos, neg = count(pos_flags, n), count(neg_flags, n)
            status = ('inconclusive' if pos['k'] is None or neg['k'] is None else
                      'supported' if pos['k'] >= cfg['min_successes'] and neg['k'] <= cfg['max_false_positives']
                      else 'unsupported')
            cells.append({'sigma': sigma, 'strength': strength, 'status': status, 'positive': pos,
                          'false_positives': neg, 'positive_gain_median': finite_median(actual),
                          'negative_gain_median': finite_median(null), 'snr_median': finite_median(snrs),
                          'positive_sd_median': finite_median(sds)})
        name = f'calibration-{si}.npz'
        np.savez_compressed(out / name, **bank)
        archives.append({'sigma': sigma, 'file': name, 'positive_arrays': cfg['calibration_strengths']})
    primary = next(cell for cell in cells if (cell['sigma'], cell['strength']) ==
                   (cfg['primary_sigma'], cfg['primary_calibration_strength']))
    write_csv(out / 'calibration.csv', list(records[0]), records)
    return {'status': primary['status'], 'cells': cells}, archives


def simulate_bank(cfg, params, start, e):
    steps = e.shape[-1]
    shape = cfg['pairs'], 2, steps + 1
    bank = {f'{name}_{state}': np.empty(shape) for name in params for state in ('x', 'h')}
    bank['perturbed_x'], bank['perturbed_h'] = np.empty(shape), np.empty(shape)
    for p, m in np.ndindex(shape[:2]):
        forcing = e if e.ndim == 1 else e[p, m]
        for name, settings in params.items():
            x, h = simulate(*start[p, m], forcing, **settings)
            bank[f'{name}_x'][p, m], bank[f'{name}_h'][p, m] = x, h
        x0, h0 = start[p, m]
        x, h = simulate(x0 + cfg['perturbation'], h0, forcing, **params['candidate'])
        bank['perturbed_x'][p, m], bank['perturbed_h'][p, m] = x, h
    bank['separation'] = np.hypot(bank['candidate_x'] - bank['perturbed_x'],
                                 bank['candidate_h'] - bank['perturbed_h'])
    return bank


def separation_summary(distance):
    final = distance.shape[-1] - 1
    values = {str(t): finite_median(distance[:, :, t].mean(axis=1))
              for t in (16, 128, 512, final) if t <= final}
    values['max'] = finite_median(distance.max(axis=-1).mean(axis=1))
    return values


def forced_pair(x, cfg, name, pair, sigma):
    rows = [member_metrics(trace, cfg) for trace in x]
    score = recurrence(*x[:, :cfg['recurrence_samples']], length=cfg['recurrence_length'],
                       epsilon=cfg['recurrence_epsilon'])
    reasons = [f'{name} member {i}: {row["reason"] or "nonfinite or undefined gain"}'
               for i, row in enumerate(rows) if row['gain'] is None]
    return {'sigma': sigma, 'condition': name, 'pair': pair,
            **{key: average_members(rows, key) for key in METRICS[1:]},
            'gain_reason': '; '.join(reasons) or None, **score._asdict()}


def forced_run(cfg, out, designs_by_name):
    n, burn, samples = cfg['pairs'], cfg['burn'], cfg['samples']
    retained = slice(burn+1, burn+samples+1)
    start, z = inputs(cfg, 1, burn+samples)
    cells, rows, archives, error_rows = [], [], [], []
    for si, sigma in enumerate(cfg['noise_levels']):
        e = sigma*z
        bank = simulate_bank(cfg, designs_by_name, start, e)
        bank.update(z=z, e=e, iaaft_x=np.full((n, 2, samples), np.nan))
        relative_errors = []
        for p, m in np.ndindex(n, 2):
            reason = None
            try:
                surrogate, iterations, error = iaaft(bank['candidate_x'][p, m, retained],
                    stream_rng(cfg['seed'], 1, p, m, 2), max_iter=cfg['iaaft_max_iter'])
                bank['iaaft_x'][p, m] = surrogate
                if not math.isfinite(error):
                    error, reason = None, 'nonfinite spectrum error'
            except ValueError as exc:
                error, iterations, reason = None, None, str(exc)
            relative_errors.append({'pair': p, 'member': m, 'error': error,
                                    'iterations': iterations, 'reason': reason})
        finite = [v['error'] for v in relative_errors if v['error'] is not None]
        error_rows.extend({'sigma': sigma, **row} for row in relative_errors)
        quality = {'finite': len(finite), 'total': 2*n, 'median': finite_median(finite),
                   'maximum': max(finite, default=None), 'above': sum(v > cfg['iaaft_max_error'] for v in finite),
                   'missing': 2*n-len(finite), 'errors': relative_errors}
        by_name = {}
        for name in (*MECHANISMS, 'iaaft'):
            x = bank[f'{name}_x']
            by_name[name] = []
            for p in range(n):
                if name == 'iaaft':
                    trace = x[p]
                else:
                    valid = all(np.isfinite(v).all() for v in (x[p], bank[f'{name}_h'][p], e[p]))
                    trace = x[p, :, retained] if valid else np.full((2, samples), np.nan)
                by_name[name].append(forced_pair(trace, cfg, name, p, sigma))
            rows.extend(by_name[name])
        contrasts = {name: forced_contrast(by_name['candidate'], by_name[name], cfg) for name in CONTROLS}
        summaries = {name: {key: finite_median(row[key] for row in records) for key in METRICS}
                     for name, records in by_name.items()}
        missing_metrics = {name: {key: sum(row[key] is None for row in records) for key in METRICS}
                           for name, records in by_name.items()}
        invalid = quality['above'] or quality['missing'] or any(v['tail'] is None for v in contrasts.values())
        status = ('inconclusive' if invalid else 'supported' if all(v['tail'] <= cfg['test_level']
                   for v in contrasts.values()) else 'unsupported')
        cells.append({'sigma': sigma, 'status': status, 'metrics': summaries, 'contrasts': contrasts,
                      'metrics_missing': missing_metrics,
                      'iaaft': quality, 'separation': separation_summary(bank['separation'])})
        name = f'forced-{si}.npz'
        np.savez_compressed(out / name, **bank)
        archives.append({'sigma': sigma, 'file': name})
        if sigma == cfg['primary_sigma']:
            nominal, primary_status = bank, status
    write_csv(out / 'forced.csv', list(rows[0]), rows)
    write_csv(out / 'iaaft.csv', list(error_rows[0]), error_rows)
    return {'status': primary_status, 'cells': cells}, nominal, archives


def unforced_run(cfg, out, params):
    n = cfg['pairs']
    steps = cfg['zero_burn'] + 2*cfg['zero_block']
    start, _ = inputs(cfg, 2, steps)
    e = np.zeros(steps)
    bank = simulate_bank(cfg, params, start, e)
    np.savez_compressed(out / 'unforced.npz', e=e, **bank)
    conditions, records = {}, []
    for name in MECHANISMS:
        flags, missing, rms, peaks, lags, residuals = [], [], [], [], [], []
        for p in range(n):
            members = []
            for m in range(2):
                row = oscillation(bank[f'{name}_x'][p, m], bank[f'{name}_h'][p, m], cfg)
                members.append(row)
                if not row['valid']:
                    missing.append(f"pair {p} member {m}: {row['reason']}")
                records.append({'condition': name, 'pair': p, 'member': m, 'valid': row['valid'],
                                'reason': row['reason'], 'passes': row['passes'],
                                **{f'{key}_{i}': row[key][i] for key in ('rms','crossings','peak','best_lag')
                                   for i in range(2)}, 'return_residual': row['return_residual']})
            flags.append(all(v['passes'] for v in members) if all(v['valid'] for v in members) else None)
            rms.append(average_members([{'v': v['rms'][1]} for v in members], 'v'))
            peaks.append(average_members([{'v': v['peak'][1]} for v in members], 'v'))
            lags.append(average_members([{'v': v['best_lag'][0]} for v in members], 'v'))
            residuals.append(average_members(members, 'return_residual'))
        conditions[name] = {**count(flags, n), 'late_rms_median': finite_median(rms),
                            'peak_median': finite_median(peaks), 'lag_median': finite_median(lags),
                            'return_residual_median': finite_median(residuals), 'missing': missing}
    invalid = any(v['k'] is None for v in conditions.values())
    status = ('inconclusive' if invalid else 'supported' if conditions['candidate']['k'] >= cfg['min_successes']
              and all(conditions[name]['k'] <= cfg['max_false_positives'] for name in MECHANISMS[1:])
              else 'unsupported')
    write_csv(out / 'unforced.csv', list(records[0]), records)
    return {'status': status, 'conditions': conditions, 'separation': separation_summary(bank['separation'])}, bank


def run(config_path, out):
    config_path, out = Path(config_path), Path(out)
    raw = {'config.json': config_path.read_bytes()}
    for name in ('protocol.md', 'stability.md'):
        data = config_path.with_name(name).read_bytes()
        if not data.decode('utf-8').strip():
            raise ValueError(f'{name} is empty')
        raw[name] = data
    cfg = load_config(raw['config.json'])
    if {'001-memory', '001b-diagnostics'}.intersection(out.resolve().parts):
        raise ValueError('cannot write into a prior milestone')
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError(f'output must be absent or an empty directory: {out}')
    linear = matched_resonator(cfg)
    mathematical = stability(cfg)
    from .confirmation_report import publish

    out.mkdir(parents=True, exist_ok=True)
    for name, data in raw.items():
        (out/name).write_bytes(data)
    calibration, calibration_files = calibration_run(cfg, out, linear)
    params = designs(cfg, linear)
    forced, nominal, forced_files = forced_run(cfg, out, params)
    unforced, zero = unforced_run(cfg, out, params)
    decision, reasons = joint_decision(calibration['status'], forced['status'], unforced['status'])
    summary = {'decision': decision, 'reasons': reasons, 'stability': mathematical, 'resonator': linear,
               'calibration': calibration, 'forced': forced, 'unforced': unforced}
    write_json(out / 'summary.json', summary)
    raw.update({name: Path(__file__).with_name(name).read_bytes() for name in (
        'confirmation.py','confirmation_core.py','confirmation_report.py','diagnostic_core.py',
        'experiment.py','model.py','analysis.py','presentation.py')})
    write_json(out / 'manifest.json', {
        'sha256': {name: hashlib.sha256(data).hexdigest() for name, data in raw.items()},
        'python': sys.version, 'platform': platform.platform(),
        'dependencies': {name: version(name) for name in ('numpy', 'matplotlib')},
        'seed': cfg['seed'], 'mechanisms': params, 'noise_levels': cfg['noise_levels'],
        'rng': {'generator': 'PCG64', 'entropy': ['seed', 'cohort', 'pair', 'member', 'stream'],
                'cohorts': ['calibration', 'forced', 'unforced'], 'streams': ['initial', 'innovations', 'IAAFT']},
        'arrays': {'axes': ['pair','member','time'], 'calibration': calibration_files,
                   'forced': forced_files, 'unforced': 'unforced.npz',
                   'unforced_input_axes': ['time'], 'iaaft_x': 'already retained',
                   'state_indexing': 'index zero is initial; inputs at t produce arrivals t+1'},
    })
    publish(out, cfg, summary, nominal, zero)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    try:
        summary = run(args.config, args.out)
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        print(f'{parser.prog}: {exc}', file=sys.stderr)
        return 1
    for name in ('calibration', 'unforced', 'forced'):
        print(f"{name}: {summary[name]['status']}")
    print(f"joint decision: {summary['decision']}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
