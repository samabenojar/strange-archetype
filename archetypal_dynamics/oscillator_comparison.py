"""Execute the frozen 1H self-sustaining oscillator comparison."""
import argparse
import json
import platform
from pathlib import Path

import numpy as np

from .discrimination_core import Anchor, challenge_drives, digest, evolve, rng, unique_drives
from .geometry_math import from_modal, to_modal
from .phase_retention import masked_mean, wide_audit


LABELS = ('candidate', 'circle')


def advance(z, drive, coefficients):
    radius, rho, rotation, u = coefficients
    return (radius + rho*(np.abs(z)-radius))*np.exp(1j*(np.angle(z)+rotation)) + drive*u


def circle(starts, forcing, coefficients, *, burn=0):
    z = np.broadcast_to(starts, np.broadcast_shapes(np.shape(starts), forcing.shape[:-1]))
    n = forcing.shape[-1]
    out = np.empty((*z.shape,n-burn+1), dtype=np.complex128)
    if burn == 0:
        out[...,0] = z
    for i in range(n):
        z = advance(z, forcing[...,i], coefficients)
        if i+1 >= burn:
            out[...,i+1-burn] = z
    return out


def candidate_step(z, drive, anchor, params):
    x,h = np.moveaxis(from_modal(z,anchor.q),-1,0)
    g,b,a = (params[k] for k in ('g','b','alpha'))
    return to_modal(np.stack((np.tanh(g*x-b*h+drive),(1-a)*h+a*x),axis=-1),anchor.q)


def deterministic(cfg, anchor, params):
    phases = np.arange(cfg['reference']['phase_count'])*2*np.pi/cfg['reference']['phase_count']
    mid = phases+np.pi/len(phases)
    radius = anchor.mean_radius
    probe = radius*cfg['deterministic']['radial_probe_relative']
    u = complex(np.asarray(to_modal(np.array([1.,0.]),anchor.q)).item())
    def measure(phi):
        r = anchor.ref.radius_at(phi)
        unit = np.exp(1j*phi)
        moved = candidate_step(r*unit,0.,anchor,params)
        plus = candidate_step((r+probe)*unit,0.,anchor,params)
        minus = candidate_step((r-probe)*unit,0.,anchor,params)
        def error(z):
            return np.abs(z)-anchor.ref.radius_at(np.angle(z))
        return np.stack((r,np.angle(moved/unit),(error(plus)-error(minus))/(2*probe)),axis=-1)

    fit, held = measure(phases), measure(mid)
    rotation,rho = fit.mean(axis=0)[1:]
    coefficients = (radius,rho,rotation,u)
    expected = held.mean(axis=0)
    err = np.abs(np.array([radius,rotation,rho])/expected-1)
    valid = np.isfinite(err).all() and np.max(err)<=cfg['deterministic']['relative_error_max'] and 0<rho<1 and 0<rotation<np.pi
    return coefficients, phases, mid, dict(valid=bool(valid), fit=fit.tolist(), validation=held.tolist(),
                   validation_candidate=expected.tolist(),validation_circle=[float(radius),float(rotation),float(rho)],
                   relative_errors=err.tolist(),modal_input=[float(u.real),float(u.imag)])


