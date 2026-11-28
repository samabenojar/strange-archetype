import json
import tempfile
import unittest
from pathlib import Path
from fractions import Fraction

import numpy as np

from archetypal_dynamics.environment import digest, run
from archetypal_dynamics.environment_metrics import (
    Polygon, durable_return, geometry_counts, pair_decision, pair_flags, peak_return_excess, temporal_record,
)
from archetypal_dynamics.environment_report import render

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT/'experiments'/'001e-environment'
REFERENCE = ROOT/'experiments'/'001d-geometry'/'results'


class MeasurementTests(unittest.TestCase):
    def test_distances_use_full_state_and_closing_segment(self):
        square = Polygon([[0, 0], [2, 0], [2, 2], [0, 2]])
        np.testing.assert_allclose(square.distances([[-.2, 1], [1, 1], [3, 3], [1, -.25]]),
                                   [.2, 1, np.sqrt(2), .25], rtol=1e-14)

    def test_early_crossing_with_later_exit_is_not_durable_recovery(self):
        self.assertEqual(durable_return(np.array([0, .01, .001, .02, .005, 0]), .005, 2), 4)
        self.assertIsNone(durable_return(np.array([0, .01, .001, .02, .005, 0]), .005, 3))
        self.assertEqual(durable_return(np.zeros(4), .005, 3), 1)

    def test_distance_band_edges_and_wrap(self):
        cfg = dict(sectors=4, tight_tube=.05, primary_tube=.1)
        counts = geometry_counts(np.array([.05, .1, .11, .02]), np.array([0, 2*np.pi, -1e-6, np.pi]), cfg)
        np.testing.assert_array_equal(counts, [[1,1,0], [0,0,0], [1,0,0], [0,0,1]])

    def test_pair_geometry_is_not_phase_sync_or_control_advantage(self):
        cfg = dict(samples=10, min_tube_occupancy=.5, min_sector_mass=.025, history_tv_max=.1,
                   control_margin='.1', temporal_control_margin='.0625')
        narrow = np.array([[3,0,2], [3,0,2]])
        shifted = np.array([[2,1,2], [3,0,2]])
        marginal = np.array([[2,0,3], [3,0,2]])
        distant = np.array([[0,0,5], [0,0,5]])
        counts = [[narrow, shifted], [marginal, marginal], [distant, distant], [narrow, narrow]]
        excesses = [[Fraction(v, 8) for v in row] for row in ((1,1), (-1,-1), (0,0), (0,1))]
        flags, tv, deltas = pair_flags(counts, excesses, cfg)
        self.assertEqual(flags, dict(B=True, C=True, baseline=False, linear=True, ablated=False))
        self.assertAlmostEqual(tv, .1)
        self.assertAlmostEqual(deltas['delta_baseline'], .1)
        self.assertFalse(deltas['temporal_pass_ablated'])
        counts[3] = [distant, distant]
        self.assertFalse(pair_flags(counts, excesses, cfg)[0]['ablated'])  # geometry alone cannot pass
        flags, _, _ = pair_flags([[distant, distant]]*4, excesses, cfg)
        self.assertFalse(flags['B'])
        self.assertTrue(flags['C'])

    def test_full_state_recurrence_can_disagree_with_response_autocorrelation(self):
        states = np.array([[1,0], [-1,0], [1,1], [-1,1]], dtype=float)
        result = temporal_record(states, 2, 2, .1)
        self.assertAlmostEqual(result['acf'][1], .5)
        self.assertEqual(result['return_fraction'], 0)

    def test_scaled_return_null_controls_for_cloud_and_overall_scale(self):
        states = np.array([[1,0], [-1,0], [1,0], [-1,0]], dtype=float)
        shuffled = states[[0,2,1,3]]
        self.assertEqual(peak_return_excess(states, shuffled, range(1, 4), .5), (Fraction(1), 2))
        self.assertEqual(peak_return_excess(5*states+2, 5*shuffled+2, range(1, 4), .5), (Fraction(1), 2))

    def test_exact_majority_uses_all_independent_pairs(self):
        self.assertEqual(pair_decision([True]*22+[False]*10, .05)['status'], 'supported')
        self.assertEqual(pair_decision([True]*21+[False]*11, .05)['status'], 'unsupported')
        missing = pair_decision([True]*31+[None], .05)
        self.assertEqual((missing['status'], missing['tail'], missing['pairs']), ('inconclusive', None, 32))


class ReplayTests(unittest.TestCase):
    def test_replayable_transition_independent_members_and_publication(self):
        config = json.loads((DESIGN/'config.json').read_text())
        config.update(pairs=1, burn=256, samples=64, phase_count=2, recovery_steps=96, recovery_hold=16)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            inp, out = tmp/'config.json', tmp/'results'
            inp.write_text(json.dumps(config))
            (tmp/'protocol.md').write_bytes((DESIGN/'protocol.md').read_bytes())
            summary = run(inp, REFERENCE, out)
            self.assertTrue(summary['reference']['valid'])
            self.assertTrue(summary['cells'][3]['drives_valid'])
            with np.load(out/'noise-3.npz') as f:
                e, z, states = f['forcing'], f['innovations'], f['states']
                self.assertFalse(np.array_equal(e[0,0], e[0,1]))
                np.testing.assert_array_equal(e, .5*z)
                x, h = states[0,0,1].T
                np.testing.assert_allclose(x[1:], np.tanh(1.2*x[:-1]-.6*h[:-1]+e[0,1]), rtol=1e-15, atol=0)
                np.testing.assert_array_equal(h[1:], .85*h[:-1]+.15*x[:-1])
            with np.load(out/'impulses.npz') as f:
                np.testing.assert_array_equal(f['forcing'][:6,0], config['impulses'])
                self.assertFalse(np.any(f['forcing'][:,1:]))
                np.testing.assert_array_equal(f['paths'][:6,1,1], np.full(6, f['shadows'][0,1,1]))
            render(out)
            manifest = json.loads((out/'publication-manifest.json').read_text())
            self.assertEqual(manifest['artifacts']['report.md'], digest(out/'report.md'))
            with self.assertRaisesRegex(ValueError, 'already exists'):
                render(out)
            with self.assertRaisesRegex(ValueError, 'not empty'):
                run(inp, REFERENCE, out)


if __name__ == '__main__':
    unittest.main()
