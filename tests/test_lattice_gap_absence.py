from itertools import combinations
import unittest

import numpy as np

from archetypal_dynamics import lattice_gap_absence as gap


class GapAbsenceTests(unittest.TestCase):
    def test_cross_frame_power_counts_only_lagged_unordered_pairs(self):
        # A half-period shift at axial frequency 2 flips three modes.
        # Compare the estimator with the exact dot products of the two
        # possible Fourier vectors, (1, 1, 1, 1) and (-1, 1, -1, -1).
        points = np.zeros((64, 92, 2))
        points[13:31, :, 0] = 12.0
        shifted = set(range(13, 31))
        products = [
            4 if (left in shifted) == (right in shifted) else -2
            for left, right in combinations(range(64), 2)
            if right - left >= 8
        ]
        self.assertAlmostEqual(gap.cross_frame_power(points), sum(products) / len(products))

    def test_misses_partition_same_blocks_into_exclusive_categories(self):
        records = [
            dict(early_power=2, late_power=2, shape_distance=2, within_frame=0, cross_frame=0),
            dict(early_power=2, late_power=2, shape_distance=0, within_frame=2, cross_frame=0),
            dict(early_power=2, late_power=2, shape_distance=2, within_frame=2, cross_frame=0),
            dict(early_power=2, late_power=2, shape_distance=0, within_frame=0, cross_frame=0),
        ]
        baseline = gap.score_path(records, "within_frame", 1, 1, 1)
        alternative = gap.score_path(records, "cross_frame", 1, 1, 1)
        self.assertEqual([baseline[k] for k in (
            "shape_only_misses", "power_only_misses", "both_misses", "joint_misses",
        )], [1, 1, 1, 3])
        self.assertEqual([alternative[k] for k in (
            "shape_only_misses", "power_only_misses", "both_misses", "joint_misses",
        )], [2, 0, 0, 2])
        self.assertEqual(alternative["shape_accepts"], baseline["shape_accepts"])
