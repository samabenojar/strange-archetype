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

from archetypal_dynamics.diagnostics import check, criterion, read_config
from archetypal_dynamics.model import simulate

ROOT = Path('experiments/001b-diagnostics')


class CriterionTests(unittest.TestCase):
    def test_invalid_pair_is_inconclusive_and_valid_failure_is_unsupported(self):
        cfg = {'pairs': 3}
        accept = {'positive': lambda k: k >= 2}
        invalid = check([1, 1, None], bool, cfg)
        self.assertIsNone(invalid['successes'])
        self.assertEqual(invalid['pairs'], 3)
        self.assertEqual(criterion({'positive': invalid}, accept)['status'], 'inconclusive')
        valid = check([1, 0, 0], bool, cfg)
        self.assertEqual(criterion({'positive': valid}, accept)['status'], 'unsupported')
        positive = check([1, 0, 1], bool, cfg)
        self.assertEqual(criterion({'positive': positive}, accept)['status'], 'supported')
        gated = criterion({'positive': positive}, accept, reasons=['invalid surrogate'])
        self.assertEqual(gated['status'], 'inconclusive')
        self.assertEqual(gated['checks']['positive']['successes'], 2)

    def test_config_rejects_invalid_windows_and_lags(self):
        cfg = json.loads((ROOT / 'config.json').read_text())
        for value in ({'lengths': [2, 1000]}, {'peak_lag_min': 40}, {'pairs': True}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                read_config(json.dumps(cfg | value))


class ReplayTests(unittest.TestCase):
    def test_small_cli_run_is_replayable_and_does_not_overwrite(self):
        with TemporaryDirectory() as d:
            directory = Path(d)
            for name in ('protocol.md', 'measurement-audit.md'):
                shutil.copyfile(ROOT / name, directory / name)
            raw = json.loads((ROOT / 'config.json').read_text())
            raw.update(pairs=2, samples=96, min_successes=2, max_false_positives=0,
                       lengths=[4], epsilons=[.05], impulse_steps=32,
                       iaaft_max_error=0,
                       sweep={'g': [1.2], 'b': [0], 'alpha': [.05], 'sigma': [.9]})
            config = directory / 'config.json'
            config.write_text(json.dumps(raw))

            def run(out):
                return subprocess.run([sys.executable, '-m', 'archetypal_dynamics.diagnostics',
                                       '--config', str(config), '--out', str(out)], capture_output=True, check=False)

            first, second = directory / 'one', directory / 'two'
            for out in (first, second):
                completed = run(out)
                self.assertEqual(completed.returncode, 0, completed.stderr.decode())
            summary = (first / 'summary.json').read_bytes()
            self.assertEqual(summary, (second / 'summary.json').read_bytes())
            result = json.loads(summary)
            self.assertEqual(len(result['cells']), 5)
            unstable = next(cell for cell in result['cells'] if cell['cell'] == 'g=1.2')
            self.assertEqual(unstable['linear_missing'], 'origin spectral radius >= 1')
            self.assertNotIn('linear', unstable['metrics'])
            manifest = json.loads((first / 'manifest.json').read_bytes())
            self.assertEqual(manifest['sha256']['config.json'], hashlib.sha256(config.read_bytes()).hexdigest())
            self.assertEqual(set(manifest['arrays']['benchmark']), {'iid','ar1','sine','logistic_chaotic','logistic_cycle'})
            for group in ('benchmark', 'mechanism'):
                for name in manifest['arrays'][group].values():
                    with np.load(first / name) as left, np.load(second / name) as right:
                        for key in left.files:
                            np.testing.assert_array_equal(left[key], right[key])
            with np.load(first / 'mechanism-baseline.npz') as base, np.load(first / 'mechanism-sigma=0.9.npz') as high:
                np.testing.assert_array_equal(base['z'], high['z'])
                self.assertFalse(np.array_equal(base['z'][0, 0], base['z'][0, 1]))
                x, h = simulate(base['x'][1, 0, 0], base['h'][1, 0, 0], base['e'][1, 0],
                                **{k: v for k, v in raw['baseline'].items() if k != 'sigma'})
                np.testing.assert_array_equal(x, base['x'][1, 0])
                np.testing.assert_array_equal(h, base['h'][1, 0])
            with (first / 'recurrence-audit.csv').open() as file:
                rows = list(csv.DictReader(file))
            self.assertEqual({r['mode'] for r in rows}, {'rank', 'raw'})
            self.assertEqual(len(list(first.glob('*.png'))), 3)
            self.assertIn('inconclusive', (first / 'report.md').read_text().lower())
            refusal = run(first)
            self.assertNotEqual(refusal.returncode, 0)
            self.assertIn(b'empty directory', refusal.stderr)
            self.assertEqual((first / 'summary.json').read_bytes(), summary)


if __name__ == '__main__':
    unittest.main()
