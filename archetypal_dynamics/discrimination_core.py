"""Numerics and paired decisions for the frozen Milestone 1F design."""
import hashlib
import json

import numpy as np

from .geometry_math import from_modal, modal_basis, to_modal
from .geometry_metrics import RadialReference


ENDPOINTS = ('inward', 'outward', 'asymmetry')
MATCHED = ('stable_gain_matched', 'resonator_matched')


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def rng(cfg, cohort, replicate=0, index=0, stream=1):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(
        [cfg['seed'], cohort, replicate, index, stream])))


def unique_drives(innovations):
    rows = innovations.reshape(-1, innovations.shape[-1])
    return bool(np.isfinite(rows).all() and np.unique(rows, axis=0).shape[0] == len(rows))


def evolve(starts, forcing, params, *, linear=False, burn=0):
    """Batched old-state update; record states starting at time `burn`."""
    initial = np.asarray(starts, dtype=np.float64)
    forcing = np.asarray(forcing, dtype=np.float64)
    shape = np.broadcast_shapes(initial.shape[:-1], forcing.shape[:-1])
    steps = forcing.shape[-1]
    if initial.shape[-1] != 2 or not 0 <= burn <= steps:
        raise ValueError('invalid start or burn')
    g, b, alpha = (params[k] for k in ('g', 'b', 'alpha'))
    state = np.broadcast_to(initial, (*shape, 2))
    x, h = state[..., 0], state[..., 1]
    out = np.empty((*shape, steps-burn+1, 2))
    if burn == 0:
        out[..., 0, :] = state
    for t in range(steps):
        u = g*x - b*h + forcing[..., t]
        x, h = (u if linear else np.tanh(u)), (1-alpha)*h + alpha*x
        if t+1 >= burn:
            out[..., t+1-burn, 0] = x
            out[..., t+1-burn, 1] = h
    return out


class Anchor:
    def __init__(self, directory, cfg):
        c = cfg['reference']
        for name, expected in c['sha256'].items():
            if digest(directory/name) != expected:
                raise ValueError(f'1D fingerprint mismatch: {name}')
        archived = json.loads((directory/'config.json').read_text())
        n, k = archived['candidate_burn'], archived['candidate_block']
        with np.load(directory/'candidate.npz') as data:
            states = data['paths'][c['path_index'], n+1:n+k+1]
        model = cfg['model']
        if any(archived[key] != model[key] for key in ('candidate_g', 'b', 'alpha')):
            raise ValueError('1D parameters differ from the candidate')
        if states.shape != (k, 2) or not np.isfinite(states).all():
            raise ValueError('incomplete or nonfinite 1D reference')
        self.q = modal_basis(model['candidate_g'], model)
        z = to_modal(states, self.q)
        self.ref = RadialReference(z)
        if np.any(np.abs(z) <= 0) or self.ref.max_gap > c['max_modal_gap_rad']:
            raise ValueError('1D reference has nonpositive radii or insufficient angular coverage')
        phase = np.arange(c['phase_count'])*(2*np.pi/c['phase_count'])
        radii = self.ref.radius_at(phase)
        self.mean_radius = float(radii.mean())
        delta = cfg['perturbation']['radial_fraction']
        self.starts = from_modal((radii*np.exp(1j*phase))[:, None]*np.array([1, 1-delta, 1+delta]), self.q)

    def amplitude(self, z):
        return np.abs(z)/self.ref.radius_at(np.angle(z))


def challenge_drives(cfg, cohort, blocks):
    phases = cfg['reference']['phase_count']
    steps = cfg['perturbation']['steps']
    return np.stack([rng(cfg, cohort, b, p).standard_normal(steps)
                     for b in range(blocks) for p in range(phases)]).reshape(blocks, phases, steps)


def recovery(amplitude, delta):
    shadow, inward, outward = np.moveaxis(amplitude, -2, 0)
    i = 1-(shadow-inward)/delta
    o = 1-(outward-shadow)/delta
    return np.stack((i, o, o-i), axis=-1)


def challenge(anchor, innovation, params, sigma, cfg, *, linear=False):
    p = cfg['perturbation']
    states = evolve(anchor.starts, (sigma*innovation)[:, :, None, :], params, linear=linear)
    expected = (*innovation.shape[:2], 3, p['steps']+1, 2)
    if states.shape != expected or not np.array_equal(states[..., 0, :], np.broadcast_to(anchor.starts, states.shape[:-2]+(2,))):
        raise ValueError('challenge state horizon or anchor mismatch')
    if not np.isfinite(states).all():
        raise ValueError('nonfinite challenge states')
    z = to_modal(states, anchor.q)
    amplitude = anchor.amplitude(z)
    rad = np.abs(z)
    scores = recovery(amplitude, p['radial_fraction'])
    if not (np.isfinite(rad).all() and np.isfinite(scores).all()):
        raise ValueError('nonfinite challenge radii or scores')
    lo, hi = cfg['calibration']['support_ratio_band']
    first, last = p['primary_window_inclusive']
    region = amplitude[:, :, 0, first:last+1]
    curves = dict(zip(ENDPOINTS, scores.mean(axis=(0, 1)).T.tolist(), strict=True))
    floor = cfg['secondary']['phase_radius_floor_relative']*anchor.mean_radius
    for i, name in enumerate(('shadow', 'inward', 'outward')):
        curves[f'{name}_radius'] = rad[:, :, i].mean(axis=(0, 1)).tolist()
        if i == 0:
            continue
        valid = (rad[:, :, 0] >= floor) & (rad[:, :, i] >= floor)
        diff = 1 - np.cos(np.angle(z[:, :, i])-np.angle(z[:, :, 0]))
        totals = valid.sum(axis=(0, 1))
        curves[f'phase_{name}'] = [float(s/n) if n else None
                                   for s,n in zip(np.where(valid,diff,0.).sum(axis=(0,1)),totals,strict=True)]
        curves[f'phase_valid_{name}'] = valid.mean(axis=(0,1)).tolist()
    windows = []
    for a,b in [p['primary_window_inclusive'], *p['secondary_windows_inclusive']]:
        means = scores[:, :, a:b+1].mean(axis=(0,1,2)).tolist()
        windows.append(dict(first=a, last=b, **dict(zip(ENDPOINTS, means, strict=True))))
    return states, dict(windows=windows, shadow_band_fraction=float(((region>=lo)&(region<=hi)).mean()),
                        curves=curves), scores[:, :, first:last+1, :].mean(axis=(1,2))


