"""Run the preregistered autonomous geometry and bifurcation diagnostics."""

import argparse
import hashlib
from importlib.metadata import version
import json
import math
from pathlib import Path
import platform
import sys

import numpy as np

from .experiment import write_csv, write_json
from .geometry_math import (
    critical_gain, evolve, from_modal, modal_basis, normal_form, refine_orbit, to_modal,
)
from .geometry_metrics import RadialReference, perturbations, return_curve, rotation


def load_config(raw):
    cfg = json.loads(raw)
    if not isinstance(cfg, dict):
        raise ValueError('config must be an object')
    integers = dict(seed=0, starts=2, precision_starts=1, candidate_burn=0, candidate_block=3,
                    local_starts=1, local_block=3, return_horizon=1, perturbation_phases=1,
                    recovery_steps=1, recovery_tail=1)
    for key, minimum in integers.items():
        if type(cfg[key]) is not int or cfg[key] < minimum:
            raise ValueError(f'{key} must be an integer >= {minimum}')
    if cfg['precision_starts'] > cfg['starts'] or cfg['return_horizon'] >= cfg['candidate_block']:
        raise ValueError('precision subset or return horizon exceeds available data')
    if cfg['recovery_tail'] > cfg['recovery_steps']:
        raise ValueError('recovery tail exceeds run length')
    positive = ('alpha', 'b', 'candidate_g', 'candidate_box', 'local_burn_scale', 'local_origin_max',
                'min_candidate_radius', 'max_angle_gap', 'radial_error_max', 'invariance_error_max',
                'block_radius_drift_max', 'recovery_ratio_max', 'rotation_spread_max',
                'return_error_max', 'lock_rotation_error_max', 'orbit_residual_max',
                'orbit_multiplier_max', 'precision_radius_tol', 'precision_rotation_tol')
    for key in positive:
        val = cfg[key]
        if type(val) not in (int, float) or not math.isfinite(val) or val <= 0:
            raise ValueError(f'{key} must be finite and positive')
    if not 0 < cfg['alpha'] < 1 or not 0 < cfg['orbit_multiplier_max'] < 1:
        raise ValueError('alpha and multiplier threshold must be inside (0,1)')
    if cfg['candidate_box'] > 1:
        raise ValueError('initial box must be contained in [-1,1]^2')
    for key in ('local_deltas', 'local_initial_radius', 'local_scaling_band', 'local_slope_band',
                'perturbation_scales'):
        vals = cfg[key]
        if not isinstance(vals, list) or not vals or any(type(v) not in (int,float) or not math.isfinite(v) for v in vals):
            raise ValueError(f'{key} must be a nonempty finite numeric list')
        if len(vals) != len(set(vals)):
            raise ValueError(f'{key} contains duplicates')
        if key.endswith('_band') or key == 'local_initial_radius':
            if len(vals) != 2 or not 0 < vals[0] < vals[1]:
                raise ValueError(f'{key} must give two increasing positive limits')
    deltas = cfg['local_deltas']
    if not min(deltas) < 0 < max(deltas) or deltas.count(0) or sum(x > 0 for x in deltas) < 2:
        raise ValueError('local grid needs negative and at least two positive nonzero offsets')
    if not all(0 < v < 1 for v in cfg['perturbation_scales']):
        raise ValueError('perturbation scales must be inside (0,1)')
    return cfg


def rng(cfg, cohort, start):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([cfg['seed'], cohort, start])))


def blocks(paths, burn, size):
    return paths[..., burn+1:burn+2*size+1, :].reshape(*paths.shape[:-2], 2, size, 2)


def status(flags):
    return 'inconclusive' if not flags or any(v is None for v in flags) else 'supported' if all(flags) else 'unsupported'


def candidate_record(z, cfg):
    if not np.isfinite(z).all():
        return dict(radii=[None]*2, min_radius=None, errors=[None]*2, rotations=[None]*2,
                    drift=None, reason='nonfinite trajectory')
    radii = np.abs(z)
    means = radii.mean(axis=1).astype(float).tolist()
    minimum = float(radii.min())
    drift = abs(means[1] / means[0] - 1) if means[0] else None
    errors = [None]*2
    angles = [None]*2
    reason = None
    if minimum < cfg['min_candidate_radius']:
        reason = 'modal radius below oscillation threshold'
    else:
        try:
            angles = [float(rotation(block)) for block in z]
        except ValueError as exc:
            reason = str(exc)
    return dict(radii=means, min_radius=minimum, errors=errors, rotations=angles, drift=drift, reason=reason)


