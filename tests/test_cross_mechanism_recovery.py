import unittest
import numpy as np

from archetypal_dynamics.cross_mechanism_recovery import outcome


class RecoveryTests(unittest.TestCase):
    def test_outcome_distinguishes_early_conflict_from_late_recovery(self):
        data = np.broadcast_to([0,1],(6,1000,2)).copy()
        data[:2,:25,1] = 0
        measurement = {"windows_1_indexed_inclusive":[[801,900],[901,1000]],
                       "minimum_assigned_action_fraction_inclusive":0.8}
        np.testing.assert_array_equal(outcome(data,measurement)[0],[[0,1,1,1],[1,1,1,1],[1,1,1,1]])
