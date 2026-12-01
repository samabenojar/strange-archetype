import unittest

import numpy as np

from archetypal_dynamics import lattice_motion_aware as aware
from archetypal_dynamics import lattice_registered_closure as registered
from archetypal_dynamics import lattice_support as support


class RegisteredClosureTests(unittest.TestCase):
    def test_recovers_integer_translations(self):
        rng = np.random.default_rng(184)
        cloud = rng.uniform(0, support.SIDE, size=(92, 2))
        offsets = np.array([(i % 8, (3 * i) % 8) for i in range(192)])
        points = (cloud[None, :, :] + offsets[:, None, :]) % support.SIDE
        expected = aware.frame_closure(np.tile(cloud, (8, 1))[None, :, :])[0]
        np.testing.assert_allclose(registered.registered_profile(points, 8), expected, atol=1e-12)

    def test_rejects_invalid_window_or_block(self):
        points = np.zeros((192, 92, 2))
        for window, size in ((points[:-1], 8), (points, 3)):
            with self.assertRaises(ValueError):
                registered.registered_profile(window, size)


class StudyAllocationTests(unittest.TestCase):
    def test_incomplete_panel_cannot_qualify(self):
        from archetypal_dynamics import lattice_registered_study as study
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            study.develop([])

    def test_weak_cases_cover_primary_persistence(self):
        from archetypal_dynamics import lattice_motion_benchmark as benchmark
        from archetypal_dynamics import lattice_registered_study as study
        weak = {case.name for (case, is_weak), _, _, _ in study.design() if is_weak}
        expected = {case.name for case in benchmark.CASES if case.primary and not case.genuine_gap}
        self.assertEqual(weak, expected)
