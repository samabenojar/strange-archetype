"""Render Milestone 1E figures and report from saved results; never resimulate."""
import argparse
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from .environment import CONDITIONS, ENDPOINTS, digest
from .presentation import LOGO_SVG, _copy_logo_svg, _logo_pixels, _stamp_logo


FIGURES = {
    'impulse_paths': 'Deterministic reference and fixed phase-0 impulse trajectories',
    'impulse_distance': 'Distance to the reference after each phase-0 impulse',
    'phase_recovery': 'Recovery times across all disturbance magnitudes and phases',
    'noise_geometry': 'Candidate lagged state-space occupancy under each noise level',
    'noise_occupancy': 'Occupancy of the two geometric tubes across noise strengths',
    'independent_histories': 'Fixed independently driven examples and all-pair geometry statistics',
    'controls': 'Matched nominal controls: geometry and temporal effects of shuffling',
}


def save(fig, directory, name):
    fig.suptitle(FIGURES[name] + '\nMilestone 1E · numerical results')
    _stamp_logo(fig, _logo_pixels(), width=.09)
    fig.savefig(directory/f'{name}.png', dpi=135)
    plt.close(fig)


def draw_reference(ax, vertices, **style):
    ax.plot(*np.concatenate((vertices, vertices[:1])).T, **style)


def state_axes(ax):
    ax.set(xlabel='Response x', ylabel='Memory h', aspect='equal')


def plot_impulses(directory, cfg, summary, vertices):
    with np.load(directory/'impulses.npz') as f:
        paths, distance = f['paths'], f['distance']
    rows = summary['impulse']['rows']
    signs = cfg['impulses']
    phase0 = [i for i, r in enumerate(rows) if r['phase'] == 0]
    colors = plt.get_cmap('coolwarm')(np.linspace(.06, .94, len(signs)))
    fig, ax = plt.subplots(figsize=(8, 5.4), layout='constrained')
    for i, color in zip(phase0, colors, strict=True):
        ax.plot(*paths[i, :25].T, '.-', ms=3, lw=.9, color=color, label=f"e₀ = {rows[i]['impulse']:+g}")
    draw_reference(ax, vertices, color='black', linestyle='--', lw=1.4, label='1D reference polygon')
    state_axes(ax)
    ax.set_title('First 24 arrivals; filled dot denotes impulse arrival')
    ax.scatter(paths[phase0, 1, 0], paths[phase0, 1, 1], c=colors, edgecolors='black', s=25, zorder=4)
    ax.legend(loc='upper left', bbox_to_anchor=(1.02, 1), fontsize=8)
    save(fig, directory, 'impulse_paths')

    fig, ax = plt.subplots(figsize=(8, 5), layout='constrained')
    for i, color in zip(phase0, colors, strict=True):
        ax.plot(np.arange(1, distance.shape[1]), distance[i, 1:], color=color, label=f"{rows[i]['impulse']:+g}")
    ax.axhline(cfg['recovery_tolerance'], color='black', ls='--', lw=1, label='Recovery tolerance')
    ax.set(xscale='log', yscale='symlog', xlabel='Transitions after start (log scale)',
           ylabel='Euclidean distance to reference (x,h units)', title='Phase target 0 rad')
    ax.set_yscale('symlog', linthresh=cfg['recovery_tolerance']/10)
    ax.legend(title='Impulse e₀', ncols=2, fontsize=8)
    save(fig, directory, 'impulse_distance')

    grid = np.full((len(signs), cfg['phase_count']), np.nan)
    for r in rows:
        if r['valid'] and r['recovery'] is not None:
            grid[signs.index(r['impulse']), r['phase']] = r['recovery']
    fig, ax = plt.subplots(figsize=(10, 4.8), layout='constrained')
    im = ax.imshow(grid, aspect='auto', cmap='viridis')
    for j, phi in np.ndindex(grid.shape):
        if not np.isfinite(grid[j, phi]):
            ax.text(phi, j, '×', ha='center', va='center')
    ax.set_xticks(range(cfg['phase_count']), [f'{i/cfg["phase_count"]:.3g}' for i in range(cfg['phase_count'])], rotation=45)
    ax.set_yticks(range(len(signs)), [f'{v:+g}' for v in signs])
    ax.set(xlabel='Target modal phase (turns)', ylabel='Input impulse e₀', title='×: invalid or not durably recovered within horizon')
    fig.colorbar(im, ax=ax, label='Earliest durable recovery (steps)')
    save(fig, directory, 'phase_recovery')


