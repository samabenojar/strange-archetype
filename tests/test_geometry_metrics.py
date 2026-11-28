import json
import math
import unittest

import numpy as np

from archetypal_dynamics.geometry_math import from_modal, to_modal
from archetypal_dynamics.geometry_metrics import (
    RadialReference,
    perturbations,
    return_curve,
    rotation,
)

TWO_PI = 2.0 * math.pi
Q = np.array([1.0 + 0.0j, 0.3 - 0.2j])
RADIUS = 1.0
RELAX = 0.8
OMEGA = 0.3
SAMPLES = 64


def circle(radius, count, phase0=0.0):
    return radius * np.exp(1j * (phase0 + TWO_PI * np.arange(count) / count))


def polar_advance(relax, omega=OMEGA, kappa=0.0, radius=RADIUS):
    """Closed-form radial relaxation r_t = R + relax**t (r_0 - R) with rotation omega.

    kappa > 0 makes the angular speed depend on the radial offset, so the time-matched phase
    difference against the unperturbed orbit accumulates.
    """

    def advance(start, n):
        z0 = to_modal(np.asarray(start, dtype=np.float64)[None, :], Q)[0]
        r = np.empty(n + 1)
        theta = np.empty(n + 1)
        r[0] = abs(z0)
        theta[0] = np.angle(z0)
        for t in range(n):
            r[t + 1] = radius + relax * (r[t] - radius)
            theta[t + 1] = theta[t] + omega + kappa * (r[t] - radius)
        return from_modal(r * np.exp(1j * theta), Q)

    return advance


def perturbation_cfg(steps=64, tail=16):
    return {
        "perturbation_phases": 8,
        "perturbation_scales": [0.05, 0.15],
        "recovery_steps": steps,
        "recovery_tail": tail,
        "recovery_ratio_max": 0.1,
        "radial_error_max": 1e-3,
    }


def reference_fixture():
    modal = circle(RADIUS, SAMPLES)
    states = from_modal(modal, Q)
    return modal, states, RadialReference(modal)


class RadialReferenceTests(unittest.TestCase):
    def test_circle_has_uniform_gap_and_zero_error(self):
        z = circle(2.0, 16)
        ref = RadialReference(z)
        self.assertAlmostEqual(ref.mean_radius, 2.0, places=12)
        self.assertAlmostEqual(ref.max_gap, TWO_PI / 16, places=12)
        np.testing.assert_allclose(ref.errors(z), 0.0, atol=1e-12)
        self.assertAlmostEqual(ref.relative_error(z), 0.0, places=12)
        np.testing.assert_allclose(
            ref.radius_at(np.linspace(-10.0, 10.0, 7)), 2.0, rtol=0, atol=1e-12
        )

    def test_single_sample_has_full_turn_gap(self):
        ref = RadialReference(np.array([0.5 + 0.0j]))
        self.assertAlmostEqual(ref.max_gap, TWO_PI, places=12)
        np.testing.assert_allclose(ref.radius_at(np.array([-3.0, 0.1, 3.0])), 0.5)

    def test_interpolation_is_linear_and_periodic(self):
        # Knots at -pi/2 (radius 1) and pi/2 (radius 3); the gap through pi carries the wrap.
        ref = RadialReference(np.array([-1j, 3j]))
        self.assertAlmostEqual(ref.max_gap, math.pi, places=12)
        np.testing.assert_allclose(ref.radius_at(np.array([-math.pi / 2, math.pi / 2])), [1.0, 3.0])
        np.testing.assert_allclose(
            ref.radius_at(np.array([math.pi / 4, 3 * math.pi / 4])), [2.5, 2.5], atol=1e-12
        )
        np.testing.assert_allclose(
            ref.radius_at(np.array([math.pi / 4 + TWO_PI, math.pi / 4 - TWO_PI])),
            [2.5, 2.5],
            atol=1e-12,
        )

    def test_duplicate_phases_are_averaged(self):
        z = np.array([1.0 + 0.0j, 3.0 + 0.0j, 2.0j])
        ref = RadialReference(z)
        self.assertAlmostEqual(ref.mean_radius, 2.0, places=12)
        self.assertAlmostEqual(float(ref.radius_at(0.0)), 2.0, places=12)
        self.assertAlmostEqual(ref.max_gap, 3 * math.pi / 2, places=12)

    def test_signed_errors_and_relative_error(self):
        ref = RadialReference(circle(1.0, 16))
        outer = 1.1 * circle(1.0, 16, phase0=0.2)
        inner = 0.9 * circle(1.0, 16, phase0=0.2)
        np.testing.assert_allclose(ref.errors(outer), 0.1, atol=1e-12)
        np.testing.assert_allclose(ref.errors(inner), -0.1, atol=1e-12)
        self.assertAlmostEqual(ref.relative_error(outer), 0.1, places=12)
        self.assertAlmostEqual(ref.relative_error(inner), 0.1, places=12)

    def test_rejects_invalid_reference_and_samples(self):
        for bad in ([], [np.nan + 0j], np.zeros(3), np.ones((2, 2))):
            with self.assertRaises(ValueError):
                RadialReference(bad)
        ref = RadialReference(circle(1.0, 8))
        with self.assertRaises(ValueError):
            ref.errors(np.array([np.inf + 0j]))
        with self.assertRaises(ValueError):
            ref.relative_error(np.array([], dtype=np.complex128))