def precision_check(anchor, states, forcing, params, cfg, *, linear=False):
    c = cfg['precision']
    if c['require_wider_longdouble'] and np.finfo(np.longdouble).nmant <= np.finfo(np.float64).nmant:
        return dict(valid=False, state_max=None, score_max=None, reason='longdouble has no wider mantissa')
    values = tuple(np.longdouble(params[k] if linear and k != 'alpha' else str(params[k]))
                   for k in ('g','b','alpha'))
    g, b, alpha = values
    wide = np.empty(states.shape, dtype=np.longdouble)
    wide[...,0,:] = states[...,0,:]
    for t, drive in enumerate(forcing.T):
        x,h = np.moveaxis(wide[...,t,:],-1,0)
        u = g*x-b*h+drive[:,None].astype(np.longdouble)
        wide[...,t+1,0] = u if linear else np.tanh(u)
        wide[...,t+1,1] = (1-alpha)*h+alpha*x
    if not np.isfinite(wide).all():
        return dict(valid=False, state_max=None, score_max=None, reason='nonfinite extended precision')
    state_max = float(np.max(np.abs(wide-states)))
    first,last = cfg['perturbation']['primary_window_inclusive']
    delta = cfg['perturbation']['radial_fraction']
    def scores(path):
        z = to_modal(path[...,first:last+1,:], anchor.q)
        return recovery(anchor.amplitude(z), delta)
    score_max = float(np.max(np.abs(scores(wide)-scores(states))))
    valid = bool(state_max <= c['absolute_state_tolerance'] and score_max <= c['absolute_score_tolerance'])
    return dict(valid=valid,state_max=state_max,score_max=score_max,
                reason=None if valid else 'state or score exceeds precision tolerance')


def infer(cfg, blocks, valid, global_valid):
    """Apply the eight-interval family, preserving estimates for invalid contrasts."""
    c = cfg['inference']
    n = cfg['perturbation']['replicates']
    indices = rng(cfg,4,stream=0).integers(n,size=(c['bootstrap_resamples'],n))
    lower = c['family_alpha']/(2*8)

    def interval(values):
        if values is None:
            return None
        if values.shape != (n,) or not np.isfinite(values).all():
            raise ValueError('incomplete or nonfinite block summary')
        bounds = np.quantile(values[indices].mean(axis=1),[lower,1-lower],method='linear')
        return dict(mean=float(values.mean()),lower=float(bounds[0]),upper=float(bounds[1]))

    candidate = blocks.get('candidate')
    estimates = {key:interval(None if candidate is None else candidate[:,i]) for i,key in enumerate(ENDPOINTS[:2])}
    contrasts = {}
    for label in MATCHED:
        control = blocks.get(label)
        paired = None if candidate is None or control is None else candidate-control
        contrasts[label] = {key:interval(None if paired is None else paired[:,i]) for i,key in enumerate(ENDPOINTS)}
    candidate_recovery = bool(global_valid and all(v is not None and v['lower'] > c['candidate_min_recovery']
                                                  for v in estimates.values()))
    equivalent = []
    advantage = {}
    for label, rec in contrasts.items():
        eligible = global_valid and valid.get(label,False) and all(v is not None for v in rec.values())
        advantage[label] = bool(eligible and rec['asymmetry']['lower'] > c['asymmetry_advantage_margin']
                               and all(rec[k]['lower'] > -c['component_noninferiority_margin'] for k in ENDPOINTS[:2]))
        m = c['equivalence_margin']
        if eligible and all(-m < v['lower'] <= v['upper'] < m for v in rec.values()):
            equivalent.append(label)
    if candidate_recovery and all(advantage.values()):
        decision = 'distinctive restoration supported'
    elif equivalent:
        decision = 'measured response equivalent to a simpler control' if candidate_recovery else 'equivalence of directional response only'
    elif not global_valid or not all(valid.get(k,False) for k in MATCHED):
        decision = 'inconclusive due to validity'
    else:
        decision = 'unresolved'
    return dict(decision=decision,candidate_recovery=candidate_recovery,equivalent_controls=equivalent,
                contrasts=contrasts,candidate=estimates,advantage=advantage,interval_quantiles=[lower,1-lower])
