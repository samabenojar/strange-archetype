import unittest

import numpy as np

from archetypal_dynamics import lattice_bispectrum as bispectrum
from archetypal_dynamics.spatial_feasibility import dependence, stress_observation
from archetypal_dynamics.spatial_mechanisms import PeriodicCrowding, lattice_observations, mover_observations


class SpatialFeasibilityTests(unittest.TestCase):
    def test_periodic_neighbor_counts_match_direct_distances(self):
        rng = np.random.default_rng(142)
        points = np.vstack((rng.uniform(0, 48, (461, 2)), [[0, 0], [47, 0], [46, 0]]))
        delta = points[:, None] - points
        delta -= 48 * np.rint(delta / 48)
        expected = ((delta**2).sum(axis=2) <= 4).sum(axis=1) - 1
        np.testing.assert_array_equal(PeriodicCrowding(48, 2).counts(points), expected)

    def test_lattice_zero_rates_preserve_initial_state(self):
        rates = dict.fromkeys(("spontaneous", "excitation", "active_exit", "recovery"), 0)
        frames = list(lattice_observations(8, 13, 6, rates, np.random.default_rng(143)))
        for ids, coordinates in frames:
            self.assertEqual(len(ids), 13)
            np.testing.assert_array_equal(ids, frames[0][0])
            np.testing.assert_array_equal(coordinates @ [8, 1], ids)

    def test_movers_constant_velocity_across_boundary(self):
        settings = {
            "dt": 0.05, "sensing_radius": 2, "adaptation_time": 2,
            "min_speed": 2, "max_speed": 2, "crowding_half_speed": 2,
            "rotation_diffusion": 0,
        }
        rng = np.random.default_rng(145)
        start = rng.uniform(0, 48, (10, 2))
        heading = rng.uniform(0, 2 * np.pi, 10)
        direction = np.column_stack((np.cos(heading), np.sin(heading)))
        for refine in (False, True):
            frames = list(mover_observations(48, 10, 3, settings, np.random.default_rng(145), refine=refine))
            for time, (points, speed) in enumerate(frames):
                np.testing.assert_allclose(points, (start + time * 2 * direction) % 48, atol=1e-12)
                self.assertEqual(speed, 2)

    def test_retained_cloud_keeps_profile_despite_drift(self):
        sites = np.indices((48, 48)).reshape(2, -1).T
        law = bispectrum.panel_law("axial", holdout=True)
        for lattice in (True, False):
            profiles = stress_observation(law, lattice, sites, 92, 16, 48, 1, np.random.default_rng(144))
            np.testing.assert_allclose(profiles, np.broadcast_to(profiles[0], profiles.shape), atol=1e-14)
            self.assertIsNone(dependence(profiles[:, 0], {"lags": [1], "batches": 8})["variance_inflation"])


if __name__ == "__main__":
    unittest.main()