def plot_noise(directory, cfg, cells, records, pairs, vertices):
    sigmas = [c['sigma'] for c in cells]
    candidate = np.array([[(r['tight_occupancy'], r['occupancy']) for r in records
                           if r['condition'] == 'candidate' and r['sigma'] == s and 'occupancy' in r] for s in sigmas], dtype=object)
    fig, axes = plt.subplots(1, len(cells), figsize=(13, 3.8), layout='constrained', sharex=True, sharey=True, squeeze=False)
    nominal_states = None
    mesh = None
    for cell, ax in zip(cells, axes[0], strict=True):
        with np.load(directory/f"noise-{cell['index']}.npz") as f:
            states = f['states'][0, :, :, cfg['burn']+1:]
        if cell['primary']:
            nominal_states = states[0]
        points = states.reshape(-1, 2)
        points = points[np.isfinite(points).all(axis=1)]
        hist, _, _ = np.histogram2d(*points.T, bins=60, range=[[-1,1], [-1,1]])
        if len(points):
            hist /= len(points)
        mesh = ax.imshow(hist.T, origin='lower', extent=(-1,1,-1,1), vmin=0, vmax=.02, cmap='magma', interpolation='nearest')
        draw_reference(ax, vertices, color='cyan', lw=.8)
        state_axes(ax)
        ax.set_title(f"σ = {cell['sigma']:g}")
    fig.colorbar(mesh, ax=axes[0], label='Fraction of arrivals per bin', shrink=.8, extend='max')
    save(fig, directory, 'noise_geometry')

    fig, ax = plt.subplots(figsize=(8, 4.8), layout='constrained')
    for i, key in enumerate(('tight_tube', 'primary_tube')):
        bands = np.array([np.quantile(np.asarray(v, dtype=float)[:, i], [.1,.5,.9]) if len(v) else [np.nan]*3 for v in candidate])
        line, = ax.plot(sigmas, bands[:, 1], 'o-', label=f"Distance ≤ {cfg[key]:g}")
        ax.fill_between(sigmas, bands[:, 0], bands[:, 2], alpha=.18, color=line.get_color())
    ax.axhline(cfg['min_tube_occupancy'], color='black', ls=':', label='Minimum fraction for B (strict)')
    ax.set(xlabel='Forcing scale σ', ylabel='Fraction of arrivals in tube', ylim=(-.02,1.03), title='Candidate member median and 10th–90th percentile range')
    ax.legend()
    save(fig, directory, 'noise_occupancy')

    fig, (ax, tv_ax) = plt.subplots(1, 2, figsize=(10, 4.8), layout='constrained')
    for m, series in enumerate(nominal_states):
        ax.plot(*series[:96].T, '.-', ms=2, alpha=.7, lw=.6, label=f'Member {m}')
    draw_reference(ax, vertices, color='black', ls='--', lw=1.2, label='1D reference')
    state_axes(ax)
    ax.set_title('Nominal σ=.5: pair 0, first 96 arrivals')
    ax.legend(fontsize=8)
    for i, sigma in enumerate(sigmas):
        sample = [p['tv'] for p in pairs if p['sigma'] == sigma and p['tv'] is not None]
        if sample:
            tv_ax.boxplot([sample], positions=[i], widths=.45, manage_ticks=False)
    tv_ax.axhline(cfg['history_tv_max'], color='black', ls='--', label='C cutoff (inclusive)')
    tv_ax.set_xticks(range(len(sigmas)), [f'{s:g}' for s in sigmas])
    tv_ax.set(xlabel='Forcing scale σ', ylabel='Pair total variation (24-bin histogram)', title='All independent pairs')
    tv_ax.legend(fontsize=8)
    save(fig, directory, 'independent_histories')

    fig, (ax, acf_ax) = plt.subplots(1, 2, figsize=(11, 4.8), layout='constrained')
    nominal = [r for r in records if r['sigma'] == cfg['nominal_sigma'] and 'occupancy' in r]
    for i, key in enumerate(CONDITIONS):
        group = [r for r in nominal if r['condition'] == key]
        if not group:
            continue
        ax.boxplot([[r['occupancy'] for r in group]], positions=[i], widths=.5, manage_ticks=False)
        real = np.array([[np.nan if a is None else a for a in r['acf']] for r in group])
        null = np.array([[np.nan if a is None else a for a in r['shuffled_acf']] for r in group])
        lags = np.arange(1, cfg['acf_horizon']+1)
        line, = acf_ax.plot(lags, np.median(real, axis=0), label=key)
        acf_ax.plot(lags, np.median(null, axis=0), ls=':', color=line.get_color())
    ax.set_xticks(range(len(CONDITIONS)), CONDITIONS, rotation=18)
    ax.set(ylabel='Primary tube occupancy', ylim=(-.02,1.02), title='Member distributions at σ=.5')
    acf_ax.axvline(cfg['temporal_lag'], color='black', alpha=.25, lw=1)
    acf_ax.set(xlabel='Lag (steps)', ylabel='Centered normalized x autocorrelation', title='Across-member median; dotted: shuffled states')
    acf_ax.legend(fontsize=8)
    save(fig, directory, 'controls')