def calibrate(cfg, anchor, params, coefficients, out):
    c,p = cfg['calibration'],cfg['perturbation']
    n,burn,count = (c[k] for k in ('replicates','burn','samples'))
    sigma = p['candidate_sigma']
    starts = np.stack([rng(cfg,0,j,stream=0).uniform(-c['initial_box'],c['initial_box'],2) for j in range(n)])
    noise = np.stack([rng(cfg,0,j).standard_normal(burn+count) for j in range(n)])
    lo,hi = np.array(c['band'])*anchor.mean_radius
    def stats(z):
        r = np.abs(z[:,1:])
        if r.shape[1]!=count or not np.isfinite(r).all():
            raise ValueError('invalid calibration radii')
        return dict(rms=float(np.sqrt(np.mean(r*r))),band=float(np.mean((r>=lo)&(r<=hi))))
    fit, held = slice(None,n//2),slice(n//2,None)
    target = to_modal(evolve(starts,sigma*noise,params,burn=burn),anchor.q)
    target_fit,target_held = stats(target[fit]),stats(target[held])
    modal = to_modal(starts,anchor.q)
    grid = [dict(scale=s,**stats(circle(modal[fit],s*sigma*noise[fit],coefficients,burn=burn))) for s in c['scales']]
    chosen = min(grid,key=lambda item:(abs(item['rms']/target_fit['rms']-1),item['scale']))['scale']
    control_held = stats(circle(modal[held],chosen*sigma*noise[held],coefficients,burn=burn))
    error = abs(control_held['rms']/target_held['rms']-1)
    unique = unique_drives(noise)
    valid = unique and error<=c['relative_error_max'] and min(target_held['band'],control_held['band'])>=c['band_fraction_min']
    np.savez_compressed(out/'calibration.npz',starts=starts,innovations=noise)
    return dict(valid=bool(valid),unique=unique,candidate_fit=target_fit,candidate_validation=target_held,
                circle_validation=control_held,relative_rms_error=error,scale=chosen,grid=grid)


def phase_response(cfg, anchor, params, coefficients, phases, scale):
    p = cfg['calibration']['phase_probe']
    drive = p*cfg['perturbation']['candidate_sigma']
    z = anchor.ref.radius_at(phases)*np.exp(1j*phases)
    w = anchor.mean_radius*np.exp(1j*phases)
    cand = np.angle(candidate_step(z,drive,anchor,params)/candidate_step(z,-drive,anchor,params))/(2*p)
    ctrl = np.angle(advance(w,scale*drive,coefficients)/advance(w,-scale*drive,coefficients))/(2*p)
    rms = lambda v: float(np.sqrt(np.mean(v*v)))
    mismatch = rms(cand-ctrl)/rms(cand)
    return dict(phases=phases.tolist(),candidate=cand.tolist(),circle=ctrl.tolist(),candidate_rms=rms(cand),
                circle_rms=rms(ctrl),relative_mismatch=mismatch,
                substantial=mismatch>cfg['calibration']['substantial_phase_mismatch'])


def audit_circle(starts, drive, z, coefficients, q, floor, tolerance):
    if np.finfo(np.longdouble).nmant<=np.finfo(float).nmant:
        return dict(valid=False,max_error=None,eligible_equal=None)
    radius,rho,advance_angle = (np.longdouble(v) for v in coefficients[:3])
    u = np.clongdouble(coefficients[3])
    state = starts.astype(np.clongdouble)
    error,equal = 0.,True
    for t in range(z.shape[-1]):
        error = max(error,float(np.max(np.abs(from_modal(state-z[...,t],q)))))
        equal &= np.array_equal(np.abs(state)>=floor,np.abs(z[...,t])>=floor)
        if t<drive.shape[-1]:
            r,phase = np.abs(state),np.angle(state)+advance_angle
            nr = radius+rho*(r-radius)
            state = nr*(np.cos(phase)+1j*np.sin(phase))+drive[:,None,t].astype(np.longdouble)*u
    return dict(valid=bool(np.isfinite(state).all() and equal and error<=tolerance),max_error=error,eligible_equal=bool(equal))


def metric(z,floor,angle):
    r = np.abs(z)
    diff = np.angle(z[:,:,1:])-np.angle(z[:,:,0:1])
    return dict(alignment=np.sin(diff*np.array([-1,1])[None,None,:,None])/np.sin(angle),
                circular=1-np.cos(diff),eligible=(r[:,:,1:]>=floor)&(r[:,:,0:1]>=floor),
                amplitude=np.abs(r[:,:,1:]-r[:,:,0:1]))


def decision(ret, contrast, valid, hp):
    if not valid:
        return 'inconclusive due to validity'
    if ret['lower']>hp['retention_min'] and contrast['lower']>hp['advantage_margin']:
        return 'advantage'
    m = hp['equivalence_margin']
    if -m<contrast['lower'] and contrast['upper']<m:
        return 'equivalence'
    return 'unresolved'


def challenge(cfg, anchor, params, coeff, phases, scale, global_valid, out):
    p,hp = cfg['perturbation'],cfg['inference']
    sigma,angle,n = (p[k] for k in ('candidate_sigma','angle_rad','replicates'))
    floor = p['phase_radius_floor']*anchor.mean_radius
    phases = phases[:,None]+np.array([0,-angle,angle])
    starts = [r*np.exp(1j*phases) for r in (anchor.ref.radius_at(phases[:,0])[:,None],anchor.mean_radius)]
    physical = from_modal(starts[0],anchor.q)
    candidate_start = to_modal(physical,anchor.q)
    tol = cfg['precision']['kick_tol']
    kicks = all(np.max(np.abs(np.abs(z[:,1:])-np.abs(z[:,0:1])))<=tol and
                np.max(np.abs(np.angle(z[:,1:]/z[:,0:1])-[-angle,angle]))<=tol for z in (candidate_start,starts[1]))
    drives = challenge_drives(cfg,1,n)
    unique = unique_drives(drives)
    applied = sigma*drives
    shape = (*drives.shape[:2],3,p['steps']+1)
    states = evolve(physical,applied[:,:,None,:],params)
    cz = to_modal(states,anchor.q)
    audit_cfg = dict(cfg,precision=dict(state_tol=cfg['precision']['state_tol']),perturbation=p)
    audits = {'candidate':wide_audit(physical,applied[0],states[0],params,anchor,audit_cfg,linear=False)}
    del states
    oz = circle(starts[1],(applied*scale)[:,:,None,:],coeff)
    audits['circle'] = audit_circle(starts[1],applied[0]*scale,oz[0],coeff,anchor.q,floor,cfg['precision']['state_tol'])
    complete = all(z.shape==shape and np.isfinite(z).all() for z in (cz,oz))
    shared = bool(global_valid and kicks and unique and complete and all(v['valid'] for v in audits.values()))
    cm,om = (metric(z,floor,angle) for z in (cz,oz))
    del cz,oz
    intervals, scores, curves = {},{},{}
    ids = rng(cfg,2,stream=0).integers(n,size=(hp['bootstrap_resamples'],n))
    q = hp['family_alpha']/16
    def ci(key,values):
        scores[key] = values
        if not np.isfinite(values).all():
            return None
        l,u = np.quantile(values[ids].mean(axis=1),[q,1-q],method='linear')
        return dict(mean=float(values.mean()),lower=float(l),upper=float(u))
    def finite_or_none(x):
        return float(x) if np.isfinite(x) else None
    for name,m in zip(LABELS,(cm,om),strict=True):
        e = m['eligible']
        curves[name] = dict(eligible=e.mean(axis=(0,1,2)).tolist(),
                            amplitude=(m['amplitude'].mean(axis=(0,1,2))/anchor.mean_radius).tolist())
        for k in ('alignment','circular'):
            curves[name][k] = [finite_or_none(v) for v in masked_mean(m[k],e,(0,1,2))]
    descriptive = []
    for label,window in [('benchmark',p['benchmark']),('primary',p['primary']),*((None,w) for w in p['descriptive'])]:
        first,last = window
        sel = slice(first,last+1)
        c,o = ({k:v[...,sel] for k,v in m.items()} for m in (cm,om))
        m1,m2 = c['eligible'],o['eligible']
        joint = m1&m2
        axes = (1,2,3)
        per_model = {}
        for name,m,mask in zip(LABELS,(c,o),(m1,m2),strict=True):
            per_model[name] = dict(alignment=finite_or_none(masked_mean(m['alignment'],mask,(0,1,2,3))),
                                   circular=finite_or_none(masked_mean(m['circular'],mask,(0,1,2,3))),
                                   eligibility=float(mask.mean()),amplitude=float(m['amplitude'].mean()/anchor.mean_radius))
        descriptive.append(dict(first=first,last=last,models=per_model))
        if label is None:
            continue
        fractions = {'candidate':m1.mean(axis=axes),'joint':joint.mean(axis=axes)}
        scores.update({f'{label}_{k}_eligibility':v for k,v in fractions.items()})
        eligibility = {k:float(v.min()) for k,v in fractions.items()}
        amp = {name:ci(f'{label}_{name}_amplitude',m['amplitude'].mean(axis=axes)/anchor.mean_radius)
               for name,m in zip(LABELS,(c,o),strict=True)}
        ret = ci(f'{label}_alignment',masked_mean(c['alignment'],m1,axes))
        contrast = ci(f'{label}_contrast',masked_mean(c['alignment']-o['alignment'],joint,axes))
        valid = (shared and min(eligibility.values())>=p['min_block_eligible'] and ret is not None and contrast is not None
                 and all(a is not None and a['upper']<p['amplitude_error_max'] for a in amp.values()))
        intervals[label] = dict(valid=bool(valid),candidate=ret,contrast=contrast,amplitude=amp,eligibility=eligibility,
                                decision=decision(ret,contrast,valid,hp))
    np.savez_compressed(out/'challenge.npz',candidate_starts=physical,circle_starts=starts[1],innovations=drives,**scores)
    return dict(windows=intervals,descriptive=sorted(descriptive,key=lambda row:row['first']),curves=curves,
                audits=audits,kicks=bool(kicks),unique=unique,complete=complete)


def publish(result,out):
    def interval(d):
        return 'n/a' if d is None else f"{d['mean']:.5f} [{d['lower']:.5f}, {d['upper']:.5f}]"
    fit,cal,phase,run = (result[k] for k in ('deterministic','calibration','phase_response','challenge'))
    text = ['# Milestone 1H: Self-sustaining oscillator comparison','',
            'The [archived 1G benchmark](../../001g-phase-retention/results/report.md) remains unchanged. Its candidate alignment was 0.98725 at steps 65–128; 1H uses fresh seeds and one self-sustaining control.', '',
            '| Window | Decision | Candidate signed alignment | Candidate − circle | Candidate amplitude error | Circle amplitude error | Minimum candidate / joint phase eligibility |',
            '|---|---|---:|---:|---:|---:|---:|']
    for k,w in run['windows'].items():
        text.append(f"| {k} | {w['decision']} | {interval(w['candidate'])} | {interval(w['contrast'])} | "
                    f"{interval(w['amplitude']['candidate'])} | {interval(w['amplitude']['circle'])} | "
                    f"{w['eligibility']['candidate']:.4f} / {w['eligibility']['joint']:.4f} |")
    text += ['', '## Calibration and measurement checks','',
             f"Held-out relative errors (radius, rotation, radial recovery): {', '.join(f'{x:.2%}' for x in fit['relative_errors'])}; deterministic match {'passed' if fit['valid'] else 'failed'}. "
             f"Held-out noisy RMS mismatch: {cal['relative_rms_error']:.2%}; noisy match {'passed' if cal['valid'] else 'failed'}. "
             f"Amplitude-band coverage: candidate {cal['candidate_validation']['band']:.2%}, circle {cal['circle_validation']['band']:.2%}.", '',
             f"One-step phase-response RMS (rad per standardized innovation): candidate {phase['candidate_rms']:.5f}, circle {phase['circle_rms']:.5f}; relative profile mismatch {phase['relative_mismatch']:.2%} ({'substantial' if phase['substantial'] else 'below the substantial-mismatch threshold'}). "
             'Even one-step agreement would not match phase response at every radius or after multiple steps. Do not attribute any retention difference to the original feedback loop.', '',
             f"Kick check: {run['kicks']}; unique challenge innovations: {run['unique']}; complete challenge: {run['complete']}. Extended-precision audits: `{json.dumps(run['audits'])}`.", '',
             '## Descriptive response across the 1,024-step horizon', '',
             '| Steps | Model | Signed alignment | Circular separation | Radius error / reference radius | Phase eligibility |',
             '|---|---|---:|---:|---:|---:|']
    for row in run['descriptive']:
        for name,values in row['models'].items():
            formatted = ' | '.join('n/a' if values[k] is None else f'{values[k]:.5f}'
                                   for k in ('alignment','circular','amplitude','eligibility'))
            text.append(f"| {row['first']}–{row['last']} | {name} | {formatted} |")
    text += ['', 'Signed alignment and circular separation are different observables. Similar scores can mean comparable retention or comparable loss. The circles are imposed by the control; equivalence concerns phase retention, not emergence of its geometry or permanent phase memory. Full time curves and calibration profiles are in `summary.json`.', '',
             'Replay: `uv run --locked python -m archetypal_dynamics.oscillator_comparison --config experiments/001h-oscillator/config.json --out NEW_DIR`.', '']
    (out/'report.md').write_text('\n'.join(text))


def run(config,out):
    if out.exists() and any(out.iterdir()):
        raise ValueError('output directory is not empty')
    cfg = json.loads(config.read_text())
    protocol = config.with_name('protocol.md')
    protocol_bytes = protocol.read_bytes()
    path = (config.parent/cfg['reference']['directory_from_experiment']).resolve()
    anchor = Anchor(path,dict(cfg,perturbation=dict(cfg['perturbation'],radial_fraction=0.)))
    m = cfg['model']
    params = dict(g=m['candidate_g'],b=m['b'],alpha=m['alpha'])
    out.mkdir(parents=True,exist_ok=True)
    (out/'config.json').write_bytes(config.read_bytes())
    (out/'protocol.md').write_bytes(protocol_bytes)
    coeff,phases,mid,fit = deterministic(cfg,anchor,params)
    cal = calibrate(cfg,anchor,params,coeff,out)
    pr = phase_response(cfg,anchor,params,coeff,mid,cal['scale'])
    results = challenge(cfg,anchor,params,coeff,phases,cal['scale'],fit['valid'] and cal['valid'],out)
    summary = dict(deterministic=fit,calibration=cal,phase_response=pr,challenge=results,params=params,
                   circle=dict(radius=float(coeff[0]),rho=float(coeff[1]),rotation=float(coeff[2]),input_multiplier=cal['scale']))
    (out/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    publish(summary,out)
    package = Path(__file__).parent
    sources = ('oscillator_comparison','discrimination_core','geometry_math','geometry_metrics','phase_retention')
    manifest = dict(seed=cfg['seed'],python=platform.python_version(),platform=platform.platform(),numpy=np.__version__,
                    longdouble_mantissa_bits=np.finfo(np.longdouble).nmant+1,
                    sources={f'{k}.py':digest(package/f'{k}.py') for k in sources},reference=cfg['reference']['sha256'],
                    artifacts={f.name:digest(f) for f in sorted(out.iterdir())})
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args = parser.parse_args()
    result = run(args.config,args.out)
    for name,w in result['challenge']['windows'].items():
        print(f"{name}: {w['decision']}")


if __name__=='__main__':
    main()
