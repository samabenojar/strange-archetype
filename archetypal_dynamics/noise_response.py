"""Execute the frozen Milestone 1I experiment into a new directory."""
import argparse
import json
import platform
from pathlib import Path

import numpy as np

from .discrimination_core import Anchor, digest, evolve, rng, unique_drives
from .geometry_math import from_modal, to_modal
from .noise_response_fit import fit_response, matched_step
from .noise_response_report import publish
from .oscillator_comparison import advance
from .phase_retention import masked_mean


MODELS = ('candidate', 'original', 'matched')


def decision(interval, reasons, cfg):
    if reasons or interval is None:
        return 'inconclusive due to validity'
    lo, hi = interval['lower'], interval['upper']
    d, e = cfg['difference_margin'], cfg['equivalence_margin']
    if lo > d:
        return 'candidate higher'
    if hi < -d:
        return 'candidate lower'
    if -e < lo and hi < e:
        return 'equivalent'
    return 'unresolved'


def circle_step(name, z, xi, cfg, original, scale, coeff):
    if name == 'original':
        new = advance(z, (cfg['candidate']['sigma']*xi)*scale, original)
        return new, None, None
    return matched_step(z, xi, original, coeff, cfg['response_fit'])


def evolve_circle(name, starts, noise, cfg, original, scale, coeff, *, burn=0):
    leading = np.broadcast_shapes(starts.shape, noise.shape[:-1])
    state = np.broadcast_to(starts, leading)
    steps = noise.shape[-1]
    out = np.empty((*leading, steps-burn+1), dtype=np.complex128)
    out[...,0] = state
    counts = np.zeros((3,*leading),dtype=np.int32)
    masks = np.zeros((2,*leading[1:],steps),dtype=bool) if name=='matched' and burn==0 else None
    for t in range(steps):
        state, clip, floor = circle_step(name,state,noise[...,t],cfg,original,scale,coeff)
        if t+1 >= burn:
            out[...,t+1-burn] = state
        if clip is not None and floor is not None and t >= burn:
            counts[0] += clip
            counts[1] += floor
            counts[2] += clip | floor
            if masks is not None:
                masks[...,t] = np.stack((clip[0],floor[0]))
    return out, counts, masks


def system_path(name, starts, noise, cfg, anchor, params, original, scale, coeff, *, burn=0):
    if name == 'candidate':
        states = evolve(starts, cfg['candidate']['sigma']*noise, params, burn=burn)
        return to_modal(states,anchor.q), states, None, None
    path, counts, masks = evolve_circle(name,starts,noise,cfg,original,scale,coeff,burn=burn)
    return path, None, counts, masks


