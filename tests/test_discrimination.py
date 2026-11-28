import unittest

import numpy as np

from archetypal_dynamics.discrimination import linear_unit_rms
from archetypal_dynamics.discrimination_core import evolve, infer, recovery


class DiscriminationNumericsTests(unittest.TestCase):
    def test_batched_old_state_arrivals_and_shared_drive(self):
        paths = evolve([[.5, -.25], [0, 0]], [.1, .2], dict(g=.95, b=.6, alpha=.15), burn=1)
        x1 = np.tanh(.725)
        h1 = -.1375
        np.testing.assert_allclose(paths[0], [[x1, h1], [np.tanh(.95*x1-.6*h1+.2), .85*h1+.15*x1]])
        np.testing.assert_allclose(paths[1, 0], [np.tanh(.1), 0])

    def test_normalized_recovery_preserves_overshoot_and_separation_growth(self):
        # Shadow moves up. The inward branch crosses it; the outward branch moves further away.
        scores = recovery(np.array([[1., 1.5], [.8, 1.6], [1.2, 1.9]]), .2)
        np.testing.assert_allclose(scores, [[0, 0, 0], [1.5, -1, -2.5]], atol=1e-14)

    def test_unit_input_covariance_for_white_response_and_delayed_copy(self):
        # x' = z and h' = x give independent unit-variance coordinates; |z_modal|²=(x²+h²)/4.
        self.assertAlmostEqual(linear_unit_rms(dict(g=0., b=0., alpha=1.), np.array([1, 1j])), np.sqrt(.5))


class FrozenDecisionTests(unittest.TestCase):
    CFG = dict(seed=19, perturbation=dict(replicates=8), inference=dict(
        bootstrap_resamples=100, family_alpha=.05, candidate_min_recovery=.1,
        asymmetry_advantage_margin=.1, component_noninferiority_margin=.1, equivalence_margin=.05))
    VALID = dict(stable_gain_matched=True, resonator_matched=True)

    @staticmethod
    def scores(r_in, r_out):
        return np.tile([r_in, r_out, r_out-r_in], (8,1))

    def test_large_asymmetry_due_to_poor_inward_recovery_cannot_pass(self):
        blocks = dict(candidate=self.scores(.25,.7), stable_gain_matched=self.scores(.45,.45),
                      resonator_matched=self.scores(.45,.45))
        outcome = infer(self.CFG, blocks, self.VALID, True)
        self.assertEqual(outcome['decision'], 'unresolved')
        self.assertGreater(outcome['contrasts']['stable_gain_matched']['asymmetry']['lower'], .1)
        blocks['candidate'] = self.scores(.45,.7)
        self.assertEqual(infer(self.CFG, blocks, self.VALID, True)['decision'], 'distinctive restoration supported')

    def test_equivalence_needs_a_valid_match_but_not_both(self):
        path = self.scores(.4,.45)
        blocks = dict(candidate=path, stable_gain_matched=path, resonator_matched=path)
        eligible = dict(stable_gain_matched=True,resonator_matched=False)
        outcome = infer(self.CFG, blocks, eligible, True)
        self.assertEqual(outcome['equivalent_controls'], ['stable_gain_matched'])
        self.assertEqual(outcome['decision'], 'measured response equivalent to a simpler control')
        self.assertEqual(infer(self.CFG, blocks, eligible, False)['decision'], 'inconclusive due to validity')
