"""Execute the frozen 1G experiment into a fresh output directory."""
import argparse
import json
import platform
import sys
from importlib.metadata import version
from pathlib import Path

import numpy as np

from .confirmation_core import matched_resonator
from .discrimination import linear_unit_rms, origin_matrix
from .discrimination_core import Anchor, challenge_drives, digest, evolve, rng, unique_drives
from .geometry_math import from_modal, to_modal
from .model import simulate


NAMES = ('candidate', 'stable_gain', 'resonator', 'slow_resonator')
ARMS = ('primary', 'equal_drive', 'unforced', 'on_curve')


def positive_pole(params):
    poles = np.linalg.eigvals(origin_matrix(params))
    selected = poles[np.imag(poles) > 0]
    return complex(selected[0]) if len(selected) == 1 else None


def models(cfg):
    c = cfg['model']
    common = dict(b=c['b'], alpha=c['alpha'])
    baseline = dict(common, g=c['baseline_g'])
    resonator = matched_resonator(c)
    theta = np.angle(positive_pole(resonator))
    radius = 2**(-1/cfg['slow_half_life'])
    alpha = c['alpha']
    gain = 2*radius*np.cos(theta)-(1-alpha)
    slow = dict(g=float(gain), b=float((radius**2-gain*(1-alpha))/alpha), alpha=alpha)
    params = dict(zip(NAMES, (dict(common,g=c['candidate_g']), baseline, resonator, slow), strict=True))
    tol = cfg['precision']['pole_tol']
    records = {}
    targets = {'resonator': (abs(positive_pole(baseline)), np.angle(positive_pole(params['candidate']))),
               'slow_resonator': (radius, theta)}
    for name, param in params.items():
        pole = positive_pole(param)
        r, angle = (abs(pole), float(np.angle(pole))) if pole is not None else (None,None)
        valid = r is not None and (name == 'candidate' or r < 1)
        if name in targets and valid:
            r0, a0 = targets[name]
            valid = abs(r-r0) <= tol and abs(angle-a0) <= tol
        records[name] = dict(radius=r, angle_rad=angle, valid=bool(valid))
    return params, records


def calibration(cfg, anchor, params, out):
    c = cfg['calibration']
    sigma = cfg['perturbation']['candidate_sigma']
    n,burn,samples = (c[k] for k in ('replicates','burn','samples'))
    cut = n//2
    starts = np.stack([rng(cfg,0,i,stream=0).uniform(-c['initial_box'],c['initial_box'],2) for i in range(n)])
    z = np.stack([rng(cfg,0,i).standard_normal(burn+samples) for i in range(n)])
    unique = unique_drives(z)
    lo,hi = np.array(c['radius_band'])*anchor.mean_radius
    stored = {}

    def measure(name, scale, label, selection):
        r = np.abs(to_modal(evolve(starts[selection], scale*z[selection],params[name],
                                   linear=name.endswith('resonator'),burn=burn)[:,1:],anchor.q))
        if r.shape != (len(starts[selection]), samples) or not np.isfinite(r).all():
            raise ValueError(f'invalid calibration trajectory: {name} {scale}')
        ms = np.mean(r*r,axis=1)
        frac = np.mean((r>=lo)&(r<=hi),axis=1)
        stored[f'{label}_modal_ms'] = ms
        stored[f'{label}_band_fraction'] = frac
        return float(np.sqrt(ms.mean())), float(frac.mean())

    fit = slice(None,cut)
    held = slice(cut,None)
    target, fit_band = measure('candidate',sigma,'candidate_fit',fit)
    validated, support = measure('candidate',sigma,'candidate_validation',held)
    records = {'candidate': dict(sigma=sigma,fit_rms=target,fit_band=fit_band,validation_rms=validated,
                                 relative_error=0.,band_fraction=support,valid=unique and support>=c['band_fraction_min'])}
    grid = []
    for i, scale in enumerate(c['stable_gain_sigma_grid']):
        rms, band = measure('stable_gain',scale,f'grid{i}',fit)
        grid.append(dict(sigma=scale, rms=rms, band_fraction=band, relative_error=abs(rms/target-1)))
    selected = min(grid,key=lambda r:(r['relative_error'],r['sigma']))
    for name in NAMES[1:]:
        unit = None if name=='stable_gain' else linear_unit_rms(params[name],anchor.q)
        scale = selected['sigma'] if unit is None else target/unit
        rms, band = measure(name,scale,f'{name}_validation',held)
        err = abs(rms/validated-1)
        records[name] = dict(sigma=scale,fit_rms=selected['rms'] if unit is None else target,
                             unit_input_rms=unit,validation_rms=rms,relative_error=err,band_fraction=band,
                             valid=unique and err<=c['rms_error_max'] and band>=c['band_fraction_min'])
    np.savez_compressed(out/'calibration.npz',starts=starts,innovations=z,**stored)
    return dict(models=records,grid=grid,unique_innovations=unique,fit_count=cut,validation_count=n-cut)