def audit(name, start, noise, normal, physical, masks, anchor, cfg, params, original, scale, coeff):
    if np.finfo(np.longdouble).nmant<=np.finfo(np.float64).nmant:
        return dict(valid=False,state_max=None,eligible_equal=None,clamp_equal=None)
    threshold = cfg['challenge']['minimum_phase_radius_relative']*original[0]
    q = anchor.q.astype(np.clongdouble)
    g,b,a = (np.longdouble(str(params[k])) for k in ('g','b','alpha'))
    sigma = cfg['candidate']['sigma']
    drive = (sigma*noise).astype(np.longdouble) if name=='candidate' else ((sigma*noise)*scale).astype(np.longdouble)
    wide_original = (*map(np.longdouble,original[:3]),np.clongdouble(original[3]))
    wide_coeff = tuple(np.asarray(c,dtype=np.longdouble) for c in coeff)
    state = start.astype(np.longdouble if name=='candidate' else np.clongdouble)
    error,eligible_equal,clamp_equal = 0.,True,True
    for t in range(normal.shape[-1]):
        z = to_modal(state,q) if name=='candidate' else state
        above = np.abs(z)>=threshold
        ref = np.abs(normal[...,t])>=threshold
        eligible_equal &= np.array_equal(above[:,1:] & above[:,0:1],ref[:,1:] & ref[:,0:1])
        delta = state-physical[...,t,:] if name=='candidate' else from_modal(z-normal[...,t],q)
        if not np.isfinite(delta).all():
            return dict(valid=False,state_max=None,eligible_equal=False,clamp_equal=False)
        error = max(error,float(np.max(np.abs(delta))))
        if t == noise.shape[-1]:
            break
        if name=='candidate':
            x,h = np.moveaxis(state,-1,0)
            state = np.stack((np.tanh(g*x-b*h+drive[:,t,None]),(1-a)*h+a*x),axis=-1)
        elif name=='original':
            r,rho,omega,u = wide_original
            phi = np.angle(state)+omega
            state = (r+rho*(np.abs(state)-r))*(np.cos(phi)+1j*np.sin(phi))+drive[:,t,None]*u
        else:
            state,clip,floor = matched_step(state,noise[:,t,None].astype(np.longdouble),wide_original,wide_coeff,cfg['response_fit'])
            clamp_equal &= masks is not None and np.array_equal(np.stack((clip,floor)),masks[...,t])
    return dict(valid=bool(eligible_equal and clamp_equal and error<=cfg['precision']['state_absolute_tolerance']),
                state_max=error,eligible_equal=bool(eligible_equal),clamp_equal=bool(clamp_equal))


def natural_validation(cfg, anchor, params, original, scale, coeff, out):
    settings = cfg['natural_validation']
    n,burn,samples = (settings[k] for k in ('runs','burn','samples'))
    box = settings['initial_box']
    starts = np.stack([rng(cfg,0,i,stream=0).uniform(-box,box,2) for i in range(n)])
    modal = to_modal(starts,anchor.q)
    noise = np.stack([rng(cfg,0,i).standard_normal(burn+samples) for i in range(n)])
    unique = unique_drives(noise)
    lo,hi = original[0]*np.asarray(settings['radius_band_relative'])
    models, archive = {},{}
    for name in MODELS:
        path,_,counts,_ = system_path(name,starts if name=='candidate' else modal,noise,cfg,anchor,params,
                                      original,scale,coeff,burn=burn)
        radii = np.abs(path[:,1:])
        finite = radii.shape==(n,samples) and bool(np.isfinite(radii).all())
        energy = (radii**2).mean(axis=1) if finite else None
        band = ((radii>=lo)&(radii<=hi)).mean(axis=1) if finite else None
        rms = float(np.sqrt(energy.mean())) if energy is not None else None
        target = rms if name=='candidate' else models['candidate']['rms']
        err = abs(rms/target-1) if rms is not None and target else None
        clamp = float(counts[2].max()/samples) if counts is not None else 0.
        fraction = float(band.mean()) if band is not None else None
        valid = (unique and err is not None and err<=settings['relative_rms_error_maximum']
                 and fraction is not None and fraction>=settings['minimum_band_fraction']
                 and clamp<=cfg['response_fit']['maximum_clamp_fraction_per_run'])
        models[name] = dict(rms=rms,relative_rms_error=err,band_fraction=fraction,max_clamp_fraction=clamp,
                            finite=bool(finite),valid=bool(valid))
        if finite:
            archive[f'{name}_mean_square'] = energy
            archive[f'{name}_band_fraction'] = band
        if counts is not None:
            archive[f'{name}_clamp_counts'] = counts
    np.savez_compressed(out/'natural-validation.npz',starts=starts,innovations=noise,**archive)
    return dict(unique=unique,models=models)


def metrics(z, radius, floor, kick):
    r = np.abs(z)
    d = np.angle(np.exp(1j*(np.angle(z[:,:,1:])-np.angle(z[:,:,0:1]))))
    signed = d*np.array([-1,1])[None,None,:,None]
    return dict(alignment=np.sin(signed)/np.sin(kick),circular=1-np.cos(d),reversals=signed<0,
                eligibility=(r[:,:,1:]>=floor)&(r[:,:,0:1]>=floor),amplitude=np.abs(r[:,:,1:]-r[:,:,0:1])/radius)


