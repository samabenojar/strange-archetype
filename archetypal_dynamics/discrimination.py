"""Run the frozen 1F CLI in a fresh output directory."""
import argparse
import json
import platform
import sys
from importlib.metadata import version
from pathlib import Path

import numpy as np

from .confirmation_core import matched_resonator
from .discrimination_core import (
    Anchor, challenge, challenge_drives, digest, evolve, infer, precision_check, rng, unique_drives,
)
from .discrimination_report import publish
from .discrimination_sweep import run_sweep
from .geometry_math import to_modal
from .model import simulate


MODELS = ('candidate', 'stable_gain_original', 'resonator_original', 'stable_gain_matched', 'resonator_matched')


def origin_matrix(params):
    g,b,a = (params[k] for k in ('g','b','alpha'))
    return np.array([[g,-b],[a,1-a]])


def linear_unit_rms(params, q):
    """Stationary modal RMS for unit innovations in x and stable identity response."""
    a = origin_matrix(params)
    if not np.all(np.abs(np.linalg.eigvals(a)) < 1):
        raise ValueError('stationary covariance needs stable poles')
    covariance = np.linalg.solve(np.eye(4)-np.kron(a,a), [1,0,0,0]).reshape(2,2)
    projection = to_modal(np.eye(2),q)
    energy = np.real(projection @ covariance @ projection.conj())
    if not np.isfinite(energy) or energy <= 0:
        raise ValueError('invalid stationary modal RMS')
    return float(np.sqrt(energy))


def calibrate(cfg, anchor, params, out):
    c = cfg['calibration']
    sigma = cfg['perturbation']['candidate_sigma']
    n, burn, samples = (c[k] for k in ('replicates','burn','samples'))
    cut = n//2
    starts = np.stack([rng(cfg,0,i,stream=0).uniform(-c['initial_box'],c['initial_box'],2) for i in range(n)])
    innovation = np.stack([rng(cfg,0,i).standard_normal(burn+samples) for i in range(n)])
    drives_valid = unique_drives(innovation)
    lo, hi = c['support_ratio_band']
    labels, scales, energies, bands = [], [], [], []

    def measure(label, parameters, scale, *, linear=False, validation_only=False):
        if not np.isfinite(scale) or scale <= 0:
            return np.full(n,np.nan), np.full(n,np.nan)
        use = slice(cut,None) if validation_only else slice(None)
        states = evolve(starts[use],scale*innovation[use],parameters,linear=linear,burn=burn)
        energy, band = np.full(n,np.nan), np.full(n,np.nan)
        if states.shape == (len(starts[use]),samples+1,2) and np.isfinite(states).all():
            mode = to_modal(states[:,1:],anchor.q)
            amp = anchor.amplitude(mode)
            energy[use] = np.mean(np.abs(mode)**2,axis=1)
            band[use] = np.mean((amp>=lo)&(amp<=hi),axis=1)
        labels.append(label)
        scales.append(scale)
        energies.append(energy)
        bands.append(band)
        return energy,band

    def mean(entries):
        return float(np.mean(entries)) if len(entries) and np.isfinite(entries).all() else None

    def rms(entry):
        average = mean(entry)
        return float(np.sqrt(average)) if average is not None else None

    candidate = measure('candidate',params['candidate'],sigma)
    target_fit = rms(candidate[0][:cut])
    target_valid = rms(candidate[0][cut:])
    grid, fit_grid = {}, []
    for scale in c['stable_gain_sigma_grid']:
        energy,band = grid[scale] = measure('stable_gain_grid',params['stable_gain_matched'],scale)
        fit_rms = rms(energy[:cut])
        relative = abs(fit_rms/target_fit-1) if target_fit and fit_rms is not None else None
        fit_grid.append(dict(sigma=scale,fit_rms=fit_rms,relative_error=relative,
                             fit_band_fraction=mean(band[:cut])))
    eligible = [row for row in fit_grid if row['relative_error'] is not None]
    chosen = min(eligible,key=lambda r:(r['relative_error'],r['sigma']))['sigma'] if eligible else None
    unit = linear_unit_rms(params['resonator_matched'],anchor.q)
    linear_scale = target_fit/unit if target_fit else None
    measure('resonator_original',params['resonator_original'],sigma,linear=True)
    matched_linear = (measure('resonator_matched',params['resonator_matched'],linear_scale,linear=True,validation_only=True)
                      if linear_scale is not None else None)

    def record(values, scale, fit_override=None):
        energy,band = values if values is not None else (np.full(n,np.nan),np.full(n,np.nan))
        fit_rms = fit_override if fit_override is not None else rms(energy[:cut])
        validation = rms(energy[cut:])
        err = abs(validation/target_valid-1) if target_valid and validation is not None else None
        support = mean(band[cut:])
        reasons = []
        if not drives_valid:
            reasons.append('calibration innovations invalid or duplicated')
        if err is None or err > c['relative_rms_tolerance']:
            reasons.append('held-out RMS match missing or outside tolerance')
        if support is None or support < c['min_support_fraction']:
            reasons.append('held-out amplitude-band support missing or too small')
        return dict(sigma=scale,fit_rms=fit_rms,validation_rms=validation,validation_relative_error=err,
                    validation_band_fraction=support,valid=not reasons,reasons=reasons)

    np.savez_compressed(out/'calibration.npz',starts=starts,innovations=innovation,labels=labels,sigmas=scales,
                        modal_mean_square=energies,band_fraction=bands)
    return dict(candidate=record(candidate,sigma),fit_grid=fit_grid,drives_valid=drives_valid,
                resonator_unit_rms=unit,fit_count=cut,validation_count=n-cut,
                stable_gain_matched=record(grid.get(chosen),chosen),
                resonator_matched=record(matched_linear,linear_scale,fit_override=target_fit))


