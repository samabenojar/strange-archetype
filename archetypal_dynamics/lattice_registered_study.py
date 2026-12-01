"""Prospective registered-closure development and guarded confirmation."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import gzip
from itertools import product
import json
from pathlib import Path

import numpy as np

from archetypal_dynamics import lattice_motion_aware as aware
from archetypal_dynamics import lattice_motion_aware_study as previous
from archetypal_dynamics import lattice_motion_benchmark as benchmark
from archetypal_dynamics import lattice_motion_transfer as transfer
from archetypal_dynamics import lattice_registered_closure as registered
from archetypal_dynamics.lattice_endpoint_identity import digest
from archetypal_dynamics.lattice_feasibility import write_result

PROTOCOL = transfer.STUDY / 'registered-closure-protocol.md'
DEVELOPMENT_SEED, CONFIRMATION_SEED = 2026120401, 2026120402
BLOCKS = (2, 4, 8)


def design():
    cases = [(case, False) for case in benchmark.CASES]
    cases += [(case, True) for case in benchmark.CASES if case.primary and not case.genuine_gap]
    return list(product(cases, transfer.identity.bispectrum.STRATA,
                        transfer.identity.SCENARIOS, transfer.identity.SUPPORTS))


def name(case, weak):
    return ('weak/' if weak else '') + case.name


def config():
    files = [Path(__file__), Path(registered.__file__), PROTOCOL,
             Path(aware.__file__), Path(benchmark.__file__), Path(transfer.__file__),
             previous.MOTION_FREEZE]
    return {'hashes': {str(p): digest(p) for p in files}, 'development_seed': DEVELOPMENT_SEED,
            'confirmation_seed': CONFIRMATION_SEED, 'blocks': BLOCKS,
            'baseline': previous.metadata()['baseline']}


def jobs(seed, count, limits):
    for index, (cell, stream) in enumerate(zip(design(), np.random.SeedSequence(seed).spawn(len(design())), strict=True)):
        for child in stream.spawn(count):
            yield (index, cell, child, limits)


def evaluate(job):
    index, ((case, weak), geometry, renderer, support), seed, limits = job
    plant_seed, observation_seed = seed.spawn(2)
    trajectory = benchmark.plant(case, geometry, np.random.default_rng(plant_seed))
    if weak:
        trajectory = replace(trajectory, epochs=tuple(replace(epoch, amplitudes=epoch.amplitudes * .5)
                                                        for epoch in trajectory.epochs))
    points = benchmark.observe(trajectory, support, renderer, observation_seed)
    early, gap, late = (points[w] for w in benchmark.WINDOWS)
    baseline = transfer.decisions(transfer.measure(points), limits, support)
    old = aware.scores(early, gap, late)
    scores = {str(b): {'gap_power': old['gap_power'], 'shape_distance': {'192': registered.shape_distance(early, late, b)}} for b in BLOCKS}
    return {'case': name(case, weak), 'geometry': geometry, 'renderer': renderer, 'support': support,
            'seed_spawn_key': seed.spawn_key, 'truth': transfer.truth(case), 'baseline_calls': baseline,
            'previous_scores': old, 'scores': scores}


def groups(rows, count):
    grouped = defaultdict(list)
    for row in rows:
        grouped[previous.cell_key(row)].append(row)
    output = []
    for index, ((case, weak), geometry, renderer, support) in enumerate(design()):
        key = (name(case, weak), geometry, renderer, support)
        samples = grouped.pop(key, [])
        if len(samples) != count or {tuple(r['seed_spawn_key']) for r in samples} != {(index, i) for i in range(count)} or any(r['truth'] != transfer.truth(case) for r in samples):
            raise ValueError(f'Incomplete or inconsistent cell {key}')
        output.append((key, case, samples))
    if grouped:
        raise ValueError('Unexpected cells')
    return output


def score_rows(rows, block):
    return [row | {'candidate_scores': row['scores'][str(block)]} for row in rows]


def develop(rows):
    cells = groups(rows, 24)
    results = {}
    for block in BLOCKS:
        thresholds, margins = {}, {}
        for support in transfer.identity.SUPPORTS:
            eligible = [(key, score_rows(samples, block)) for key, case, samples in cells if case.primary and key[-1] == support]
            matches = [(key, samples) for key, samples in eligible if samples[0]['truth']['absence']]
            gap = previous.boundary(eligible, 'gap', '64')
            identity = previous.boundary(matches, 'identity', '192')
            thresholds[support] = {'gap': gap['threshold'], 'identity': identity['threshold']}
            margins[support] = {'gap': gap, 'identity': identity}
        misses = []
        for key, case, samples in cells:
            if not case.primary:
                continue
            for metric in (('absence', 'identity', 'combined') if case.genuine_gap else ('absence', 'combined')):
                correct = sum(previous.candidate_calls(r, thresholds)[metric] == r['truth'][metric] for r in score_rows(samples, block))
                if correct < 22:
                    misses.append({'cell': '/'.join(key), 'metric': metric, 'correct': correct})
        eligible = not misses and all(margins[s][m]['margin'] > 0 for s in margins for m in ('gap', 'identity'))
        results[str(block)] = {'eligible': eligible, 'thresholds': thresholds, 'margins': margins, 'misses': misses}
    eligible = [b for b in BLOCKS if results[str(b)]['eligible']]
    selected = max(eligible, key=lambda b: (min(results[str(b)]['margins'][s]['identity']['margin'] for s in transfer.identity.SUPPORTS), -b)) if eligible else None
    return {'selected': selected, 'candidates': results}


def confirmation(rows, block, thresholds):
    cells = groups(rows, 32)
    tests, results = [], {}
    for key, case, samples in cells:
        scored = score_rows(samples, block)
        calls = [previous.candidate_calls(row, thresholds) for row in scored]
        results['/'.join(key)] = {metric: {'calls': (n := sum(c[metric] for c in calls)), 'n': len(calls), 'wilson95': transfer.wilson(n, len(calls))} for metric in transfer.METRICS}
        if case.primary:
            for metric in (('absence', 'identity', 'combined') if case.genuine_gap else ('absence', 'combined')):
                correct = sum(c[metric] == r['truth'][metric] for c, r in zip(calls, samples, strict=True))
                tests.append({'cell': '/'.join(key), 'metric': metric, 'correct': correct, 'p_lower_tail': transfer.lower_tail(correct, 32)})
    decision = 'fails' if any(t['p_lower_tail'] <= .05 / len(tests) for t in tests) else 'passes' if all(t['correct'] >= 29 for t in tests) else 'inconclusive'
    return {'decision': decision, 'cells': results, 'tests': tests}


def read_rows(folder):
    with gzip.open(folder / 'runs.jsonl.gz', 'rt') as f:
        return [json.loads(line) for line in f]


def panel(out, seed, count, workers, cfg):
    out.mkdir(parents=True)
    write_result(out / 'metadata.json', cfg)
    rows = []
    with gzip.open(out / 'runs.jsonl.gz', 'xt') as f, ProcessPoolExecutor(max_workers=workers) as pool:
        for row in pool.map(evaluate, jobs(seed, count, cfg['baseline']['limits']), chunksize=2):
            f.write(json.dumps(row, allow_nan=False) + '\n')
            rows.append(row)
            if len(rows) % 288 == 0:
                f.flush()
                print(f'Scored {len(rows)} trajectories', flush=True)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['develop', 'freeze', 'confirm'])
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--development', type=Path)
    parser.add_argument('--freeze', type=Path)
    parser.add_argument('--workers', type=int, default=6)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Output must be fresh')
    cfg = json.loads(json.dumps(config()))
    if args.stage == 'develop':
        rows = panel(args.out, DEVELOPMENT_SEED, 24, args.workers, cfg)
        write_result(args.out / 'summary.json', develop(rows))
        return
    if args.development is None or json.loads((args.development / 'metadata.json').read_text()) != cfg:
        parser.error('Matching development metadata required')
    report = develop(read_rows(args.development))
    if report['selected'] is None:
        parser.error('No candidate qualified')
    freeze = {'config': cfg, 'development_sha256': digest(args.development / 'runs.jsonl.gz'), 'development': report}
    if args.stage == 'freeze':
        write_result(args.out, freeze)
        return
    if args.freeze is None or json.loads(args.freeze.read_text()) != freeze:
        parser.error('Matching freeze required')
    rows = panel(args.out, CONFIRMATION_SEED, 32, args.workers, cfg)
    selected = report['selected']
    write_result(args.out / 'summary.json', confirmation(rows, selected, report['candidates'][str(selected)]['thresholds']))


if __name__ == '__main__':
    main()