def summarize(data, dims):
    mask = data['eligibility']
    def clean(v):
        if np.ndim(v)==0:
            return float(v) if np.isfinite(v) else None
        return [float(x) if np.isfinite(x) else None for x in v]
    return dict(**{k:clean(masked_mean(data[k],mask,dims)) for k in ('alignment','circular','reversals')},
                eligibility=clean(mask.mean(axis=dims)),amplitude=clean(data['amplitude'].mean(axis=dims)))


def challenges(cfg, anchor, params, original, scale, coeff, out):
    c = cfg['challenge']
    b,p,t = (c[k] for k in ('blocks','phases','steps'))
    angle = c['kick_rad']
    phi = np.arange(p)*(2*np.pi/p)
    direction = np.exp(1j*(phi[:,None]+np.array([0,-angle,angle])))
    cand = from_modal(anchor.ref.radius_at(phi)[:,None]*direction,anchor.q)
    circles = original[0]*direction
    innovations = np.stack([rng(cfg,1,i,j).standard_normal(t) for i in range(b) for j in range(p)]).reshape(b,p,t)
    unique = unique_drives(innovations)
    windows = [c['benchmark_inclusive'],c['primary_inclusive'],*c['descriptive_inclusive']]
    records, payload, curves, archive = {},{}, {},{}
    descriptive = [dict(first=first,last=last,models={}) for first,last in sorted(windows)]
    by_window = {(row['first'],row['last']):row for row in descriptive}
    for name in MODELS:
        start = cand if name=='candidate' else circles
        path,physical,counts,masks = system_path(name,start,innovations[:,:,None,:],cfg,anchor,params,original,scale,coeff)
        expected = to_modal(start,anchor.q) if name=='candidate' else circles
        finite = path.shape==(b,p,3,t+1) and bool(np.isfinite(path).all())
        initial = np.array_equal(path[...,0],np.broadcast_to(expected,(b,p,3)))
        tol = cfg['precision']['kick_tolerance']
        kick = bool(initial and np.max(np.abs(np.abs(expected[:,1:])-np.abs(expected[:,0:1])))<=tol
                    and np.max(np.abs(np.angle(expected[:,1:]/expected[:,0:1])-[-angle,angle]))<=tol)
        zero,_,_,_ = system_path(name,start[:,[0,0]],innovations[:1,:,None,:],cfg,anchor,params,original,scale,coeff)
        zero_kick = bool(np.array_equal(zero[:,:,0],zero[:,:,1]) and np.isfinite(zero).all() and
                         np.allclose(zero[:,:,0],path[:1,:,0],rtol=0,atol=tol))
        precision = (audit(name,start,innovations[0],path[0],None if physical is None else physical[0],masks,
                           anchor,cfg,params,original,scale,coeff) if finite else dict(valid=False,state_max=None,eligible_equal=None,clamp_equal=None))
        del physical
        max_clamp = float(counts[2].sum(axis=(1,2)).max()/(3*p*t)) if counts is not None else 0.
        valid = unique and finite and kick and zero_kick and precision['valid'] and max_clamp<=cfg['response_fit']['maximum_clamp_fraction_per_run']
        records[name] = dict(finite=bool(finite),kick=kick,zero_kick=zero_kick,precision=precision,max_clamp_fraction=max_clamp,valid=bool(valid))
        if counts is not None:
            archive[f'{name}_clamp_counts'] = counts
        if not finite:
            for row in descriptive:
                row['models'][name] = dict.fromkeys(('alignment','circular','reversals','eligibility','amplitude'))
            continue
        data = metrics(path,original[0],c['minimum_phase_radius_relative']*original[0],angle)
        del path
        curves[name] = summarize(data,(0,1,2))
        for i,(first,last) in enumerate(windows):
            row = by_window[first,last]
            region = {k:v[...,first:last+1] for k,v in data.items()}
            row['models'][name] = summarize(region,(0,1,2,3))
            if i<2:
                mask = region['eligibility']
                payload[i,name] = (region['alignment'].copy(),mask.copy(),region['amplitude'].mean(axis=(1,2,3)))
        del data
        region = {}
    np.savez_compressed(out/'challenge-inputs.npz',candidate_starts=cand,circle_starts=circles,mode=anchor.q,
                        innovations=innovations,**archive)
    return dict(models=records,unique=unique,curves=curves), payload, descriptive