def kick_states(anchor, cfg, *, on_curve=False):
    shadow = to_modal(anchor.starts[:,0],anchor.q)
    angle = cfg['perturbation']['angle_rad']
    phases = np.angle(shadow)[:,None]+np.array([0,-angle,angle])
    radii = anchor.ref.radius_at(phases) if on_curve else np.abs(shadow)[:,None]
    return from_modal(radii*np.exp(1j*phases),anchor.q)


def phase_metrics(states, anchor, cfg):
    """Metrics with axes (block, phase, sign, time); masks never become observed zeros."""
    z = to_modal(states,anchor.q)
    r = np.abs(z)
    shadow = z[:,:,0:1]
    branches = z[:,:,1:]
    diff = np.angle(branches)-np.angle(shadow)
    sign = np.array([-1.,1.])[None,None,:,None]
    floor = cfg['perturbation']['phase_radius_floor']*anchor.mean_radius
    return dict(retention=np.sin(sign*diff)/np.sin(cfg['perturbation']['angle_rad']),
                circular=1-np.cos(diff),eligible=(r[:,:,1:]>=floor)&(r[:,:,0:1]>=floor),
                amplitude=np.abs(r[:,:,1:]-r[:,:,0:1])/anchor.mean_radius,
                state_separation=np.linalg.norm(states[:,:,1:]-states[:,:,0:1],axis=-1),
                radius=r)


def masked_mean(values, mask, axes):
    total = mask.sum(axis=axes)
    count = np.where(mask,values,0).sum(axis=axes)
    return np.divide(count,total,out=np.full_like(count,np.nan,dtype=float),where=total!=0)


def trace_summary(metric, p):
    e = metric['eligible']
    def plain(array):
        return np.asarray(array).tolist()
    def nullable(array):
        return [float(a) if np.isfinite(a) else None for a in np.atleast_1d(array)]
    curves = dict(eligible=plain(e.mean(axis=(0,1,2))),
                  retention=nullable(masked_mean(metric['retention'],e,(0,1,2))),
                  circular=nullable(masked_mean(metric['circular'],e,(0,1,2))),
                  amplitude=plain(metric['amplitude'].mean(axis=(0,1,2))),
                  state_separation=plain(metric['state_separation'].mean(axis=(0,1,2))),
                  modal_radius=plain(metric['radius'].mean(axis=(0,1))))
    windows = []
    for lo,hi in (p['primary_window'],*p['secondary_windows']):
        sl = slice(lo,hi+1)
        mask = e[...,sl]
        values = {k:nullable(masked_mean(metric[k][...,sl],mask,(0,1,2,3)))[0]
                  for k in ('retention','circular')}
        values.update({k:float(metric[k][...,sl].mean()) for k in ('amplitude','state_separation')})
        windows.append(dict(first=lo,last=hi,eligible=float(mask.mean()),**values))
    return dict(curves=curves,windows=windows)


def wide_audit(starts, drive, states, params, anchor, cfg, *, linear):
    if np.finfo(np.longdouble).nmant <= np.finfo(np.float64).nmant:
        return dict(valid=False,max_error=None,eligible_equal=None)
    wide = np.empty(states.shape,dtype=np.longdouble)
    wide[...,0,:] = starts
    g,b,a = (np.longdouble(params[k] if linear else str(params[k])) for k in ('g','b','alpha'))
    for i,e in enumerate(drive.T):
        x,h = np.moveaxis(wide[...,i,:],-1,0)
        u = g*x-b*h+e[:,None].astype(np.longdouble)
        wide[...,i+1,0] = u if linear else np.tanh(u)
        wide[...,i+1,1] = (1-a)*h+a*x
    if not np.isfinite(wide).all():
        return dict(valid=False,max_error=None,eligible_equal=None)
    error = float(np.max(np.abs(wide-states)))
    floor = cfg['perturbation']['phase_radius_floor']*anchor.mean_radius
    def mask(path):
        above = np.abs(to_modal(path,anchor.q))>=floor
        return above[:,1:]&above[:,0:1]
    equal = np.array_equal(mask(wide),mask(states))
    return dict(valid=bool(equal and error<=cfg['precision']['state_tol']),max_error=error,eligible_equal=equal)


