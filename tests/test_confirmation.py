import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from archetypal_dynamics.confirmation import forced_contrast, joint_decision, load_config
from archetypal_dynamics.model import simulate

ROOT = Path('experiments/001c-mechanism')


class Decisions(unittest.TestCase):
    def test_strict_margin_and_pair_level_exact_tail(self):
        cfg = {'pairs': 32, 'gain_margin': .02}
        null = [{'gain': 0.0}] * 32
        candidate = [{'gain': .03}] * 21 + [{'gain': .02}] * 11
        check = forced_contrast(candidate, null, cfg)
        self.assertEqual(check['k'], 21)
        self.assertGreater(check['tail'], .05)
        candidate[21] = {'gain': .03}
        check = forced_contrast(candidate, null, cfg)
        self.assertEqual(check['k'], 22)
        self.assertLessEqual(check['tail'], .05)
        null[0] = {'gain': None, 'gain_reason': 'invalid calibration trace'}
        check = forced_contrast(candidate, null, cfg)
        self.assertIsNone(check['k'])
        self.assertIsNone(check['tail'])
        self.assertEqual(check['pairs'], 32)
        self.assertEqual(check['missing'], ['pair 0: invalid calibration trace'])

    def test_decision_keeps_noisy_and_unforced_claims_separate(self):
        for statuses, expected in (
            (('supported', 'supported', 'supported'), 'supported'),
            (('supported', 'unsupported', 'supported'), 'unsupported'),
            (('supported', 'supported', 'unsupported'), 'unsupported'),
            (('unsupported', 'unsupported', 'supported'), 'inconclusive'),
            (('supported', 'inconclusive', 'supported'), 'inconclusive'),
            (('supported', 'supported', 'inconclusive'), 'inconclusive'),
        ):
            with self.subTest(statuses=statuses):
                actual, reasons = joint_decision(*statuses)
                self.assertEqual(actual, expected)
                self.assertEqual(bool(reasons), expected == 'inconclusive')

    def test_invalid_noise_and_peak_lag_rejected(self):
        cfg = json.loads((ROOT/'config.json').read_bytes())
        for overrides in ({'noise_levels': [.1, .9]}, {'noise_levels': [.5, .5]},
                          {'peak_lag_max': cfg['zero_block']-1}, {'gain_margin': float('nan')}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                load_config(json.dumps(cfg | overrides))


class Replay(unittest.TestCase):
    def test_cli_replay_and_no_overwrite(self):
        with TemporaryDirectory() as directory:
            tmp = Path(directory)
            raw = json.loads((ROOT / 'config.json').read_bytes())
            raw.update(pairs=2, samples=96, burn=32, recurrence_samples=64, zero_block=80,
                       zero_burn=128, min_successes=2, max_false_positives=0, noise_levels=[.5],
                       calibration_strengths=[.55], iaaft_max_error=0)
            config = tmp / 'config.json'
            config.write_text(json.dumps(raw))
            for name in ('protocol.md', 'stability.md'):
                shutil.copyfile(ROOT / name, tmp / name)

            def run(out):
                return subprocess.run([sys.executable, '-m', 'archetypal_dynamics.confirmation',
                                       '--config', str(config), '--out', str(out)],
                                      capture_output=True, text=True, check=False)

            first, second = tmp / 'first', tmp / 'second'
            for out in (first, second):
                completed = run(out)
                self.assertEqual(completed.returncode, 0, completed.stderr)
            summary = (first / 'summary.json').read_bytes()
            self.assertEqual(summary, (second / 'summary.json').read_bytes())
            self.assertEqual(json.loads(summary)['decision'], 'inconclusive')
            manifest = json.loads((first / 'manifest.json').read_bytes())
            self.assertEqual(manifest['sha256']['config.json'], hashlib.sha256(config.read_bytes()).hexdigest())
            self.assertEqual(manifest['seed'], raw['seed'])
            files = [cell['file'] for key in ('calibration', 'forced') for cell in manifest['arrays'][key]]
            files.append(manifest['arrays']['unforced'])
            for file in files:
                with np.load(first / file) as a, np.load(second / file) as b:
                    self.assertEqual(set(a.files), set(b.files))
                    for key in a.files:
                        np.testing.assert_array_equal(a[key], b[key])
            with np.load(first / 'forced-0.npz') as a, np.load(first / 'calibration-0.npz') as calibration:
                z = a['z']
                self.assertFalse(np.array_equal(z[0, 0], z[0, 1]))
                self.assertFalse(np.array_equal(z, calibration['z']))
                np.testing.assert_array_equal(a['e'], .5*z)
                for condition, settings in manifest['mechanisms'].items():
                    x, h = simulate(a['candidate_x'][0, 1, 0], a['candidate_h'][0, 1, 0],
                                    a['e'][0, 1], **settings)
                    np.testing.assert_array_equal(x, a[f'{condition}_x'][0, 1])
                    np.testing.assert_array_equal(h, a[f'{condition}_h'][0, 1])
                x, h = simulate(a['candidate_x'][0, 1, 0] + raw['perturbation'], a['candidate_h'][0, 1, 0],
                                a['e'][0, 1], **manifest['mechanisms']['candidate'])
                np.testing.assert_array_equal(a['separation'][0, 1], np.hypot(x - a['candidate_x'][0, 1],
                                                                               h - a['candidate_h'][0, 1]))
                np.testing.assert_array_equal(np.sort(a['iaaft_x'][0, 1]), np.sort(a['candidate_x'][0, 1, 33:]))
            with (first / 'forced.csv').open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 10)
            self.assertEqual(len(list(first.glob('*.png'))), 3)
            self.assertIn('inconclusive', (first / 'report.md').read_text().lower())
            refusal = run(first)
            self.assertIn('empty directory', refusal.stderr)
            self.assertNotEqual(refusal.returncode, 0)
            self.assertEqual((first / 'summary.json').read_bytes(), summary)
            prior = tmp / '001-memory' / 'child'
            refusal = run(prior)
            self.assertIn('prior milestone', refusal.stderr)
            self.assertNotEqual(refusal.returncode, 0)
            self.assertFalse(prior.exists())


if __name__ == '__main__':
    unittest.main()
