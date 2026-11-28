import csv
from fractions import Fraction
import hashlib
import json
from importlib.resources import files
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from matplotlib.image import imread
import numpy as np

from archetypal_dynamics.analysis import Recurrence
from archetypal_dynamics.experiment import CONTROLS, baseline_summary, load_config, sensitivity_cell
from archetypal_dynamics.model import simulate

CONFIG = Path('experiments/001-memory/config.json')


class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.cfg = load_config(CONFIG.read_bytes())
        self.full = Recurrence(25, 8, 0, 8 / 25, True, None)
        self.tie = Recurrence(10, 3, 0, 3 / 10, True, None)
        self.low = Recurrence(10, 2, 0, 2 / 10, True, None)
        self.scores = {(pair, condition): self.full if condition == 'full' else self.low
                       for pair in range(32) for condition in ('full', *CONTROLS)}
        self.errors = {(pair, member): (.01, 2, None) for pair in range(32) for member in range(2)}

    def summary(self):
        return baseline_summary(self.cfg, self.scores, self.errors)[0]

    def test_loads_exact_decimal_margin(self):
        self.assertEqual(self.cfg['effect_margin'], Fraction(1, 50))

    def test_single_failed_contrast_precludes_support(self):
        for pair in range(11):
            self.scores[pair, 'linear'] = self.tie
        summary = self.summary()
        self.assertEqual(summary['contrasts']['linear']['k'], 21)
        self.assertEqual(summary['decision'], 'not supported')
        self.scores[10, 'linear'] = self.low
        contrast = self.summary()['contrasts']['linear']
        self.assertEqual(contrast['success_proportion'], 22 / 32)
        np.testing.assert_allclose(contrast['wilson_95'], [.5143, .8205], atol=5e-5)
        self.assertEqual(self.summary()['decision'], 'supported')

    def test_quality_gate_overrides_complete_passing_contrasts(self):
        self.errors[31, 1] = (.051, 2, None)
        summary = self.summary()
        self.assertEqual(summary['decision'], 'inconclusive')
        self.assertEqual(summary['contrasts']['iaaft']['k'], 32)
        self.assertEqual(summary['quality']['median'], .01)
        self.assertEqual(summary['quality']['maximum'], .051)
        self.assertEqual(summary['quality']['above_threshold'], 1)
        self.errors[31, 1] = (.05, 2, None)
        self.assertEqual(self.summary()['decision'], 'supported')
        self.errors[31, 1] = (float('nan'), 2, None)
        summary = self.summary()
        self.assertEqual(summary['decision'], 'inconclusive')
        self.assertEqual(summary['quality']['finite'], 63)
        self.assertEqual(summary['quality']['missing'], 1)
        self.assertIsNone(summary['quality']['surrogate_errors'][-1]['error'])
        del self.errors[31, 1]
        self.assertEqual(self.summary()['decision'], 'inconclusive')

    def test_invalid_baseline_preserves_other_contrasts(self):
        self.scores[1, 'shuffle'] = Recurrence(None, None, None, None, False, 'constant')
        summary = self.summary()
        self.assertEqual(summary['decision'], 'inconclusive')
        self.assertIsNone(summary['contrasts']['shuffle']['median_difference'])
        self.assertIsNone(summary['contrasts']['shuffle']['wilson_95'])
        self.assertEqual(summary['contrasts']['shuffle']['missing'][0]['reason'], 'constant')
        self.assertEqual(summary['contrasts']['linear']['k'], 32)

    def test_exact_only_full_windows_preclude_support(self):
        self.scores[0, 'full'] = self.full._replace(exact=self.full.K)
        result = self.summary()
        self.assertTrue(result['quality']['gate_passed'])
        self.assertEqual(result['decision'], 'not supported')
        self.assertEqual(result['full_pairs_without_nonidentical_match'], [0])

    def test_invalid_sensitivity_cell_is_missing(self):
        self.scores[7, 'linear'] = Recurrence(None, None, None, None, False, 'nonfinite simulation')
        cell = sensitivity_cell(.75, .15, self.scores, 32)
        self.assertIsNone(cell['median_difference'])
        self.assertEqual(cell['missing'], [{'pair': 7, 'condition': 'linear', 'reason': 'nonfinite simulation'}])

    def test_rejects_invalid_numeric_and_grid_config(self):
        cfg = json.loads(CONFIG.read_bytes())
        for overrides in ({'seed': -1}, {'burn': False}, {'alpha': 1}, {'sigma': 0},
                          {'g_grid': [.95, .95]}, {'sigma_grid': [.15]},
                          {'g_grid': [.95, 4]}, {'epsilon': float('nan')},
                          {'length': 257}, {'test_level': 0}, {'effect_margin': '0.02'}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                load_config(json.dumps(cfg | overrides))


class ReplayTests(unittest.TestCase):
    def test_cli_replays_and_protects_existing_results(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = json.loads(CONFIG.read_bytes())
            raw.update(pairs=2, burn=16, samples=64, g_grid=[raw['g']], sigma_grid=[raw['sigma']])
            cfg = root / 'config.json'
            cfg.write_text(json.dumps(raw))
            protocol = root / 'protocol.md'
            protocol.write_bytes(CONFIG.with_name('protocol.md').read_bytes())

            def cli(out):
                return subprocess.run([sys.executable, '-m', 'archetypal_dynamics', '--config', str(cfg),
                                       '--out', str(out)], capture_output=True, text=True, check=False)

            first, second = root / 'one', root / 'two'
            second.mkdir()
            for out in first, second:
                run = cli(out)
                self.assertEqual(run.returncode, 0, run.stderr)
            summary = (first / 'summary.json').read_bytes()
            self.assertEqual(summary, (second / 'summary.json').read_bytes())
            self.assertEqual(len(json.loads(summary)['sensitivity']), 1)
            manifest = json.loads((first / 'manifest.json').read_bytes())
            self.assertEqual(manifest['sha256']['config.json'], hashlib.sha256(cfg.read_bytes()).hexdigest())
            self.assertEqual((first / 'protocol.md').read_bytes(), protocol.read_bytes())
            name = manifest['cells'][0]['file']
            with np.load(first / name) as a, np.load(second / name) as b:
                self.assertEqual(set(a.files), set(b.files))
                for key in a.files:
                    np.testing.assert_array_equal(a[key], b[key])
                self.assertEqual(a['z'].shape, (2, 2, 80))
                self.assertEqual(a['full_x'].shape, (2, 2, 81))
                self.assertFalse(np.array_equal(a['z'][0, 0], a['z'][0, 1]))
                np.testing.assert_array_equal(a['e'], raw['sigma'] * a['z'])
                for pair, member in np.ndindex(2, 2):
                    i = pair, member
                    for condition in 'full', 'linear', 'ablated':
                        x, h = simulate(a['full_x'][i][0], a['full_h'][i][0], a['e'][i], g=raw['g'],
                                        b=0 if condition == 'ablated' else raw['b'],
                                        alpha=raw['alpha'], linear=condition == 'linear')
                        np.testing.assert_array_equal(a[f'{condition}_x'][i], x)
                        np.testing.assert_array_equal(a[f'{condition}_h'][i], h)
                    want = np.sort(a['full_x'][i][17:81])
                    for condition in 'shuffle', 'iaaft':
                        np.testing.assert_array_equal(np.sort(a[f'{condition}_x'][i]), want)
            with (first / 'contrasts.csv').open() as file:
                rows = list(csv.DictReader(file))
            self.assertEqual({(r['control'], int(r['pair'])) for r in rows},
                             {(control, pair) for control in CONTROLS for pair in range(2)})
            logo = imread(files('archetypal_dynamics').joinpath('assets', 'j4rvis-logo.png'))
            ink = np.median(logo[logo[:, :, 3] > .99, :3], axis=0)
            for name in ('trajectories.png', 'recurrence.png', 'sensitivity.png'):
                figure = imread(first / name)
                height, width = figure.shape[:2]
                corner = figure[:height // 10, 3 * width // 4:, :3]
                branded = np.max(np.abs(corner - ink), axis=-1) < .02
                self.assertGreater(np.count_nonzero(branded), 100, name)
            report = (first / 'report.md').read_text()
            self.assertIn('Wilson', report)
            headline = report.split('| Control |', 1)[1].split('\n\n', 1)[0]
            self.assertEqual(headline.count('\n| '), 4)
            refusal = cli(first)
            self.assertNotEqual(refusal.returncode, 0)
            self.assertIn('empty directory', refusal.stderr)
            self.assertEqual((first / 'summary.json').read_bytes(), summary)
            protocol.unlink()
            missing = cli(root / 'not-created')
            self.assertNotEqual(missing.returncode, 0)
            self.assertFalse((root / 'not-created').exists())
