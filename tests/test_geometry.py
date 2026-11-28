import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from archetypal_dynamics.geometry import PeriodicReference, blocks, load_config, rotation_screen

ROOT = Path('experiments/001d-geometry')


class GeometryTests(unittest.TestCase):
    def test_lock_screen_uses_whole_nonuniform_turns(self):
        phases = np.array([0, .4, 1.7, 2.9, 4.5])
        z = np.tile(np.exp(1j * phases), 4)[:18]
        values = np.stack((z, np.roll(np.tile(np.exp(1j * phases), 4), 2)[:18]))
        curve = np.array([1., 1., 1., 1., 0., 1.])
        cfg = {'return_error_max': 1e-8, 'lock_rotation_error_max': 1e-7}
        self.assertEqual(rotation_screen(curve, values, cfg), (1, 5))
        curve[4] = 1e-7
        self.assertIsNone(rotation_screen(curve, values, cfg))

    def test_discrete_reference_does_not_interpolate_missing_phases(self):
        ref = PeriodicReference(np.array([1, 1j, -1, -1j]))
        np.testing.assert_allclose(ref.errors([1, 1.2, np.exp(1j * np.pi / 4)]),
                                   [0, .2, np.sqrt(2 - np.sqrt(2))])

    def test_arriving_blocks_exclude_initial_and_burn(self):
        source = np.column_stack((np.arange(8), -np.arange(8)))
        np.testing.assert_array_equal(blocks(source, 3, 2)[..., 0], [[4, 5], [6, 7]])

    def test_missing_or_invalid_geometry_not_silently_tuned(self):
        cfg = json.loads((ROOT/'config.json').read_text())
        for override in ({'local_deltas': [-.01, .01]}, {'recovery_tail': 2048}, {'starts': True}):
            with self.subTest(override=override), self.assertRaises(ValueError):
                load_config(json.dumps(cfg | override))

    def test_cli_archives_replayable_data_refuses_overwrite(self):
        with TemporaryDirectory() as d:
            d = Path(d)
            cfg = json.loads((ROOT/'config.json').read_text())
            cfg.update(starts=3, precision_starts=2, candidate_burn=96, candidate_block=128,
                       local_starts=2, local_deltas=[-.008,.004,.008], local_burn_scale=2,
                       local_block=96, return_horizon=32, perturbation_phases=2,
                       recovery_steps=64, recovery_tail=16)
            config = d/'config.json'
            config.write_text(json.dumps(cfg))
            for name in ('analysis.md','protocol.md'):
                shutil.copyfile(ROOT/name,d/name)

            def run(out):
                return subprocess.run([sys.executable, '-m', 'archetypal_dynamics.geometry',
                                       '--config', str(config), '--out', str(out)],
                                      capture_output=True, text=True, check=False)

            first, second = d/'first', d/'second'
            for out in (first, second):
                completed = run(out)
                self.assertEqual(completed.returncode, 0, completed.stderr)
            summary = (first/'summary.json').read_bytes()
            self.assertEqual(summary, (second/'summary.json').read_bytes())
            self.assertEqual(len(json.loads(summary)['local']['cells']), 3)
            self.assertEqual(len(list(first.glob('*.png'))), 6)
            manifest = json.loads((first/'manifest.json').read_bytes())
            self.assertEqual(manifest['sha256']['config.json'], hashlib.sha256(config.read_bytes()).hexdigest())
            with np.load(first/'candidate.npz') as a, np.load(second/'candidate.npz') as b:
                np.testing.assert_array_equal(a['paths'], b['paths'])
                np.testing.assert_array_equal(a['origin'], 0)
                self.assertFalse(np.array_equal(a['paths'][0,0], a['paths'][1,0]))
                x,h = a['paths'][2,0]
                np.testing.assert_allclose(a['paths'][2,1], [np.tanh(1.2*x-.6*h), .85*h+.15*x])
            self.assertNotEqual(run(first).returncode, 0)
            self.assertEqual((first/'summary.json').read_bytes(), summary)
            self.assertNotEqual(run(d/'001c-mechanism'/'illegal').returncode, 0)