def zero_kick_check(anchor, params, forcing):
    """Independent single-trajectory API and batched zero-kick replay; not scored."""
    paired = np.broadcast_to(anchor.starts[0,0],(2,2))
    states = evolve(paired,forcing,params)
    independent = np.column_stack(simulate(*paired[0],forcing,**params))
    return bool(np.array_equal(states[0],states[1]) and np.allclose(states[0],independent,atol=1e-13,rtol=0))


def execute(cfg, reference, out):
    model = cfg['model']
    base = {k:model[k] for k in ('b','alpha')}
    summary = dict(reference=dict(valid=False,modal_gap=None,mean_radius=None),calibration={},models={},sweep=[],gates={})
    try:
        anchor = Anchor(reference,cfg)
    except (ValueError,OSError,KeyError,IndexError) as error:
        summary['reference']['reason'] = str(error)
        summary['inference'] = infer(cfg,{}, {},False)
        return summary
    summary['reference'] = dict(valid=True,modal_gap=float(anchor.ref.max_gap),mean_radius=anchor.mean_radius)
    candidate = dict(base,g=model['candidate_g'])
    baseline = dict(base,g=model['baseline_g'])
    resonator = matched_resonator(model)
    params = dict(zip(MODELS,(candidate,baseline,resonator,baseline,resonator),strict=True))
    eig = {k:np.linalg.eigvals(origin_matrix(params[k])) for k in ('candidate','stable_gain_original','resonator_original')}
    poles = {k:bool(np.all(np.abs(v)<1) and np.all(np.imag(v)!=0)) for k,v in eig.items() if k!='candidate'}
    summary['eigenvalues'] = {k:[[float(p.real),float(p.imag)] for p in v] for k,v in eig.items()}
    cal = summary['calibration'] = calibrate(cfg,anchor,params,out)
    p = cfg['perturbation']
    sigma = p['candidate_sigma']
    innovation = challenge_drives(cfg,1,p['replicates'])
    drives_valid = unique_drives(innovation)
    np.savez_compressed(out/'primary-inputs.npz',anchors=anchor.starts,mode=anchor.q,innovations=innovation)
    zero_ok = zero_kick_check(anchor,candidate,sigma*innovation[0,0])
    audit_index = cfg['precision']['audit_replicate']
    records, blocks = summary['models'], {}
    for k in MODELS:
        scale = cal[k]['sigma'] if k.endswith('_matched') else sigma
        linear = k.startswith('resonator')
        reasons = []
        if k.endswith('_matched') and not cal[k]['valid']:
            reasons.extend(cal[k]['reasons'])
        if k!='candidate' and not poles['resonator_original' if linear else 'stable_gain_original']:
            reasons.append('control does not have stable complex poles')
        row = records[k] = dict(sigma=scale,params=params[k],valid=False,reasons=reasons)
        if scale is None or not np.isfinite(scale) or scale <= 0:
            reasons.append('missing or invalid positive input scale')
            continue
        forcing = scale*innovation
        try:
            states,metrics,blocks[k] = challenge(anchor,innovation,params[k],scale,cfg,linear=linear)
            precision = precision_check(anchor,states[audit_index],forcing[audit_index],params[k],cfg,linear=linear)
        except ValueError as error:
            reasons.append(str(error))
            continue
        if not precision['valid']:
            reasons.append(precision['reason'])
        np.savez_compressed(out/f'primary-{k}.npz',states=states,forcing=forcing,block_scores=blocks[k])
        row.update(metrics,precision=precision,valid=not reasons)
    band = records['candidate'].get('shadow_band_fraction')
    band_ok = band is not None and band >= p['min_shadow_band_fraction']
    gates = summary['gates'] = dict(reference=True,calibration_unique_drives=cal['drives_valid'],
                                   candidate_calibration=cal['candidate']['valid'],primary_unique_drives=drives_valid,
                                   zero_kick=zero_ok,candidate_shadow_band=band_ok,
                                   candidate_precision=records['candidate'].get('precision',{}).get('valid',False),
                                   candidate_trajectory=records['candidate']['valid'])
    summary['inference'] = infer(cfg,blocks,{k:v['valid'] for k,v in records.items()},all(gates.values()))
    try:
        summary['sweep'] = run_sweep(cfg,anchor,out)
    except ValueError as error:
        summary['sweep_error'] = str(error)
    return summary


