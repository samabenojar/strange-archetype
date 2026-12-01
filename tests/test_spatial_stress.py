import unittest

import numpy as np

from archetypal_dynamics.spatial_coverage import observation_times
from archetypal_dynamics.spatial_labelled import Density
from archetypal_dynamics.spatial_stress import ScaledIntensity, observe
from archetypal_dynamics.spatial_support_calibration import shape_law


class ConnectedStressTests(unittest.TestCase):
    def test_scaling_preserves_uniform_baseline_and_broadcasts_by_trajectory(self):
        law = shape_law("two_dimensional", True)
        density = Density(law, 48)
        points = np.zeros((2, 4, 2))
        scaled = ScaledIntensity(density, np.array([0.8, 1.0]))
        weights = scaled.weights(points)
        np.testing.assert_allclose(weights[0], 1 + 0.8 * (density.weights(points)[0] - 1))
        np.testing.assert_allclose(weights[1], density.weights(points)[1])

    def test_switches_do_not_replace_continuous_points(self):
        settings = {"side": 48, "count": 9, "wash_in": 4, "frames": 4, "cadence": 2,
                    "min_intensity": 0.8, "intensity_carry": 0.5}
        times = observation_times(4, 4, 4, 2)
        first = shape_law("two_dimensional", True)
        second = shape_law("two_dimensional", True, np.pi)
        clouds = observe((first, second, first, second), "continuous", times, 3, settings,
                         np.random.default_rng(217), step=0)
        self.assertEqual(clouds.shape, (3, 16, 9, 2))
        np.testing.assert_array_equal(clouds, np.repeat(clouds[:, :1], 16, axis=1))

    def test_drifting_lattice_control_keeps_fixed_relative_coordinates(self):
        settings = {"side": 48, "count": 9, "wash_in": 4, "frames": 4, "cadence": 2}
        times = observation_times(4, 4, 4, 2)
        law = shape_law("two_dimensional", True)
        clouds = observe((law,) * 4, "lattice", times, 3, settings, np.random.default_rng(217),
                         step=0.1, fixed="drifting_fixed_cloud")
        self.assertEqual(clouds.shape, (3, 16, 9, 2))
        relative = (clouds - clouds[:, :, :1]) % 48
        np.testing.assert_array_equal(relative, np.repeat(relative[:, :1], 16, axis=1))