def numeric(value, digits=4):
    return 'n/a' if value is None else f'{value:.{digits}g}'


def median(values):
    values = [v for v in values if v is not None]
    return numeric(float(np.median(values))) if values else 'n/a'


def report_text(cfg, summary, records, pairs):
    a, b, c, d = (summary['decisions'][k] for k in 'ABCD')
    table = ['# Milestone 1E: Environmental robustness and structural persistence', '',
             '| Question | Frozen decision |', '|---|---|', f'| A: finite impulse recovery | **{a}** |',
             f'| B: geometric robustness at σ=.5 | **{b}** |', f'| C: cross-history consistency at σ=.5 | **{c}** |',
             f'| D: specificity against all three controls at σ=.5 | **{d}** |', '',
             'The test is against a deterministic reference polygon in physical `(x,h)` coordinates. A noisy run can pass the aggregate test without following the same path; it does not make the reference invariant under forcing.', '']
    reference = summary['reference']
    table += ['## Quality gates', '', f"Reference gate: {'passed' if reference['valid'] else 'failed'}. "
              f"Modal gap {numeric(reference.get('modal_gap'))} rad; origin distance {numeric(reference.get('center_distance'))}; "
              f"maximum one-step defect {numeric(reference.get('map_defect'))}."]
    table.extend(f'- {reason}' for reason in reference['reasons'])
    if not summary['cells']:
        return '\n'.join(table + ['', 'No usable reference; no simulated outcomes were substituted. Defer higher-order tests.', ''])
    table += ['', f"Stable linear resonator spectral radius: {summary['linear_radius']:.8f} (parameters in `summary.json`).",
              '', '| σ | Seed check | Deterministic gate | Valid model cells | Precision difference |', '|---:|---|---|---|---:|']
    for cell in summary['cells']:
        audit = cell['precision']
        good = ', '.join(k for k,v in cell['condition_gates'].items() if v) or 'none'
        precision = 'not audited' if audit is None else f"{numeric(audit['max_distance_difference'])} ({'pass' if audit['valid'] else 'fail'})"
        table.append(f"| {cell['sigma']:g} | {'pass' if cell['drives_valid'] else 'fail'} | "
                     f"{'pass' if cell['deterministic_gate'] else 'fail'} | {good} | {precision} |")
    impulse = summary['impulse']
    table += ['', '## A: Environmental impulses', '',
              f"Durable recoveries: **{impulse['successes']}/{impulse['trials']}** fixed phase/magnitude trials. "
              f"Invalid trials: {sum(not r['valid'] for r in impulse['rows'])}. "
              f"Maximum final absolute wrapped phase difference: {numeric(max((abs(r['phase_end']) for r in impulse['rows'] if r['phase_end'] is not None), default=None))} rad. "
              'Geometric return does not require phase return.', '',
              '| Signed impulse | Durable returns / phases | Peak distance: median | Recovery steps: median, min–max |', '|---:|---:|---:|---:|']
    for i in cfg['impulses']:
        rows = [r for r in impulse['rows'] if r['impulse'] == i]
        times = [r['recovery'] for r in rows if r['valid'] and r['recovery'] is not None]
        times_text = f'{median(times)}, {min(times)}–{max(times)}' if times else 'n/a'
        table.append(f"| {i:+g} | {len(times)}/{len(rows)} | {median(r['peak'] for r in rows)} | {times_text} |")
    table += ['', '## B/C/D: Independent pair decisions', '',
              'Only σ=.5 is confirmatory. For the other noise strengths counts, intervals and tails are descriptive applications of the same rules. Intervals are 95% Wilson; tails use the exact one-sided binomial test. D requires all three contrasts.', '',
              '| σ | Endpoint | Successes / pairs | Wilson interval | Exact tail | Status |', '|---:|---|---:|---|---:|---|']
    for cell in summary['cells']:
        for k in ENDPOINTS:
            r = cell['decisions'][k]
            interval = 'n/a' if r['interval'] is None else f"[{r['interval'][0]:.3f}, {r['interval'][1]:.3f}]"
            status = r['status'] if cell['primary'] else f"{r['status']} (descriptive)"
            table.append(f"| {cell['sigma']:g} | {k} | {r['successes']}/{r['pairs']} ({r['usable']} usable) | {interval} | {numeric(r['tail'])} | {status} |")
    table += ['', '## Geometry and time-order summaries', '',
              'Entries are medians of member summaries, not pooled time-point inference. `d50` is median Euclidean curve distance; `amp50` is median physical norm. `R24` is lag-24 full-state recurrence, not the original cross-run statistic. Shuffling preserves the state cloud exactly and destroys time ordering; it does not preserve autocorrelation.', '',
              '| σ | Condition | d50 | Tube .05 | Tube .10 | amp50 | R24 | Shuffled R24 | Half-block TV |',
              '|---:|---|---:|---:|---:|---:|---:|---:|---:|']
    for cell in summary['cells']:
        s = cell['sigma']
        for key in CONDITIONS:
            group = [r for r in records if r['sigma'] == s and r['condition'] == key and 'distance_q' in r]
            values = [median(r[k][1] for r in group) if k in ('distance_q','amplitude_q') else median(r[k] for r in group)
                      for k in ('distance_q','tight_occupancy','occupancy','amplitude_q','return_fraction','shuffled_return','half_tv')]
            table.append(f'| {s:g} | {key} | ' + ' | '.join(values) + ' |')
    table += ['', '| σ | Candidate pair TV | Pair amplitude difference | Pair R24 difference | Δ vs baseline | Δ vs linear | Δ vs ablated |',
              '|---:|---:|---:|---:|---:|---:|---:|']
    for cell in summary['cells']:
        s = cell['sigma']
        group = [r for r in pairs if r['sigma'] == s]
        values = [median(r.get(key) for r in group) for key in ('tv','amplitude_median_diff','return_diff', *(f'delta_{k}' for k in CONDITIONS[1:]))]
        table.append(f'| {s:g} | ' + ' | '.join(values) + ' |')
    table += ['', 'D requires both margins in the same pair. The return component is the maximum normalized ordered-minus-shuffled return excess over the same lag range for every trace. The forced comparison does not apply at σ=0.',
              '', '| σ | Control | Occupancy margin passes | Return margin passes | Median paired normalized return-excess difference |',
              '|---:|---|---:|---:|---:|']
    for cell in summary['cells']:
        s = cell['sigma']
        group = [r for r in pairs if r['sigma'] == s]
        for k in CONDITIONS[1:]:
            geom = [r[f'geometry_pass_{k}'] for r in group if r.get(f'geometry_pass_{k}') is not None]
            time = [r[f'temporal_pass_{k}'] for r in group if r.get(f'temporal_pass_{k}') is not None]
            g = f'{sum(geom)}/{len(group)}' if len(geom) == len(group) else 'n/a'
            t = f'{sum(time)}/{len(group)}' if len(time) == len(group) else 'n/a'
            table.append(f"| {s:g} | {k} | {g} | {t} | {median(r.get(f'temporal_delta_{k}') for r in group)} |")
    table += ['', '## Interpretation and recommendation', '',
              'A measures restoring geometry after removal of a finite disturbance. B requires broad coverage of the reference under uninterrupted drive. C measures repeatability of a finite-window binned distribution, not synchronization, equality of path laws, or preservation of the deterministic curve. D is limited to the prespecified simpler alternatives and conjunction of geometry and reference-free ordering; the stable resonator is matched in pole criteria and input coefficient, not output variance. Normalized return excess adjusts for overall amplitude scale and static occupancy, not all linear dynamics or all distributional differences.', '',
              'A negative control comparison does not establish equivalence. Noise-driven robustness does not identify an invariant random curve, and neither periodicity nor chaos is classified here. Milestone 1C remains unsupported on its separate noisy prediction test; 1D motion type remains unresolved.', '',
              ('The nominal criteria motivate a separately preregistered higher-order structure test, not an agent-based or archetype model.'
               if all(v == 'supported' for v in (a,b,c,d)) else
               'Defer higher-order confirmation at nominal forcing. A separately frozen study can test alternative force scales or amplitude-matched controls, and must define higher-order organization independently. Do not begin agent-based Milestone 2.'),
              '', '## Figures and replay', '']
    table.extend(f'- [{title}]({name}.png)' for name, title in FIGURES.items())
    table += ['', 'See [protocol](protocol.md), [config](config.json), [simulation manifest](manifest.json), [publication manifest](publication-manifest.json), and [numerical summary](summary.json). `members.csv` and `pairs.csv` retain individual results; NPZ files retain original drives and states. The report is rendered from saved data without simulation.', '']
    return '\n'.join(table)


