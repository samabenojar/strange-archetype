"""Reproduce post-primary geometry and circle sensitivity diagnostics for 001L."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from . import decisive_rematch
from .circle_factorial import arm_steps, precision_gate
from .decisive_rematch import (
    AXES, BATCH, MODELS, WINDOWS, block_metrics, diagnostics, innovations, interval,
    load_models, verify_primary, write_json,
)
from .discrimination_core import digest
from .noise_response import metrics
from .phase_rematch import _circle_path
from .phase_retention import masked_mean


CIRCLE_CONTRASTS = {
    'noise_twist_off': ('noise_only', 'original'),
    'noise_twist_on': ('full_revised', 'twist_only'),
}
ARM_LABELS = ('original', 'noise_only', 'twist_only', 'full_revised')
CONTRASTS = {
    **CIRCLE_CONTRASTS,
    **{f'candidate_minus_{arm}': ('candidate', arm) for arm in ARM_LABELS},
    'interaction': ARM_LABELS,
}


def relative_frequency(path, floor):
    """Signed kick-minus-shadow advance and zero crossings for each kick direction."""
    eligible = (np.abs(path[:, :, 1:]) >= floor) & (np.abs(path[:, :, :1]) >= floor)
    consecutive = eligible[..., 1:] & eligible[..., :-1]
    offsets = np.angle(path[:, :, 1:] / path[:, :, :1])
    changes = np.diff(offsets, axis=-1)
    advance = np.angle(np.exp(1j * changes))
    crosses_zero = ((offsets[..., 1:] < 0) != (offsets[..., :-1] < 0)) & (np.abs(changes) < np.pi)
    oriented = advance * np.array([-1, 1])[None, None, :, None]
    axes = (1, 3)
    return dict(relative_advance=masked_mean(oriented, consecutive, axes),
                zero_crossing=masked_mean(crosses_zero, consecutive, axes))


def sensitivity(models, xi):
    starts = models.starts()
    candidate_start, circle_start = starts['candidate'], starts['revised']
    steps = arm_steps(models.cfg, models.original, models.scale, models.coeff, models.settings)
    first, last = WINDOWS[-1]
    tolerance = models.cfg['precision']['state_absolute_tolerance']
    block_scores, gates = {}, {}
    for begin in range(0, len(xi), BATCH):
        draw = xi[begin:begin + BATCH]
        drives = draw[:, :, None, :]
        path, _ = models.candidate_path(candidate_start, drives)
        rows = {}
        late = {'candidate': metrics(path[..., first:last + 1], models.radius, models.floor, models.angle)}
        relative = relative_frequency(path[..., first - 1:last + 1], models.floor)
        rows.update({f'candidate_{k}': v for k, v in relative.items()})
        del path
        for name, step in steps.items():
            batched = np.broadcast_to(circle_start, (len(draw), *circle_start.shape))
            path = _circle_path(step, batched, drives, 0)
            if not begin:
                audit = precision_gate(step, circle_start, draw[0], path[0], models.anchor.q,
                                       models.floor, tolerance)
                gates[name] = dict(first_block_precision=audit, finite_positive=True)
            gates[name]['finite_positive'] &= bool(np.isfinite(path).all() and (np.abs(path) > 0).all())
            late[name] = metrics(path[..., first:last + 1], models.radius, models.floor, models.angle)
            if name == 'full_revised':
                relative = relative_frequency(path[..., first - 1:last + 1], models.floor)
                rows.update({f'revised_{k}': v for k, v in relative.items()})
            del path
        for name in ARM_LABELS:
            rows[f'{name}_amplitude'] = late[name]['amplitude'].mean(axis=AXES)
            rows[f'{name}_alignment'] = masked_mean(late[name]['alignment'], late[name]['eligibility'], AXES)
        for label, arms in CONTRASTS.items():
            eligible = np.logical_and.reduce([late[name]['eligibility'] for name in arms])
            alignment = [late[name]['alignment'] for name in arms]
            if label == 'interaction':
                difference = (alignment[3] - alignment[2]) - (alignment[1] - alignment[0])
            else:
                difference = alignment[0] - alignment[1]
            rows[label] = masked_mean(difference, eligible, AXES)
            rows[f'{label}_eligibility'] = eligible.mean(axis=AXES)
        for name, row in rows.items():
            block_scores.setdefault(name, []).append(row)
    return {key: np.concatenate(parts) for key, parts in block_scores.items()}, gates


def unforced_geometry(models):
    starts = models.starts()
    c = models.cfg['challenge']
    zero = np.zeros((1, c['phases'], 1, c['steps']))
    geometry = {}
    for name in MODELS:
        path, _ = models.path(name, starts[name], zero)
        data = diagnostics(path, models)
        geometry[name] = {}
        for first, last in WINDOWS:
            window = {k: float(v[0]) for k, v in block_metrics(data, first, last).items()}
            relative = relative_frequency(path[..., first - 1:last + 1], models.floor)
            window.update({k: v[0].tolist() for k, v in relative.items()})
            geometry[name][f'{first}_{last}'] = window
    return geometry


def plot_curves(curves_path, out):
    panels = (
        ('alignment', 'Signed phase alignment'),
        ('circular', 'Unsigned phase separation'),
        ('reversals', 'Eligible samples reversed (%)'),
    )
    labels = ('Candidate oscillator', 'Revised circle')
    colors = ('#23578b', '#a54c21')
    with np.load(curves_path) as curves:
        t = curves['step']
        fig, axes = plt.subplots(3, 1, figsize=(8.6, 7.2), sharex=True, layout='constrained')
        for ax, (key, label) in zip(axes, panels, strict=True):
            ax.axvspan(769, 1024, color='#bbc9cb', alpha=.36, lw=0)
            ax.axvspan(65, 128, color='#dde4e8', alpha=.40, lw=0)
            for name, title, color in zip(MODELS, labels, colors, strict=True):
                values = curves[f'{name}_{key}']
                ax.plot(t, values * (100 if key == 'reversals' else 1), label=title, color=color, lw=1.4)
            ax.set_ylabel(label)
            ax.grid(axis='y', alpha=.22)
            ax.spines[['top', 'right']].set_visible(False)
        axes[0].legend(frameon=False, loc='upper right')
        axes[-1].set(xlabel='Steps after kick', xlim=(0, 1024))
        fig.savefig(out / 'phase-diagnostics.png', dpi=170)
        plt.close(fig)


def run(protocol, primary_out, out):
    primary = verify_primary(primary_out)
    models = load_models(protocol)
    manifest = json.loads((primary_out / 'manifest.json').read_text())
    spec = models.cfg['challenge']
    if (manifest['source'] != digest(Path(decisive_rematch.__file__))
            or (primary['phases'], primary['steps']) != (spec['phases'], spec['steps'])):
        raise ValueError('primary runner or challenge dimensions differ from archived provenance')
    out.mkdir()
    xi = innovations(models)
    if sha256(xi.tobytes()).hexdigest() != primary['innovations_sha256']:
        raise ValueError('exploratory replay inputs differ from the confirmed run')
    sensitivity_scores, gates = sensitivity(models, xi)
    with np.load(primary_out / 'block-scores.npz') as blocks:
        if not np.array_equal(sensitivity_scores['candidate_minus_full_revised'],
                              blocks['769_1024_paired_alignment']):
            raise ValueError('full revised replay failed to reproduce primary block scores')
        windows = {}
        for first, last in WINDOWS:
            prefix = f'{first}_{last}'
            rows = {k.removeprefix(f'{prefix}_'): v for k, v in blocks.items() if k.startswith(f'{prefix}_')}
            windows[prefix] = dict(means={k: float(v.mean()) for k, v in rows.items()},
                                   nominal_intervals={k: interval(rows[k], .025) for k in
                                                      ('paired_alignment', 'paired_circular', 'paired_reversals')})
    noise = {key: dict(interval=interval(sensitivity_scores[key], .025),
                       min_eligibility=float(sensitivity_scores[f'{key}_eligibility'].min()))
             for key in CONTRASTS}
    np.savez_compressed(out / 'noise-sensitivity-blocks.npz', block=np.arange(len(xi)), **sensitivity_scores)
    plot_curves(primary_out / 'curves.npz', out)
    relative = {name: {k: sensitivity_scores[f'{name}_{k}'].mean(axis=0).tolist()
                       for k in ('relative_advance', 'zero_crossing')} for name in MODELS}
    summary = dict(exploratory=True, forced_windows=windows, unforced_geometry=unforced_geometry(models),
                   late_relative_frequency=relative,
                   noise_sensitivity=noise, circle_arm_checks=gates, primary_replay_equal=True)
    write_json(out / 'diagnostics.json', summary)
    write_json(out / 'manifest.json', dict(protocol=digest(protocol), source=digest(Path(__file__)),
                                          primary_manifest=digest(primary_out / 'manifest.json'),
                                          artifacts={p.name: digest(p) for p in sorted(out.iterdir())}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--protocol', type=Path, required=True)
    parser.add_argument('--primary', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    run(args.protocol, args.primary, args.out)


if __name__ == '__main__':
    main()
