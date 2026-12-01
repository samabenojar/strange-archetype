import unittest

import numpy as np

from archetypal_dynamics import lattice_gap_absence as gap
from archetypal_dynamics import lattice_mechanism_return as comparison


class MechanismReturnTests(unittest.TestCase):
    def test_frozen_rule_distinguishes_persistence_from_a_coherence_gap(self):
        limits = comparison.checked_freeze()["limits"]
        points = np.zeros((comparison.FRAMES, 92, 2))
        static = comparison.score_clouds(points, limits, "movers")
        self.assertTrue(static["gates"]["early_present"])
        self.assertTrue(static["gates"]["late_present"])
        self.assertTrue(static["gates"]["shape_matches"])
        self.assertFalse(static["gates"]["gap_absent"])
        self.assertFalse(static["called"])

        middle = points[gap.GAP_START:gap.GAP_END]
        middle[:] = (np.arange(len(middle))[:, None, None] * np.array([3, 1])) % 48
        transported = comparison.score_clouds(points, limits, "movers")
        self.assertTrue(transported["called"])
        self.assertAlmostEqual(static["within_frame_gap_power"], transported["within_frame_gap_power"])