def decide(inference, retention, contrasts, valid_candidate, valid_controls):
    hp = inference
    eligible = {k:valid_candidate and valid_controls[k] and contrasts.get(k) is not None for k in NAMES[1:]}
    advantage = {k:bool(ok and contrasts[k]['lower'] > hp['advantage_margin']) for k,ok in eligible.items()}
    margin = hp['equivalence_margin']
    equivalent = [k for k,ok in eligible.items() if ok and -margin<contrasts[k]['lower'] and contrasts[k]['upper']<margin]
    valid_candidate = valid_candidate and retention is not None
    if valid_candidate and retention['lower']>hp['retention_min'] and all(advantage.values()):
        label = 'distinctive finite-window retention'
    elif valid_candidate and retention['upper']<hp['retention_min']:
        label = 'signature not supported'
    elif equivalent:
        label = 'measured response equivalent to a damped control'
    elif valid_candidate and all(eligible.values()):
        label = 'unresolved'
    else:
        label = 'inconclusive due to validity'
    return dict(decision=label,advantage=advantage,equivalent_controls=equivalent,
                candidate_valid=bool(valid_candidate),contrast_valid=eligible)


def analyse(cfg, primary, gate, cal, poles, out):
    p = cfg['perturbation']
    hp = cfg['inference']
    n = p['replicates']
    indices = rng(cfg,2,stream=0).integers(n,size=(hp['bootstrap_resamples'],n))
    q = hp['family_alpha']/16
    first,last = p['primary_window']
    scores = {}
    def ci(key, values):
        scores[key] = values
        if not np.isfinite(values).all():
            return None
        lo,hi = np.quantile(values[indices].mean(axis=1),[q,1-q],method='linear')
        return dict(mean=float(values.mean()),lower=float(lo),upper=float(hi))
    def region(name,key):
        return primary[name][key][...,first:last+1]
    axes = (1,2,3)
    amplitude = {name:ci(f'amplitude_{name}',region(name,'amplitude').mean(axis=axes)) for name in primary}
    masks = {name:region(name,'eligible') for name in primary}
    fractions = {name:float(v.mean(axis=axes).min()) for name,v in masks.items()}
    numeric = {name:bool(gate and cal['models'][name]['valid'] and poles[name]['valid'] and primary[name]['precision_valid']
                         and amplitude[name] is not None and amplitude[name]['upper']<p['amplitude_error_max'])
               for name in primary}
    ret, contrasts, jointly, ctr_valid = None, {}, {}, {}
    if 'candidate' in primary:
        rc = region('candidate','retention')
        mc = masks['candidate']
        ret = ci('candidate_retention',masked_mean(rc,mc,axes))
        scores['candidate_eligible_fraction'] = mc.mean(axis=axes)
    for name in NAMES[1:]:
        allowed = name in primary and 'candidate' in primary
        contrasts[name] = None
        jointly[name] = None
        if allowed:
            joint = mc & masks[name]
            frac = joint.mean(axis=axes)
            jointly[name] = float(frac.min())
            scores[f'joint_fraction_{name}'] = frac
            contrasts[name] = ci(f'contrast_{name}',masked_mean(rc-region(name,'retention'),joint,axes))
        ctr_valid[name] = bool(allowed and numeric[name] and jointly[name]>=p['min_block_eligible_fraction'])
    can_valid = numeric.get('candidate',False) and fractions['candidate']>=p['min_block_eligible_fraction']
    np.savez_compressed(out/'block-scores.npz',**scores)
    summary = decide(hp,ret,contrasts,can_valid,ctr_valid)
    return dict(summary,retention=ret,contrasts=contrasts,amplitude=amplitude,amplitude_and_model_valid=numeric,
                min_block_eligible=fractions,min_block_joint_eligible=jointly,interval_quantiles=[q,1-q])