def infer(cfg, challenge, natural, response, payload, out):
    c,h = cfg['challenge'],cfg['inference']
    n = c['blocks']
    indices = rng(cfg,2,stream=0).integers(n,size=(h['bootstrap_resamples'],n))
    q = h['family_alpha']/(2*h['interval_count'])
    archive = {}
    def interval(tag,values):
        if values is None:
            return None
        archive[tag] = values
        if values.shape!=(n,) or not np.isfinite(values).all():
            return None
        a,b = np.quantile(values[indices].mean(axis=1),[q,1-q],method='linear')
        return dict(mean=float(values.mean()),lower=float(a),upper=float(b))
    axes = (1,2,3)
    reports = {}
    for i,label in enumerate(('benchmark','primary')):
        first,last = c[f'{label}_inclusive']
        rows = {k:payload.get((i,k)) for k in MODELS}
        base = rows['candidate']
        cm = None if base is None else base[1].mean(axis=axes)
        if cm is not None:
            archive[f'{label}_candidate_eligible'] = cm
        min_c = None if cm is None else float(cm.min())
        cand = interval(f'{label}_candidate_alignment',None if base is None else masked_mean(base[0],base[1],axes))
        amp = {k:interval(f'{label}_{k}_amplitude',None if row is None else row[2]) for k,row in rows.items()}
        contrasts = {}
        for k in MODELS[1:]:
            reasons = []
            for name in ('candidate',k):
                if not natural['models'][name]['valid']:
                    reasons.append(f'{name}: driven amplitude/support or natural clamp gate failed')
                model = challenge['models'][name]
                for check in ('finite','kick','zero_kick'):
                    if not model[check]:
                        reasons.append(f'{name}: {check} check failed')
                if not model['precision']['valid']:
                    reasons.append(f'{name}: precision audit failed')
                if model['max_clamp_fraction']>cfg['response_fit']['maximum_clamp_fraction_per_run']:
                    reasons.append(f'{name}: challenge clamp gate failed')
                bound = amp[name]
                if bound is None or bound['upper']>=c['maximum_amplitude_error_upper_bound']:
                    reasons.append(f'{name}: amplitude-error interval failed')
            if not challenge['unique']:
                reasons.append('challenge innovations invalid or duplicated')
            if k=='matched' and not response['valid']:
                reasons.append('held-out local response/probe gate failed')
            if k=='original':
                floor = cfg['response_fit']['minimum_probe_arrival_radius_relative']
                arrivals = (response['target']['minimum_arrival_radius'],
                            response['per_model']['original']['minimum_arrival_radius'])
                if any(r is None or r<floor for r in arrivals):
                    reasons.append('candidate or original probe arrival radius failed')
            if cand is None or min_c is None or min_c<c['minimum_eligible_fraction_each_block']:
                reasons.append('candidate-only phase eligibility or score failed')
            joint_min, contrast = None,None
            ctrl = rows[k]
            if base is not None and ctrl is not None:
                mask = base[1]&ctrl[1]
                joint = mask.mean(axis=axes)
                archive[f'{label}_{k}_joint_eligible'] = joint
                joint_min = float(joint.min())
                contrast = interval(f'{label}_{k}_contrast',masked_mean(base[0]-ctrl[0],mask,axes))
            if joint_min is None or joint_min<c['minimum_eligible_fraction_each_block'] or contrast is None:
                reasons.append('joint phase eligibility or score failed')
            contrasts[k] = dict(interval=contrast,decision=decision(contrast,reasons,h),min_joint_eligible=joint_min,
                                valid=not reasons,reasons=reasons)
        reports[label] = dict(first=first,last=last,candidate=cand,amplitude=amp,contrasts=contrasts,min_candidate_eligible=min_c)
    np.savez_compressed(out/'block-scores.npz',**archive)
    return reports