def precision_record(i, normal, extended, cfg, *, check_rotation):
    values = [a for row in (normal, extended) for a in row['radii']]
    radius_error = max(abs(a-b) for a,b in zip(normal['radii'],extended['radii'])) if None not in values else None
    rotation_error = None
    if check_rotation:
        angles = normal['rotations'] + extended['rotations']
        if None not in angles:
            rotation_error = max(abs(a-b) for a,b in zip(normal['rotations'], extended['rotations']))
    passed = radius_error is not None and radius_error <= cfg['precision_radius_tol'] and (
        not check_rotation or rotation_error is not None and rotation_error <= cfg['precision_rotation_tol'])
    return {'start': i, 'radius_error': radius_error, 'rotation_error': rotation_error, 'passed': passed}


def lock_rotations(z, lag):
    steps = ((z.shape[-1] - 1) // lag) * lag
    return [float(rotation(block[:steps+1])) for block in z.reshape(-1,z.shape[-1])]


def rotation_screen(curve, z, cfg):
    if not np.isfinite(curve).all():
        return None
    for lag, err in enumerate(curve, 1):
        if err > cfg['return_error_max']:
            continue
        estimates = lock_rotations(z, lag)
        p = round(estimates[0] * lag)
        if all(abs(x-p/lag) <= cfg['lock_rotation_error_max'] for x in estimates):
            return p, lag
    return None


class PeriodicReference:
    """Distance to a verified finite orbit; distinct from interpolating a curve."""

    def __init__(self, points):
        self.points = points
        self.mean_radius = float(np.abs(points).mean())

    def errors(self, z):
        return np.min(np.abs(np.asarray(z)[..., None] - self.points), axis=-1)

    def relative_error(self, z):
        errors = self.errors(z)
        return float(np.sqrt(np.mean(errors**2)) / self.mean_radius)


def candidate_run(cfg, out, extended_available):
    n, burn, size, g = (cfg[k] for k in ('starts', 'candidate_burn', 'candidate_block', 'candidate_g'))
    steps = burn + 2*size
    initial = np.array([rng(cfg, 0, i).uniform(-cfg['candidate_box'], cfg['candidate_box'], 2) for i in range(n)])
    paths = np.stack([evolve(s, steps, g, cfg) for s in initial])
    late = blocks(paths, burn, size)
    q = modal_basis(g, cfg)
    z = to_modal(late, q)
    origin = evolve(np.zeros(2), steps, g, cfg)
    origin_ok = bool(np.all(origin == 0))
    checks, extended_paths = [], []
    if extended_available:
        gd = np.longdouble(str(g))
        qd = modal_basis(gd, cfg)
        for i in range(cfg['precision_starts']):
            p = evolve(initial[i], steps, gd, cfg, dtype=np.longdouble)
            extended_paths.append(p)
            ext = candidate_record(to_modal(blocks(p, burn, size), qd), cfg)
            checks.append(precision_record(i, candidate_record(z[i], cfg), ext, cfg, check_rotation=True))
    precision = 'supported' if checks and all(v['passed'] for v in checks) else 'inconclusive'
    ref, defect = None, None
    reasons = []
    if not origin_ok:
        reasons.append('exact origin control moved')
    if precision != 'supported':
        reasons.append('candidate extended-precision check unavailable or disagrees')
    reference_diagnostic = candidate_record(z[0], cfg)
    if reference_diagnostic['reason'] is None:
        ref = RadialReference(z[0, 0])
        a = 2*np.pi*np.arange(1024)/1024
        points = from_modal(ref.radius_at(a) * np.exp(1j*a), q)
        x, h = points.T
        mapped = np.column_stack((np.tanh(g*x-cfg['b']*h), cfg['alpha']*x+(1-cfg['alpha'])*h))
        defect = float(ref.relative_error(to_modal(mapped, q)))
    coverage = ref is not None and ref.max_gap <= cfg['max_angle_gap']
    if ref is None:
        reasons.append('reference: ' + reference_diagnostic['reason'])
    elif not coverage:
        reasons.append('reference angular gaps exceed configured coverage limit')
    gap = float(ref.max_gap) if ref is not None else None
    selected_ref = ref if coverage else None
    ref_kind = 'radial graph' if coverage else None
    records = [dict(start=i, **candidate_record(z[i], cfg)) for i in range(n)]
    horizon = cfg['return_horizon']
    valid = [i for i,r in enumerate(records) if r['reason'] is None]
    curve = return_curve(late[valid], horizon) if valid else np.full(horizon,np.nan)
    values = [v for r in records for v in r['rotations'] if v is not None]
    all_valid = len(valid) == n
    lock = rotation_screen(curve, z, cfg) if all_valid else None
    lock_status = 'inconclusive'
    classification = 'unresolved'
    orbit = None
    if origin_ok and precision == 'supported' and all_valid:
        if lock is None:
            lock_status = 'unsupported'
            reasons.append(f'no attracting lock qualified within {horizon} steps')
        else:
            p, period = lock
            orbit = refine_orbit(late[1,0,0], period, g, cfg)
            ext_blocks = blocks(np.stack(extended_paths), burn, size)
            ext_curve = return_curve(ext_blocks, period)
            ext_values = lock_rotations(to_modal(ext_blocks, qd), period)
            ext_passed = ext_curve[period-1] <= cfg['return_error_max'] and all(
                abs(v-p/period) <= cfg['lock_rotation_error_max'] for v in ext_values)
            orbit.update(numerator=p, period=period, extended_passed=bool(ext_passed))
            if orbit['valid'] and ext_passed:
                lock_status = 'supported' if orbit['stable'] else 'unsupported'
                if orbit['stable']:
                    classification = f'attracting period-{period} orbit (numerical evidence)'
            if lock_status != 'supported':
                reasons.append('candidate lock failed orbit refinement, attraction or extended verification')
    elif not all_valid:
        reasons.append('not all sampled starts have valid rotation records')
    if not coverage and lock_status == 'supported':
        cycle = evolve(orbit['state'], orbit['period'] - 1, g, cfg)
        selected_ref = PeriodicReference(to_modal(cycle, q))
        ref_kind = 'periodic point set'
        defect = None  # invariance was tested by refined full-state closure
    if selected_ref is not None:
        for i, record in enumerate(records):
            if record['reason'] is None:
                record['errors'] = [float(selected_ref.relative_error(block)) for block in z[i]]
    common = None
    if origin_ok and precision == 'supported':
        if reference_diagnostic['reason'] == 'modal radius below oscillation threshold':
            common = False
        elif selected_ref is not None:
            flags = [r['drift'] <= cfg['block_radius_drift_max'] and
                     (r['start'] == 0 or max(r['errors']) <= cfg['radial_error_max'])
                     if not r['reason'] else False if r['reason'] == 'modal radius below oscillation threshold' else None
                     for r in records]
            invariant = ref_kind == 'periodic point set' or defect <= cfg['invariance_error_max']
            common = None if None in flags else all(flags) and invariant
    trial_rows = []
    trial_paths = np.empty((0, cfg['recovery_steps']+1, 2))
    trial_error = np.empty(trial_paths.shape[:2])
    trial_phase = np.empty_like(trial_error)
    if selected_ref is not None:
        trial_rows, trial_paths, trial_error, trial_phase = perturbations(
            late[0,0], z[0,0], selected_ref, q, cfg, lambda start,n: evolve(start,n,g,cfg))
    transverse = (status([r['passed'] if r['valid'] else None for r in trial_rows])
                  if origin_ok and precision == 'supported' else 'inconclusive')
    spread = max(values)-min(values) if values else None
    if spread is not None and spread > cfg['rotation_spread_max']:
        reasons.append('rotation spread exceeds descriptive agreement tolerance')
    best = int(np.nanargmin(curve)) if np.isfinite(curve).any() else None
    write_csv(out/'starts.csv', list(records[0]), records)
    write_csv(out/'perturbations.csv', ['phase','scale','direction','initial_error','tail_rms','ratio','phase_end','valid','passed','reason'], trial_rows)
    write_csv(out/'returns.csv', ['lag','worst_distance'],
              [{'lag': i, 'worst_distance': float(v) if np.isfinite(v) else None} for i,v in enumerate(curve,1)])
    np.savez_compressed(out/'candidate.npz', paths=paths, origin=origin, extended=extended_paths,
                        perturbations=trial_paths, perturb_error=trial_error, perturb_phase=trial_phase, returns=curve)
    summary = dict(attraction=status([common]), transverse=transverse,
                   motion='supported' if classification != 'unresolved' else 'inconclusive',
                   lock_screen=lock_status, classification=classification, reference_gap=gap, reference_kind=ref_kind,
                   invariance_error=defect, starts=records, perturbations=trial_rows,
                   rotation_range=[min(values),max(values)] if values else None, rotation_spread=spread,
                   best_return={'lag':best+1,'error':float(curve[best])} if best is not None else None,
                   orbit=orbit, reasons=reasons, origin_ok=origin_ok)
    return summary, precision, checks, dict(candidate=paths, returns=curve, perturb_error=trial_error, perturb_phase=trial_phase)


def local_run(cfg, out, available, origin_ok):
    size = cfg['local_block']
    cells, paths, burns, checks, csv_rows, reasons = [], [], [], [], [], []
    flags = []
    for ci,delta in enumerate(cfg['local_deltas']):
        g = float(critical_gain(cfg)) + delta
        burn = math.ceil(cfg['local_burn_scale']/abs(delta))
        steps = burn + 2*size
        q = modal_basis(g, cfg)
        starts = []
        for i in range(cfg['local_starts']):
            random = rng(cfg,ci+1,i)
            z = random.uniform(*cfg['local_initial_radius']) * np.exp(1j*random.uniform(0,2*np.pi))
            starts.append(from_modal(z,q))
        batch = np.stack([evolve(s,steps,g,cfg) for s in starts])
        late = blocks(batch,burn,size)
        computed = np.abs(to_modal(late,q)).mean(axis=-1)
        computed[~np.isfinite(batch).all(axis=(1,2))] = np.nan
        radii = [[float(v) if np.isfinite(v) else None for v in row] for row in computed]
        expected = math.sqrt((1-cfg['alpha'])*delta) if delta > 0 else None
        for i,row in enumerate(radii):
            if None in row:
                passed = None
            elif delta < 0:
                passed = max(row) <= cfg['local_origin_max']
            elif row[0] > 0:
                lo, hi = cfg['local_scaling_band']
                passed = all(lo <= r/expected <= hi for r in row) and abs(row[1]/row[0]-1) <= cfg['block_radius_drift_max']
            else:
                passed = False
            flags.append(passed)
            csv_rows.append(dict(delta=delta,gain=g,burn=burn,start=i,early_radius=row[0],late_radius=row[1],passed=passed))
        mean = float(computed[:,1].mean()) if np.isfinite(computed).all() else None
        cells.append(dict(delta=delta,gain=g,burn=burn,mean_radius=mean,radii=radii,
                          ratio=mean/expected if expected is not None and mean is not None else None))
        extended = np.empty((0,2),dtype=np.longdouble)
        if available:
            gd = critical_gain(cfg,np.longdouble)+np.longdouble(str(delta))
            extended = evolve(starts[0],steps,gd,cfg,dtype=np.longdouble)
            zd = to_modal(blocks(extended,burn,size),modal_basis(gd,cfg))
            observed = np.abs(zd).mean(axis=-1)
            observed = ([float(v) if np.isfinite(v) else None for v in observed]
                        if np.isfinite(extended).all() else [None,None])
            checks.append(dict(delta=delta, **precision_record(0, {'radii':radii[0]}, {'radii':observed},cfg,check_rotation=False)))
        np.savez_compressed(out/f'local-{ci}.npz', paths=batch, extended=extended)
        paths.append(batch); burns.append(burn)
    positive = [row for row in cells if row['delta']>0]
    slope = None
    if all(r['mean_radius'] is not None and r['mean_radius']>0 for r in positive):
        slope = float(np.polyfit(np.log([r['delta'] for r in positive]),np.log([r['mean_radius'] for r in positive]),1)[0])
    lo,hi = cfg['local_slope_band']
    flags.append(slope is not None and lo<=slope<=hi)
    precision = 'supported' if checks and all(v['passed'] for v in checks) else 'inconclusive'
    if precision != 'supported':
        reasons.append('local extended-precision check unavailable or disagrees')
    if not origin_ok:
        reasons.append('exact origin control moved')
    if None in flags:
        reasons.append('nonfinite local modal radius')
    if False in flags:
        reasons.append('at least one finite amplitude, drift or scaling check failed')
    decision = status(flags) if precision == 'supported' and origin_ok else 'inconclusive'
    write_csv(out/'local.csv',list(csv_rows[0]),csv_rows)
    return dict(status=decision,cells=cells,slope=slope,reasons=reasons),precision,checks,dict(local=paths,local_burns=burns)


def run(config, out):
    config,out = Path(config),Path(out)
    inputs = {'config.json': config.read_bytes(), **{name:config.with_name(name).read_bytes()
              for name in ('protocol.md','analysis.md')}}
    cfg = load_config(inputs['config.json'])
    if any(not inputs[name].decode('utf-8').strip() for name in ('protocol.md','analysis.md')):
        raise ValueError('protocol and analysis must not be empty')
    if {'001-memory','001b-diagnostics','001c-mechanism'}.intersection(out.resolve().parts):
        raise ValueError('cannot write into an earlier milestone')
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError('output must be absent or an empty directory')
    theory = normal_form(cfg)
    theory['decisions'] = {
        'crossing': status([theory['crossing_status'] == 'transverse']),
        'nonresonance': status([theory['nonresonance_status'] == 'strong_nonresonant'
                               if theory['resonance_distances'] is not None else None]),
        'nondegeneracy': status([abs(theory['lyapunov']) > 1e-12
                                 if theory['lyapunov'] is not None else None]),
    }
    for gain in [cfg['candidate_g'], *(float(critical_gain(cfg))+d for d in cfg['local_deltas'])]:
        modal_basis(gain,cfg)
    from .geometry_report import publish

    root = Path(__file__).resolve().parent.parent
    lock = (root/'uv.lock').read_bytes()
    out.mkdir(parents=True,exist_ok=True)
    for name,data in inputs.items():
        (out/name).write_bytes(data)
    eps64,epslong = np.finfo(np.float64).eps,np.finfo(np.longdouble).eps
    available = epslong<eps64
    candidate,cp,checks,arrays = candidate_run(cfg,out,available)
    local,lp,local_checks,local_arrays = local_run(cfg,out,available,candidate['origin_ok'])
    precision = dict(candidate=cp,local=lp,candidate_checks=checks,local_checks=local_checks,
                     float64_eps=float(eps64),longdouble_eps=float(epslong))
    summary = dict(theory=theory,candidate=candidate,local=local,precision=precision)
    write_json(out/'summary.json',summary)
    sources = {name:Path(__file__).with_name(name).read_bytes() for name in (
        'geometry.py','geometry_math.py','geometry_metrics.py','geometry_report.py',
        'model.py','experiment.py','analysis.py','presentation.py')}
    manifest = dict(sha256={name:hashlib.sha256(v).hexdigest() for name,v in (inputs|sources|{'uv.lock':lock}).items()},
                    python=sys.version,platform=platform.platform(),dependencies={k:version(k) for k in ('numpy','matplotlib')},
                    seed=cfg['seed'],rng='PCG64 SeedSequence([seed,cohort,start]); candidate=0, locals=1+config index',
                    axes={'paths':['start','step','x/h'],'extended_candidate':['start','step','x/h'],
                          'extended_local':['step','x/h'],'perturbations':['trial','step','x/h']},
                    indexing='state at step 0 is initial; analysed blocks start at burn+1',
                    files={'candidate':'candidate.npz','local':[f'local-{i}.npz' for i in range(len(cfg['local_deltas']))]})
    write_json(out/'manifest.json',manifest)
    publish(out,cfg,summary,arrays|local_arrays)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args = parser.parse_args()
    try:
        summary = run(args.config,args.out)
    except (ValueError,OSError,KeyError,TypeError,OverflowError) as exc:
        print(f'{parser.prog}: {exc}',file=sys.stderr)
        return 1
    for key in ('attraction','transverse','motion','lock_screen'):
        print(f'{key}: {summary["candidate"][key]}')
    print(f'local bifurcation: {summary["theory"]["status"]}; numerical agreement: {summary["local"]["status"]}')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