def run(config,out):
    if out.exists() and any(out.iterdir()):
        raise ValueError('output directory is not empty')
    protocol = config.with_name('protocol.md')
    cfg = json.loads(config.read_text())
    reference = (config.parent/cfg['reference']['directory_from_experiment']).resolve()
    p = cfg['perturbation']
    # 1F's anchor helper also constructs radial kicks; only its shadows are used in 1G.
    anchor = Anchor(reference,dict(cfg,perturbation=dict(p,radial_fraction=0.)))
    out.mkdir(parents=True,exist_ok=True)
    (out/'config.json').write_bytes(config.read_bytes())
    (out/'protocol.md').write_bytes(protocol.read_bytes())
    params,poles = models(cfg)
    starts = kick_states(anchor,cfg)
    curved = kick_states(anchor,cfg,on_curve=True)
    mode = to_modal(starts,anchor.q)
    mismatch = float(np.abs(np.abs(mode[:,1:])-np.abs(mode[:,0:1])).max())
    target = np.array([-p['angle_rad'],p['angle_rad']])
    angle_error = float(np.abs(np.angle(mode[:,1:]/mode[:,0:1])-target).max())
    kick_ok = max(mismatch,angle_error)<=cfg['precision']['kick_tol']
    z = challenge_drives(cfg,1,p['replicates'])
    unique = unique_drives(z)
    cal = calibration(cfg,anchor,params,out)
    np.savez_compressed(out/'challenge-inputs.npz',innovations=z,starts=starts,on_curve_starts=curved,mode=anchor.q)
    e = p['candidate_sigma']*z[0,0]
    shadow = np.column_stack(simulate(*starts[0,0],e,**params['candidate']))
    zero = evolve(np.broadcast_to(starts[0,0],(2,2)),e,params['candidate'])
    zero_ok = np.array_equal(zero[0],zero[1]) and np.allclose(shadow,zero[0],rtol=0,atol=1e-13)
    primary, report = {}, {}
    for arm in ARMS:
        arm_starts = curved if arm=='on_curve' else starts
        report[arm] = {}
        for name in NAMES:
            sigma = 0. if arm=='unforced' else p['candidate_sigma'] if arm=='equal_drive' else cal['models'][name]['sigma']
            forcing = sigma*z
            linear = name.endswith('resonator')
            states = evolve(arm_starts,forcing[:,:,None,:],params[name],linear=linear)
            if (states.shape != (*z.shape[:2],3,z.shape[-1]+1,2) or not np.isfinite(states).all()
                    or not np.array_equal(states[...,0,:],np.broadcast_to(arm_starts,states.shape[:3]+(2,)))):
                report[arm][name] = dict(sigma=sigma,invalid='invalid state shape, anchor, or finiteness')
                continue
            metrics = phase_metrics(states,anchor,cfg)
            row = report[arm][name] = dict(sigma=sigma,**trace_summary(metrics,p))
            if arm=='primary':
                audit = wide_audit(starts,forcing[0],states[0],params[name],anchor,cfg,linear=linear)
                primary[name] = dict(metrics,precision_valid=audit['valid'])
                row['precision'] = audit
                np.savez_compressed(out/f'primary-{name}.npz',states=states,forcing=forcing)
    gate = bool(kick_ok and unique and zero_ok and cal['unique_innovations'])
    result = dict(inference=analyse(cfg,primary,gate,cal,poles,out),params=params,poles=poles,calibration=cal,arms=report,
                  gates=dict(reference=True,modal_gap=float(anchor.ref.max_gap),anchor_mean_radius=anchor.mean_radius,
                             kicks=bool(kick_ok),kick_radius_error=mismatch,kick_angle_error=angle_error,
                             challenge_unique=bool(unique),zero_kick=bool(zero_ok)))
    (out/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    publish(result,out)
    package = Path(__file__).parent
    sources = ('phase_retention','discrimination','discrimination_core','confirmation_core','geometry_math','geometry_metrics','model')
    manifest = dict(seed=cfg['seed'],python=platform.python_version(),platform=platform.platform(),numpy=np.__version__,
                    matplotlib=version('matplotlib'),longdouble_mantissa_bits=np.finfo(np.longdouble).nmant+1,
                    sources={f'{k}.py':digest(package/f'{k}.py') for k in sources},
                    reference=cfg['reference']['sha256'],artifacts={f.name:digest(f) for f in sorted(out.iterdir())})
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return result


def publish(summary,out):
    def num(x):
        return 'n/a' if x is None else f'{x:.5g}'
    def interval(row):
        return 'n/a' if row is None else f"{num(row['mean'])} [{num(row['lower'])}, {num(row['upper'])}]"
    i = summary['inference']
    lines = ['# Milestone 1G: Direct phase retention','',f"**Frozen decision: {i['decision']}.**",'',
             'Amplitude validity and phase retention are reported separately. Intervals use the frozen eight-endpoint family.', '',
             '| Primary comparison | Held-out RMS error | Validation band fraction | Amplitude error [interval] | Min block phase eligibility* | Retention or contrast [interval] | Valid phase result |',
             '|---|---:|---:|---:|---:|---:|---|']
    for name in NAMES:
        cal = summary['calibration']['models'][name]
        is_c = name=='candidate'
        ret = i['retention'] if is_c else i['contrasts'][name]
        v = i['candidate_valid'] if is_c else i['contrast_valid'][name]
        eligibility = i['min_block_eligible'].get(name) if is_c else i['min_block_joint_eligible'][name]
        lines.append(f"| {name} | {cal['relative_error']:.2%} | {cal['band_fraction']:.2%} | {interval(i['amplitude'].get(name))} | {num(eligibility)} | {interval(ret)} | {'yes' if v else 'no'} |")
    lines += ['', '*Candidate-only mask for the absolute candidate score; joint mask for contrasts.', '',
              f"Equivalent controls: {', '.join(i['equivalent_controls']) or 'none'}. Per-control advantage: {', '.join(k for k,v in i['advantage'].items() if v) or 'none'}. ",
              'Candidate minus control is a paired signed-alignment contrast, not a contrast of unconditional circular distances.', '',
              '## Calibration and numerical checks', '',
              '| Model | σ matched | Unit-input RMS (linear) | Pole modulus | Precision max state error | Precision passed |',
              '|---|---:|---:|---:|---:|---|']
    for name in NAMES:
        c = summary['calibration']['models'][name]
        d = summary['arms']['primary'][name].get('precision',{})
        lines.append(f"| {name} | {num(c['sigma'])} | {num(c.get('unit_input_rms'))} | {num(summary['poles'][name]['radius'])} | {num(d.get('max_error'))} | {d.get('valid',False)} |")
    lines += ['', 'Global gates and kick errors: `' + json.dumps(summary['gates']) + '`. See `summary.json` for the frozen calibration grid and per-model, per-arm time curves and windows.', '',
              '## Descriptive late-window response by arm', '',
              '| Arm | Model | Signed alignment | Circular separation | Phase eligibility | Absolute amplitude error | Full-state distance |',
              '|---|---|---:|---:|---:|---:|---:|']
    for arm,models_ in summary['arms'].items():
        for name,r in models_.items():
            if 'windows' not in r:
                lines.append(f"| {arm} | {name} | {r['invalid']} | n/a | n/a | n/a | n/a |")
                continue
            m = r['windows'][0]
            lines.append(f"| {arm} | {name} | " + ' | '.join(num(m[k]) for k in ('retention','circular','eligible','amplitude','state_separation')) + ' |')
    lines += ['', 'Descriptive arm averages pool eligible observations and are not the block-weighted primary estimators. In the unforced arm a phase near the origin may be unobservable; missing alignment is not zero retention. The slow control was fixed before simulation. Output-RMS matching does not equalize spectra or full amplitude distributions.', '',
              'Common forcing can synchronize even a self-sustaining oscillator. These are finite-window statements about the specified conditions, not permanent phase memory or proof that feedback is necessary across architectures.', '',
              'Replay into a new directory: `uv run --locked python -m archetypal_dynamics.phase_retention --config experiments/001g-phase-retention/config.json --out NEW_DIR`.', '']
    (out/'report.md').write_text('\n'.join(lines))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args = parser.parse_args(argv)
    try:
        result = run(args.config,args.out)
    except (OSError,ValueError,KeyError) as error:
        print(f'001G: {error}',file=sys.stderr)
        return 2
    print(result['inference']['decision'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