def run(config, out):
    config, out = Path(config), Path(out)
    raw = config.read_bytes()
    protocol = config.with_name('protocol.md').read_bytes()
    cfg = json.loads(raw)
    reference = (config.parent/cfg['reference']['directory_from_experiment']).resolve()
    if out.exists() and any(out.iterdir()):
        raise ValueError('output directory is not empty')
    out.mkdir(parents=True,exist_ok=True)
    (out/'config.json').write_bytes(raw)
    (out/'protocol.md').write_bytes(protocol)
    summary = execute(cfg,reference,out)
    (out/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    publish(out,cfg,summary)
    package = Path(__file__).parent
    names = ('discrimination','discrimination_core','discrimination_report','discrimination_sweep','confirmation_core',
             'geometry_math','geometry_metrics','model','presentation')
    manifest = dict(seed=cfg['seed'],scheme='PCG64 SeedSequence([seed,cohort,replicate,index,stream])',
                    python=platform.python_version(),platform=platform.platform(),numpy=np.__version__,
                    matplotlib=version('matplotlib'),longdouble_mantissa_bits=np.finfo(np.longdouble).nmant+1,
                    sources={f'{k}.py':digest(package/f'{k}.py') for k in names},
                    reference={name:digest(reference/name) for name in cfg['reference']['sha256'] if (reference/name).is_file()},
                    artifacts={p.name:digest(p) for p in sorted(out.iterdir()) if p.is_file()})
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args = parser.parse_args(argv)
    try:
        summary = run(args.config,args.out)
    except (OSError,ValueError,TypeError,KeyError) as error:
        print(f'001F: {error}',file=sys.stderr)
        return 2
    print(summary['inference']['decision'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