def run(config,out):
    cfg = json.loads(config.read_text())
    protocol = config.with_name('protocol.md')
    if out.exists() and any(out.iterdir()):
        raise ValueError('output directory is not empty')
    old = config.parent/cfg['original_circle']['summary']
    if digest(old)!=cfg['original_circle']['sha256']:
        raise ValueError('archived 1H summary fingerprint mismatch')
    archived = json.loads(old.read_text())
    param = archived['circle']
    original = (param['radius'],param['rho'],param['rotation'],complex(*archived['deterministic']['modal_input']))
    params = {k:cfg['candidate'][k] for k in ('g','b','alpha')}
    ref = config.parent/cfg['reference']['directory']
    anchor_cfg = dict(model=dict(params,candidate_g=params['g']),
                      reference=dict(cfg['reference'],phase_count=cfg['challenge']['phases']),perturbation={'radial_fraction':0.})
    anchor = Anchor(ref,anchor_cfg)
    if abs(anchor.mean_radius-original[0])>cfg['precision']['kick_tolerance']:
        raise ValueError('archived circle radius differs from the reference mean')
    out.mkdir(parents=True,exist_ok=True)
    (out/'config.json').write_bytes(config.read_bytes())
    (out/'protocol.md').write_bytes(protocol.read_bytes())
    coeff,response,arrays = fit_response(cfg,anchor,params,original,scale=param['input_multiplier'])
    np.savez_compressed(out/'response-probes.npz',**arrays)
    natural = natural_validation(cfg,anchor,params,original,param['input_multiplier'],coeff,out)
    challenge,payload,descriptive = challenges(cfg,anchor,params,original,param['input_multiplier'],coeff,out)
    windows = infer(cfg,challenge,natural,response,payload,out)
    summary = dict(response=response,natural=natural,challenge=challenge,windows=windows,descriptive=descriptive,
                   coefficients=dict(zip(('twist','angular','radial'),[a.tolist() for a in coeff],strict=True)),
                   original_circle=param,modal_input=archived['deterministic']['modal_input'],
                   reference=dict(valid=True,modal_gap=float(anchor.ref.max_gap),mean_radius=anchor.mean_radius))
    (out/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    publish(out,cfg,summary)
    package = Path(__file__).parent
    files = ('noise_response','noise_response_fit','noise_response_report','discrimination_core','geometry_math',
             'geometry_metrics','phase_retention','oscillator_comparison')
    manifest = dict(seed=cfg['seed'],python=platform.python_version(),numpy=np.__version__,platform=platform.platform(),
                    longdouble_mantissa_bits=np.finfo(np.longdouble).nmant+1,solver='numpy.linalg.lstsq(rcond=None)',
                    sources={f'{k}.py':digest(package/f'{k}.py') for k in files},
                    reference=cfg['reference']['sha256'],original_summary=digest(old),
                    artifacts={f.name:digest(f) for f in sorted(out.iterdir()) if f.is_file()})
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    a = parser.parse_args()
    result = run(a.config,a.out)
    for window, row in result['windows'].items():
        for label,contrast in row['contrasts'].items():
            print(f"{window} {label}: {contrast['decision']}")


if __name__=='__main__':
    main()