class RotationTests(unittest.TestCase):
    def test_uniform_rotation_recovers_omega(self):
        t = np.arange(200)
        z = 0.7 * np.exp(1j * 0.3 * t)
        self.assertAlmostEqual(rotation(z), 0.3 / TWO_PI, places=12)

    def test_increment_just_below_pi_is_accepted(self):
        omega = math.pi - 1e-3
        z = np.exp(1j * omega * np.arange(50))
        self.assertAlmostEqual(rotation(z), omega / TWO_PI, places=12)

    def test_alias_and_invalid_series_raise(self):
        t = np.arange(50)
        with self.assertRaises(ValueError):
            rotation(np.exp(1j * 3.2 * t))  # principal increment is negative
        with self.assertRaises(ValueError):
            rotation(np.exp(-1j * 0.3 * t))  # sign reversal
        z = np.exp(1j * 0.3 * t)
        z[5] = 0.0
        with self.assertRaises(ValueError):
            rotation(z)
        z = np.exp(1j * 0.3 * t)
        z[3] = np.nan
        with self.assertRaises(ValueError):
            rotation(z)
        with self.assertRaises(ValueError):
            rotation(np.array([1.0 + 0.0j]))


class ReturnCurveTests(unittest.TestCase):
    def test_period_four_orbit_and_worst_block(self):
        k = np.arange(16)
        orbit = np.stack([np.cos(k * math.pi / 2), np.sin(k * math.pi / 2)], axis=-1)
        blocks = np.stack([orbit, 2.0 * orbit])
        curve = return_curve(blocks, 4)
        self.assertEqual(curve.shape, (4,))
        root2 = math.sqrt(2.0)
        # The doubled block dominates every lag, so the maximum must come from it.
        np.testing.assert_allclose(curve, [2 * root2, 4.0, 2 * root2, 0.0], atol=1e-12)

    def test_rejects_bad_horizon_and_shape(self):
        with self.assertRaises(ValueError):
            return_curve(np.zeros((4, 2)), 4)
        with self.assertRaises(ValueError):
            return_curve(np.zeros((4, 2)), 0)
        with self.assertRaises(ValueError):
            return_curve(np.zeros((4, 3)), 1)
        bad = np.zeros((4, 2))
        bad[1, 0] = np.inf
        with self.assertRaises(ValueError):
            return_curve(bad, 1)


