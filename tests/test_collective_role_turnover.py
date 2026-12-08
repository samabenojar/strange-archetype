import json
import unittest

import numpy as np

from archetypal_dynamics.collective_role_frustration import update_encounter
from archetypal_dynamics.collective_role_turnover import (
    PARENT, classify, prepare_copies, replacement, snapshot, summarize,
)


class TestCollectiveRoleTurnover(unittest.TestCase):
    def test_distinct_conventions_require_full_stable_preference(self):
        pattern = np.array([[[3., 0.], [0., 3.]] * 4])
        self.assertEqual(snapshot(pattern).item(), 0)
        self.assertEqual(snapshot(pattern[..., ::-1]).item(), 1)
        pattern[0, 0] = 0.
        self.assertEqual(snapshot(pattern).item(), -1)
        self.assertEqual(classify(np.array([0] * 8 + [-1, 0] + [0] * 10), 10, .9), 0)
        self.assertEqual(classify(np.array([0] * 19 + [1]), 10, .9), -1)

    def test_zero_state_replacement_and_intact_preservation(self):
        states = np.ones((2, 4, 2))
        q, orders, _ = prepare_copies(states, [2, 3], 21)
        for i in range(4):
            replacement(q, orders, i)
            for b in range(2):
                self.assertTrue((q[b, :, 0, orders[b, i]] == 0).all())
            self.assertTrue((q[:, :, 2] == 1).all())
            self.assertTrue((q[:, :, 1] == (i < 3)).all())
        self.assertFalse(q[:, :, 0].any())

    def test_exact_action_mirror_and_success(self):
        learner = json.loads(PARENT.read_text())["learner"]
        rng = np.random.default_rng(72)
        values = rng.normal(size=(3, 1, 8, 2))
        mirrors = values[..., ::-1].copy()
        rules = np.zeros((3, 1, 8), bool)
        for _ in range(100):
            edges = rng.integers(8, size=3)
            draws = rng.random((2, 3, 1))
            success = update_encounter(values, rules, edges, draws, learner)
            mirrored = update_encounter(mirrors, rules, edges, 1 - draws, learner)
            np.testing.assert_array_equal(success, mirrored)
            np.testing.assert_array_equal(values[..., ::-1], mirrors)

    def test_independent_resolving_and_inherited_orientation(self):
        def arm(final):
            return {"final_orientations": final, "late_production": [1, 1], "late_preferred_B": [.5, .5],
                    "post_first_qualified_sweep": [64, 64]}
        rows = [{"donor_copy_orientations": [1, 0], "arms": {
            "gradual": arm([1, 0]), "simultaneous": arm([0, 0]), "intact": arm([1, 0])}}] * 4
        summary = summarize(rows, {"bootstrap_draws": 100}, 1)
        self.assertEqual(summary["retention_difference"][0], .5)
        self.assertEqual(summary["excess_over_rediscovery"][0], .5)
        for r in rows:
            r["arms"]["gradual"] = arm([1, 1])
            r["arms"]["simultaneous"] = arm([-1, -1])
        summary = summarize(rows, {"bootstrap_draws": 100}, 1)
        self.assertEqual(summary["retention_difference"][0], .5)
        self.assertEqual(summary["excess_over_rediscovery"][0], 0)
