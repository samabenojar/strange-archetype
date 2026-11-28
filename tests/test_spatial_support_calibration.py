import unittest

import numpy as np

from archetypal_dynamics.spatial_labelled import observe
from archetypal_dynamics.spatial_support_calibration import SupportCorrection, estimate_gain, shape_law


class SpatialSupportCalibrationTests(unittest.TestCase):
    def test_gain_fit_recovers_each_planted_coordinate(self):
        offset = np.array([0.01, -0.01, 0.02])
        gains = np.array([1.1, 1.3, 1.2])
        training = []
        for coordinate in range(3):
            for value in (0.01, -0.02):
                oracle = np.zeros(3)
                oracle[coordinate] = value
                training.append({"coordinate": coordinate, "mean": oracle / gains + offset, "oracle": oracle})
        fit = estimate_gain(training, offset)
        np.testing.assert_allclose(fit, gains)
        correction = SupportCorrection(offset, fit)
        values = np.array([0.04, 0.03, -0.05])
        np.testing.assert_allclose(correction.apply(values / gains + offset, "lattice"), values)
        np.testing.assert_array_equal(correction.apply(values, "continuous"), values)

    def test_switch_changes_target_after_boundary_without_reset(self):
        config = {"side": 48, "count": 92, "motion_step": 0.5, "turnover_attempt": 0.2}
        a = shape_law("two_dimensional", True)
        b = shape_law("two_dimensional", True, np.pi)
        for support in ("lattice", "continuous"):
            rng = lambda: np.random.default_rng(251)
            motion = support == "continuous"
            stationary, *_ = observe(a, a, support, range(64), 4, config, rng(),
                                    motion=motion, turnover=not motion)
            switched, *_ = observe(a, a, support, range(64), 4, config, rng(),
                                  motion=motion, turnover=not motion, schedule={16: b})
            np.testing.assert_array_equal(stationary[:, :17], switched[:, :17])
            self.assertFalse(np.array_equal(stationary[:, 17:], switched[:, 17:]))


if __name__ == "__main__":
    unittest.main()
