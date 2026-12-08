import unittest
import numpy as np

from archetypal_dynamics.tradeoff_driven_specialization import finished, measurements


class TradeoffTests(unittest.TestCase):
    def test_label_symmetry_and_stable_roles(self):
        actions = np.broadcast_to([[0,2],[0,2]],(1000,2,2)).transpose(1,0,2)
        config = {"windows_1_indexed_inclusive":[[801,900],[901,1000]],
                  "minimum_assigned_action_fraction_inclusive":0.8}
        np.testing.assert_array_equal(finished(actions),finished(2-actions))
        np.testing.assert_array_equal(measurements(actions,config)[0,:3],[1,1,1])

    def test_rewiring_preserves_roles_and_changes_pairing(self):
        actions = np.broadcast_to([[0,2],[2,0]],(1000,2,2)).transpose(1,0,2)
        config = {"windows_1_indexed_inclusive":[[801,900],[901,1000]],
                  "minimum_assigned_action_fraction_inclusive":0.8}
        np.testing.assert_array_equal(measurements(actions,config)[0,:3],[1,1,0])
