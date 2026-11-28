import unittest

import numpy as np

from archetypal_dynamics.phase_rematch import response_gates, revised_step


class RematchTests(unittest.TestCase):
    original = (2., .5, .3, .5 + 0j)
    settings = dict(harmonics=5, offset_scale=.6, innovation_scale=4.)

    def setUp(self):
        self.twist = np.zeros((3, 11))
        self.angular = np.zeros((5, 11))
        self.radial = np.zeros((5, 11))
        self.coefficients = self.twist, self.angular, self.radial

    def step(self, z, xi):
        return revised_step(z, xi, self.original, self.coefficients, self.settings)

    def test_unforced_radial_law_and_cubic_twist(self):
        self.twist[:, 0] = [.2, .7, -1.1]
        self.angular[0, 0] = .1
        self.radial[0, 0] = -.1
        arrival = self.step([2, 2.4], 0)
        d = .6 * np.tanh(.2 / .6)
        np.testing.assert_allclose(np.abs(arrival), [2, 2.2], rtol=1e-14)
        np.testing.assert_allclose(np.angle(arrival), [.3, .3 + .2*d + .7*d**2 - 1.1*d**3], rtol=1e-14)

    def test_multiplicative_radius_at_origin_and_extreme_radius(self):
        self.radial[0, 0] = .07
        z = np.array([[-0. + 0j], [1e250]])
        xi = np.array([-3., 1.75])
        arrival = self.step(z, xi)
        expected = np.array([[1.], [5e249]]) * np.exp(.07 * 4 * np.tanh(xi / 4))
        self.assertTrue(np.isfinite(arrival).all() and (np.abs(arrival) > 0).all())
        np.testing.assert_allclose(np.abs(arrival), expected, rtol=1e-14)
        self.assertAlmostEqual(np.angle(self.step(complex(-0., -0.), 0)), .3)

    def test_smooth_increments_through_both_former_clip_points(self):
        self.angular[1, 0] = .4
        self.radial[2, 0] = -.2
        offsets = np.array([[-.4 - 1e-7, -.4 + 1e-7], [.4 - 1e-7, .4 + 1e-7]])
        z = 2 * (1 + offsets)
        xi = -1.75
        d = .6 * np.tanh(offsets / .6)
        v = 4 * np.tanh(xi / 4)
        forced, free = self.step(z, xi), self.step(z, 0)
        angular = np.angle(forced / free)
        radial = np.abs(forced) - np.abs(free)
        np.testing.assert_allclose(angular, .4 * v * d, atol=1e-14)
        np.testing.assert_allclose(radial, (2 + offsets) * np.expm1(-.2 * v * d**2), atol=1e-14)
        self.assertLess(np.max(np.abs(np.diff(angular))), 2e-7)
        self.assertLess(np.max(np.abs(np.diff(radial))), 2e-7)

    @unittest.skipUnless(np.finfo(np.longdouble).nmant > np.finfo(np.float64).nmant,
                         'longdouble is not wider on this platform')
    def test_wider_state_keeps_sub_float64_radius_offset(self):
        delta = np.longdouble(2) ** -54
        arrival = self.step(np.longdouble(2) + delta, np.longdouble(0))
        self.assertEqual(arrival.dtype, np.dtype(np.clongdouble))
        self.assertLess(abs(abs(arrival) - (2 + delta / 2)), delta / 8)

    def test_twist_gate_is_independent_and_includes_limit(self):
        errors = dict(twist=np.nextafter(.15, np.inf), angular=.04, radial=.03)
        self.assertEqual(response_gates(errors, .15), dict(twist=False, angular=True, radial=True))
        errors['twist'] = .15
        self.assertEqual(response_gates(errors, .15), dict(twist=True, angular=True, radial=True))