def render(directory):
    generated = ['report.md', 'publication-manifest.json', LOGO_SVG, *(f'{name}.png' for name in FIGURES)]
    if any((directory/name).exists() for name in generated):
        raise ValueError('report or figure already exists; use a fresh replay directory')
    manifest = directory/'manifest.json'
    provenance = json.loads(manifest.read_text())
    for filename in ('config.json', 'summary.json', 'members.json', 'pairs.json', 'reference.npz', 'impulses.npz',
                     *(p.name for p in sorted(directory.glob('noise-*.npz')))):
        if filename in provenance['artifacts'] and digest(directory/filename) != provenance['artifacts'][filename]:
            raise ValueError(f'artifact hash mismatch: {filename}')
    cfg = json.loads((directory/'config.json').read_text())
    summary = json.loads((directory/'summary.json').read_text())
    records, pairs = [], []
    if summary['cells']:
        records = json.loads((directory/'members.json').read_text())
        pairs = json.loads((directory/'pairs.json').read_text())
        with np.load(directory/'reference.npz') as f:
            vertices = f['vertices']
        plot_impulses(directory, cfg, summary, vertices)
        plot_noise(directory, cfg, summary['cells'], records, pairs, vertices)
    _copy_logo_svg(directory)
    (directory/'report.md').write_text(report_text(cfg, summary, records, pairs))
    publication = dict(simulation_manifest=digest(manifest), renderer=digest(Path(__file__)), matplotlib=matplotlib.__version__,
                       artifacts={name:digest(directory/name) for name in generated if (directory/name).is_file()})
    (directory/'publication-manifest.json').write_text(json.dumps(publication, indent=2)+'\n')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args(argv)
    try:
        render(args.directory)
    except (OSError, ValueError, KeyError) as exc:
        print(f'001E report: {exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
