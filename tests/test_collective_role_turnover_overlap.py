import unittest

import numpy as np

from archetypal_dynamics.collective_role_turnover_overlap import (
    block_scores, interval, reset_sites, retained_sites, schedules,
)


class TestTurnoverOverlap(unittest.TestCase):
    def test_placements_wrap_and_balance_founder_roles(self):
        for count in (2, 4, 8, 16):
            for layout in ("cluster", "spread"):
                sites = retained_sites(32, count, layout, 31)
                self.assertEqual(len(set(sites)), count)
                self.assertEqual(int(sum(sites % 2)), count // 2)
                self.assertEqual(sites[0], 31)
        self.assertEqual(retained_sites(32, 2, "spread", 31).tolist(), [31, 16])

    def test_every_founder_is_replaced_once_and_final_reset_erases(self):
        conditions = [("early_reset", 0), ("late_reset", 0), ("sequential", 0), ("cluster", 4)]
        config = {"sites": 32, "sequential_spacing": 8, "handoff_sweeps": 32}
        schedule, first, last = schedules([17], np.arange(32)[None], conditions, config, 50)
        self.assertEqual((first, last), (216, 248))
        self.assertEqual((schedule[0, 3] == last).sum(), 4)
        self.assertEqual(sorted(schedule[0, 2]), list(range(0, 249, 8)))
        values = np.ones((1, 2, 4, 32, 2))
        for sweep in range(last + 1):
            reset_sites(values, schedule, sweep)
            if sweep == first:
                self.assertEqual(values[0, 0, 3, :, 0].sum(), 4)
        self.assertFalse(values.any())

    def test_independent_rediscovery_and_ceiling_uncertainty(self):
        labels = np.array([[0, 1], [1, 0], [0, 1]])
        final = np.array([[0, 0], [1, 0], [-1, -1]])
        np.testing.assert_array_equal(block_scores(labels, final), [0, 0.5, 0])
        lower, upper = interval(0.5, 100, 5, 0.05, 0.5)
        self.assertLess(lower, 0.5)
        self.assertEqual(upper, 0.5)
