import unittest

import numpy as np

from archetypal_dynamics.collective_role_mechanism_equivalence import MECHANISMS, pairings, simulate


class TestMechanismEquivalence(unittest.TestCase):
    def test_every_rule_replays_from_complete_state(self):
        draws = np.random.default_rng(1).random((8,100,2))
        learner = {"initial_action_value":0,"softmax_temperature":0.25,"learning_rate":0.1}
        for mechanism in MECHANISMS:
            actions, state = simulate(mechanism, draws, learner)
            first, cut = simulate(mechanism, draws[:,:40], learner)
            second, final = simulate(mechanism, draws[:,40:], learner, cut)
            np.testing.assert_array_equal(actions, np.concatenate([first,second],axis=1))
            np.testing.assert_array_equal(state, final)

    def test_pairings_counterbalance_roles(self):
        self.assertEqual(pairings(1,0), [[1,2],[0,3],[1,3],[0,2],[0,1],[2,3]])