class PerturbationTests(unittest.TestCase):
    def test_contracting_radial_perturbations_have_exact_errors_and_zero_phase(self):
        modal, states, ref = reference_fixture()
        cfg = perturbation_cfg()
        records, traj, errors, phases = perturbations(
            states, modal, ref, Q, cfg, polar_advance(RELAX)
        )
        self.assertEqual(len(records), 32)
        self.assertEqual(traj.shape, (32, 65, 2))
        self.assertEqual(errors.shape, (32, 65))
        self.assertEqual(phases.shape, (32, 65))

        t = np.arange(65)
        target = np.angle(np.exp(1j * TWO_PI * np.arange(8) / 8))
        for index, record in enumerate(records):
            k, scale_index, sign = index // 4, (index // 2) % 2, (1.0 if index % 2 == 0 else -1.0)
            scale = cfg["perturbation_scales"][scale_index]
            self.assertAlmostEqual(record["phase"], float(target[k]), places=12)
            self.assertEqual(record["direction"], "add" if sign > 0 else "subtract")
            self.assertEqual(record["scale"], scale)
            np.testing.assert_allclose(errors[index], sign * scale * RADIUS * RELAX**t, atol=1e-10)
            np.testing.assert_allclose(phases[index], 0.0, atol=1e-9)

            tail_errors = RELAX ** np.arange(49, 65)
            expected_ratio = math.sqrt(float(np.mean(tail_errors**2)))
            self.assertTrue(record["valid"])
            self.assertTrue(record["passed"])
            self.assertEqual(record["reason"], "recovered")
            self.assertAlmostEqual(record["initial_error"], scale, places=12)
            self.assertAlmostEqual(record["ratio"], expected_ratio, places=12)
            self.assertAlmostEqual(record["phase_end"], 0.0, places=9)

        json.dumps(records, allow_nan=False)

    def test_persistent_radial_offset_fails_and_reports_both_conditions(self):
        modal, states, ref = reference_fixture()
        records, _, _, _ = perturbations(
            states, modal, ref, Q, perturbation_cfg(), polar_advance(1.0)
        )
        for record in records:
            self.assertTrue(record["valid"])
            self.assertFalse(record["passed"])
            self.assertAlmostEqual(record["ratio"], 1.0, places=12)
            self.assertIn("recovery_ratio_max", record["reason"])
            self.assertIn("radial_error_max", record["reason"])

    def test_non_finite_trajectories_are_invalid_not_failed(self):
        modal, states, ref = reference_fixture()
        base = polar_advance(RELAX)

        def advance(start, n):
            if np.linalg.norm(to_modal(np.asarray(start)[None, :], Q)[0]) > RADIUS + 1e-9:
                return np.full((n + 1, 2), np.nan)
            return base(start, n)

        records, traj, errors, phases = perturbations(
            states, modal, ref, Q, perturbation_cfg(), advance
        )
        for record in records:
            if record["direction"] == "add":
                self.assertFalse(record["valid"])
                self.assertIsNone(record["passed"])
                self.assertIsNone(record["initial_error"])
                self.assertEqual(record["reason"], "non-finite perturbed trajectory")
            else:
                self.assertTrue(record["valid"])
                self.assertTrue(record["passed"])
        json.dumps(records, allow_nan=False)

    def test_initial_error_below_half_displacement_is_inconclusive(self):
        # Two samples per phase: radius 1.0 (first, so selected) and 1.2. The fitted reference
        # sits at 1.1, so adding 15% (displacement 0.15) leaves initial error 0.05 < 0.075.
        base_modal = circle(1.0, SAMPLES)
        modal = np.empty(2 * SAMPLES, dtype=np.complex128)
        modal[0::2] = base_modal
        modal[1::2] = 1.2 * base_modal
        ref = RadialReference(modal)
        states = from_modal(modal, Q)
        records, _, _, _ = perturbations(
            states, modal, ref, Q, perturbation_cfg(), polar_advance(RELAX)
        )
        for record in records:
            if record["direction"] == "add" and record["scale"] == 0.15:
                self.assertFalse(record["valid"])
                self.assertIsNone(record["passed"])
                self.assertIn("half the designated displacement", record["reason"])
            else:
                self.assertTrue(record["valid"])

    def test_time_matched_phase_difference_matches_closed_form(self):
        # Angular speed depends on radial offset: phase(t) = kappa * delta * (1 - relax**t) / (1 - relax).
        kappa = 0.5
        modal, states, ref = reference_fixture()
        records, _, _, phases = perturbations(
            states, modal, ref, Q, perturbation_cfg(), polar_advance(RELAX, kappa=kappa)
        )
        t = np.arange(65)
        for index, record in enumerate(records):
            sign = 1.0 if record["direction"] == "add" else -1.0
            delta = sign * record["scale"] * RADIUS
            expected = kappa * delta * (1.0 - RELAX**t) / (1.0 - RELAX)
            np.testing.assert_allclose(phases[index], expected, atol=1e-9)
            self.assertAlmostEqual(record["phase_end"], float(expected[-1]), places=9)

    def test_accepts_any_reference_exposing_errors_and_mean_radius(self):
        class DiscreteReference:
            mean_radius = RADIUS

            @staticmethod
            def errors(z):
                return np.abs(np.abs(np.asarray(z)) - RADIUS)

        modal, states, _ = reference_fixture()
        records, _, errors, _ = perturbations(
            states, modal, DiscreteReference(), Q, perturbation_cfg(), polar_advance(RELAX)
        )
        self.assertEqual(len(records), 32)
        self.assertTrue(np.all(errors[np.isfinite(errors)] >= 0.0))
        for record in records:
            self.assertTrue(record["valid"])
            self.assertTrue(record["passed"])

    def test_rejects_invalid_configuration(self):
        modal, states, ref = reference_fixture()
        advance = polar_advance(RELAX)
        bad_cfgs = [
            {**perturbation_cfg(), "recovery_tail": 65 + 1},
            {**perturbation_cfg(), "perturbation_scales": []},
            {**perturbation_cfg(), "perturbation_scales": [0.0]},
            {**perturbation_cfg(), "recovery_steps": 0},
            {k: v for k, v in perturbation_cfg().items() if k != "radial_error_max"},
        ]
        for cfg in bad_cfgs:
            with self.assertRaises(ValueError):
                perturbations(states, modal, ref, Q, cfg, advance)

    def test_rejects_advance_with_wrong_shape(self):
        modal, states, ref = reference_fixture()
        with self.assertRaises(ValueError):
            perturbations(
                states,
                modal,
                ref,
                Q,
                perturbation_cfg(),
                lambda start, n: np.zeros((n, 2)),
            )


if __name__ == "__main__":
    unittest.main()
