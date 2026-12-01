import unittest

import numpy as np

from archetypal_dynamics.spatial_coverage import observation_times


class SpatialCoverageTests(unittest.TestCase):
    def test_observation_schedule(self):
        times = observation_times(epochs=4, wash_in=256, frames=64, cadence=8)
        self.assertEqual(tuple(map(len, times)), (64, 64, 64, 64))
        self.assertEqual([(row[0], row[-1]) for row in times],
                         [(256, 760), (1024, 1528), (1792, 2296), (2560, 3064)])
        for row in times:
            self.assertTrue(np.all(np.diff(row) == 8))

    def test_fixed_identity_priority_and_sparse_window(self):
        from archetypal_dynamics.spatial_coverage import measure_trajectory

        priority = np.array([3, 0, 2, 1])
        observations = [
            (np.array(ids), np.array([[identity, 0] for identity in ids]))
            for ids in ([0, 1, 2, 3], [3, 1, 0], [0, 2], [0, 1, 2, 3], [0, 2])
        ]
        settings = {"lags": [1], "batches": 2}
        result = measure_trajectory(observations, priority, np.array([[0, 1], [2, 3]]),
                                    3, 48, settings, duration=5)
        self.assertEqual(result["counts"], [4, 3, 2, 4, 2])
        complete, sparse = result["epochs"]
        self.assertEqual(complete["selected_ids"], [[1, 3, 2], [1, 3, 0]])
        self.assertTrue(complete["count_eligible"])
        self.assertFalse(sparse["count_eligible"])
        self.assertEqual(sparse["selected_ids"], [None, [1, 3, 2]])
        self.assertIsNone(sparse["dependence"])

    def test_constant_coordinate_is_undefined(self):
        from archetypal_dynamics.spatial_coverage import epoch_summary, trajectory_maxima

        epoch = epoch_summary(np.ones((4, 3)), {"lags": [1], "batches": 2})
        self.assertEqual(trajectory_maxima([epoch]), [None, None, None])

    def test_gate_requires_24_and_treats_ties_as_covered(self):
        from archetypal_dynamics.spatial_coverage import coverage_decision

        def decision(values):
            runs = [{"maxima": [value, 1, 1], "epochs": [{"count_eligible": True}]}
                    for value in values]
            return coverage_decision(runs, [1, 1, 1], minimum=24)

        self.assertTrue(decision([1] * 24 + [2] * 8)["passed"])
        self.assertFalse(decision([1] * 23 + [2] * 9)["passed"])
        unresolved = decision([1] * 31 + [None])
        self.assertFalse(unresolved["passed"])
        self.assertEqual(unresolved["undefined"], [1, 0, 0])
