import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from archetypal_dynamics import decisive_rematch as rematch
from archetypal_dynamics.decisive_rematch_diagnostics import relative_frequency


PROTOCOL = Path('experiments/001l-oscillator-circle-rematch/protocol.md')


class DecisiveRematchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = rematch.load_models(PROTOCOL)

    def test_frozen_coefficients_pass_replayed_probe_gates(self):
        report, arrays = rematch.probe_validation(self.models)
        self.assertTrue(report['valid'], report['gates'])
        archived = self.models.calibration['response']['held_out_errors']
        for key, expected in archived.items():
            self.assertAlmostEqual(report['errors']['validation'][key], expected, places=12)
        self.assertEqual(arrays['validation_candidate_angular'].shape, (64, 6, 6))

    def test_fresh_natural_validation_matches_rms_without_refitting(self):
        report, data = rematch.natural_validation(self.models)
        self.assertTrue(report['valid'])
        self.assertLessEqual(report['models']['revised']['relative_rms_error'], .05)
        self.assertTrue(report['models']['revised']['gates']['positive_radii'])
        self.assertEqual(data['innovations'].shape, (64, 8192))

    def test_holdout_streams_and_block_scores_reproduce(self):
        xi = rematch.innovations(self.models, 2, seed=123456)
        replay = rematch.innovations(self.models, 2, seed=123456)
        np.testing.assert_array_equal(xi, replay)
        self.assertTrue(rematch.unique_drives(xi))
        self.assertFalse(np.array_equal(xi[0, 0], xi[0, 1]))
        a, _, gates = rematch.scores(self.models, xi, batch=1)
        b, _, _ = rematch.scores(self.models, replay, batch=2)
        np.testing.assert_array_equal(a['769_1024_paired_alignment'], b['769_1024_paired_alignment'])
        self.assertTrue(all(all(row['gates'].values()) for row in gates.values()), gates)

    def test_angles_distinguish_reversal_wrap_and_ineligibility(self):
        models = SimpleNamespace(radius=1., floor=.1, angle=.2)
        phases = [[0., 0., 0., 0.], [-.2, .2, -3.1, 3.1], [.2, -.2, 3.1, -3.1]]
        path = np.exp(1j * np.array(phases))[None, None]
        path[0, 0, 2, 1] *= .05
        data = rematch.diagnostics(path, models)
        np.testing.assert_allclose(data['alignment'][0, 0, :, :2], [[1., -1.], [1., -1.]])
        np.testing.assert_allclose(data['circular'][0, 0, :, :2], 1 - np.cos(.2))
        np.testing.assert_array_equal(data['reversals'][0, 0, :, :2], [[False, True], [False, True]])
        self.assertFalse(data['eligibility'][0, 0, 1, 1])
        self.assertTrue(data['wrap'][0, 0, :, 3].all())
        stats = rematch.block_metrics(data, 1, 1)
        self.assertAlmostEqual(stats['amplitude'][0], .475)
        self.assertAlmostEqual(stats['eligibility'][0], .5)
        self.assertAlmostEqual(stats['reversals'][0], 1.)

    def test_signed_relative_advance_keeps_kick_directions_separate(self):
        phases = [[0., 0., 0.], [-.2, .2, .4], [.2, .4, .6]]
        path = np.exp(1j * np.array(phases))[None, None]
        data = relative_frequency(path, .1)
        np.testing.assert_allclose(data['relative_advance'], [[-.3, .2]])
        np.testing.assert_allclose(data['zero_crossing'], [[.5, 0.]])

    def test_interval_replays_and_respects_strict_margins(self):
        values = [-1., 0., 1., 2.]
        self.assertEqual(rematch.interval(values, rematch.FAMILY_TAIL),
                         rematch.interval(values, rematch.FAMILY_TAIL))
        for lower, upper, outcome in ((.20, .30, 'unresolved'), (.21, .30, 'candidate higher'),
                                      (-.30, -.21, 'candidate lower'), (-.09, .09, 'equivalent'),
                                      (-.09, .10, 'unresolved')):
            self.assertEqual(rematch.decision(dict(lower=lower, upper=upper), [], rematch.MARGINS), outcome)


if __name__ == '__main__':
    unittest.main()
