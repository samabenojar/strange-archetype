"""Calibrate and evaluate the Experiment 003 coupling intervention."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np

from . import lattice_discovery as discovery
from . import lattice_discovery_metrics as metrics

STUDY = Path('experiments/003-open-ended-archetype-discovery')
PROTOCOL = STUDY / 'coupling-intervention/protocol.md'
ARMS = {'full': 300340000, 'zero': 300342000, 'matched': 300344000}
FAMILIES = ('bernoulli', 'fixed_count')


def hashes(binary):
    paths = [PROTOCOL, STUDY / 'config.json', STUDY / 'results/candidate.json',
             Path(__file__), Path(discovery.__file__), Path(metrics.__file__),
             Path('archetypal_dynamics/lattice_pilot.cpp'), Path('uv.lock'), binary]
    return {str(p): discovery.digest(p) for p in paths}


def job(args):
    binary, config, arm, family, seed = args
    fields = discovery.simulate(binary, config, family, seed)
    score = metrics.evaluate(fields, config, np.random.default_rng(4 * seed + 2), 'spatial:1')['spatial:1']
    counts = fields.sum(axis=(1, 2))
    return {'arm': arm, 'family': family, 'seed': seed, 'activity': float(counts.mean() / config['side']**2),
            'score': score, 'fields_sha256': hashlib.sha256(np.packbits(fields).tobytes()).hexdigest()}


def run(binary, config, arms, n, workers):
    jobs = [(str(binary), cfg, arm, family, base + 1000 * f + i)
            for arm, base, cfg in arms for f, family in enumerate(FAMILIES) for i in range(n)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(job, jobs))


def with_rates(config, drive, coupling):
    return {**config, 'rates': {**config['rates'], 'spontaneous': drive, 'coupling': coupling}}


def summarize(records):
    rng = np.random.default_rng(300350000)
    result = {}
    for family in FAMILIES:
        groups = {arm: [r for r in records if r['family'] == family and r['arm'] == arm] for arm in ARMS}
        if any(len(g) != 32 for g in groups.values()):
            raise ValueError('Incomplete evaluation cohort')
        proportions = {}
        for arm, group in groups.items():
            k = sum(r['score']['recognized'] for r in group)
            proportions[arm] = {'recognized': k, 'n': len(group),
                'lower': metrics.lower_bound(k, len(group), 0.05 / 6),
                'upper': 1 - metrics.lower_bound(len(group) - k, len(group), 0.05 / 6)}
        a = np.array([r['activity'] for r in groups['full']])
        b = np.array([r['activity'] for r in groups['matched']])
        boot = a[rng.integers(0, len(a), (20000, len(a)))].mean(axis=1) - b[rng.integers(0, len(b), (20000, len(b)))].mean(axis=1)
        interval = np.quantile(boot, [0.0125, 0.9875]).tolist()
        result[family] = {'proportions': proportions,
            'activity': {arm: {'mean': float(np.mean([r['activity'] for r in group])),
                               'range': [min(r['activity'] for r in group), max(r['activity'] for r in group)]}
                         for arm, group in groups.items()},
            'full_minus_matched_activity': float(a.mean() - b.mean()), 'activity_interval_97_5': interval,
            'activity_match': bool(abs(a.mean() - b.mean()) <= .005 and interval[0] >= -.005 and interval[1] <= .005),
            'advantage_lower': {arm: proportions['full']['lower'] - proportions[arm]['upper'] for arm in ('zero', 'matched')}}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('calibrate', 'evaluate'))
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    config = discovery.read_json(STUDY / 'config.json')
    candidate = discovery.read_json(STUDY / 'results/candidate.json')['candidate']
    if candidate != {'measurement': 'spatial:1', 'sign': 1}:
        raise ValueError('Unexpected frozen candidate')
    out = args.out.resolve()
    binary = out / 'lattice_pilot'
    if args.stage == 'calibrate':
        out.mkdir()
        subprocess.run(['g++', '-std=c++20', '-O3', config['simulator'], '-o', binary], check=True)
        source_hashes = hashes(binary)
        records = run(binary, config, [('calibration', 300330000, config)], 16, args.workers)
        p = float(np.mean([r['activity'] for r in records]))
        if p >= 1 / 6:
            raise ValueError('No finite activity-matched drive')
        discovery.write_json(out / 'calibration.json', {'records': records, 'pooled_activity': p})
        discovery.write_json(out / 'freeze.json', {'frozen_at_utc': datetime.now(UTC).isoformat(),
            'calibration_sha256': discovery.digest(out / 'calibration.json'), 'matched_drive': p / (1 - 6 * p),
            'hashes': source_hashes, 'arm_seed_bases': ARMS})
        print(f'Calibration activity {p:.8f}; matched drive {p / (1 - 6 * p):.8f}', flush=True)
    else:
        freeze = discovery.read_json(out / 'freeze.json')
        if freeze['hashes'] != hashes(binary) or freeze['calibration_sha256'] != discovery.digest(out / 'calibration.json'):
            raise ValueError('Frozen sources or calibration changed')
        arms = [('full', ARMS['full'], config), ('zero', ARMS['zero'], with_rates(config, .02, 0)),
                ('matched', ARMS['matched'], with_rates(config, freeze['matched_drive'], 0))]
        records = run(binary, config, arms, 32, args.workers)
        discovery.write_json(out / 'evaluation.json', {'freeze_sha256': discovery.digest(out / 'freeze.json'),
            'records': records, 'families': summarize(records)})
        print(json.dumps(summarize(records), indent=2), flush=True)


if __name__ == '__main__':
    main()
