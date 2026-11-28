from __future__ import annotations

import cmath
import json
import math
import unittest
from fractions import Fraction
from pathlib import Path

import numpy as np

from archetypal_dynamics import geometry_math as gm

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "experiments" / "001d-geometry" / "config.json"
CFG = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
B = CFG["b"]
ALPHA = CFG["alpha"]
D_OFFSET = 1.0 - ALPHA
G_STAR_EXACT = Fraction(91, 85)
LONGDOUBLE_IS_EXTENDED = np.finfo(np.longdouble).eps < np.finfo(np.float64).eps


def _jacobian(g: float, cfg: dict = CFG) -> np.ndarray:
    return np.array([[g, -cfg["b"]], [cfg["alpha"], 1.0 - cfg["alpha"]]])


def _fixed_point(g: float) -> float:
    """Non-zero fixed point x = tanh((g - b) x), located by bisection on (0.1, 1)."""
    lo, hi = 0.1, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if math.tanh((g - B) * mid) - mid > 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


class CriticalGainTests(unittest.TestCase):
    def test_matches_exact_fraction(self) -> None:
        self.assertAlmostEqual(float(gm.critical_gain(CFG)), float(G_STAR_EXACT), delta=1e-15)

    def test_determinant_is_one_at_critical_gain(self) -> None:
        g = float(gm.critical_gain(CFG))
        self.assertAlmostEqual(g * D_OFFSET + ALPHA * B, 1.0, delta=1e-15)

    @unittest.skipUnless(LONGDOUBLE_IS_EXTENDED, "longdouble is not wider than float64 here")
    def test_longdouble_matches_exact_fraction(self) -> None:
        g = gm.critical_gain(CFG, np.longdouble)
        self.assertIs(type(g), np.longdouble)
        exact = np.longdouble(91) / np.longdouble(85)
        self.assertLess(abs(g - exact), np.longdouble("1e-17"))


class EigenvalueTests(unittest.TestCase):
    def test_sum_and_product_match_trace_and_determinant(self) -> None:
        g = 1.2
        ev = gm.eigenvalues(g, CFG)
        self.assertAlmostEqual(complex(ev.sum()).real, g + D_OFFSET, delta=1e-14)
        self.assertAlmostEqual(complex(ev.sum()).imag, 0.0, delta=1e-14)
        self.assertAlmostEqual(complex(ev.prod()).real, g * D_OFFSET + ALPHA * B, delta=1e-14)

    def test_matches_numpy_spectrum(self) -> None:
        g = 1.2
        ours = np.sort_complex(gm.eigenvalues(g, CFG))
        ref = np.sort_complex(np.linalg.eigvals(_jacobian(g)))
        np.testing.assert_allclose(ours, ref, atol=1e-14)

    def test_first_eigenvalue_has_positive_imaginary_part(self) -> None:
        self.assertGreater(gm.eigenvalues(1.2, CFG)[0].imag, 0.0)

    def test_unit_circle_at_critical_gain_with_theta(self) -> None:
        g = float(gm.critical_gain(CFG))
        lam = gm.eigenvalues(g, CFG)[0]
        trace = g + D_OFFSET
        theta = math.acos(trace / 2.0)
        self.assertAlmostEqual(abs(lam), 1.0, delta=1e-12)
        self.assertLess(abs(lam - cmath.exp(1j * theta)), 1e-12)


class ModalTests(unittest.TestCase):
    def test_basis_is_eigenvector_with_unit_first_component(self) -> None:
        g = 1.2
        q = gm.modal_basis(g, CFG)
        lam = gm.eigenvalues(g, CFG)[0]
        self.assertEqual(q[0], 1.0 + 0.0j)
        np.testing.assert_allclose(_jacobian(g) @ q, lam * q, atol=1e-12)

    def test_projection_coefficients_match_analytic_formula(self) -> None:
        g = float(gm.critical_gain(CFG))
        q = gm.modal_basis(g, CFG)
        a = q[1].real
        c = -q[1].imag
        self.assertGreater(c, 0.0)
        p1 = gm.to_modal(np.array([1.0, 0.0]), q)
        p2 = gm.to_modal(np.array([0.0, 1.0]), q)
        self.assertAlmostEqual(complex(p1).real, 0.5, delta=1e-12)
        self.assertAlmostEqual(complex(p1).imag, -a / (2.0 * c), delta=1e-12)
        self.assertAlmostEqual(complex(p2).real, 0.0, delta=1e-12)
        self.assertAlmostEqual(complex(p2).imag, 1.0 / (2.0 * c), delta=1e-12)

    def test_round_trip_modal_coordinates(self) -> None:
        q = gm.modal_basis(1.2, CFG)
        z = np.array([0.3 - 0.1j, -0.7 + 0.2j, 0.05 + 0.4j])
        np.testing.assert_allclose(gm.to_modal(gm.from_modal(z, q), q), z, atol=1e-12)

    def test_from_modal_matches_definition(self) -> None:
        q = gm.modal_basis(1.2, CFG)
        z = np.array([0.4 + 0.25j])
        out = gm.from_modal(z, q)
        self.assertEqual(out.shape, (1, 2))
        for k in range(2):
            expected = q[k] * z[0] + np.conj(q[k]) * np.conj(z[0])
            self.assertAlmostEqual(out[0, k], expected.real, delta=1e-14)
            self.assertAlmostEqual(expected.imag, 0.0, delta=1e-14)

    def test_to_modal_preserves_leading_shape(self) -> None:
        q = gm.modal_basis(1.2, CFG)
        states = np.zeros((4, 5, 2))
        self.assertEqual(gm.to_modal(states, q).shape, (4, 5))

    def test_real_gain_has_no_modal_basis(self) -> None:
        with self.assertRaises(ValueError):
            gm.modal_basis(0.2, CFG)


class EvolveTests(unittest.TestCase):
    def test_float_path_matches_explicit_loop(self) -> None:
        g = 1.2
        start = (0.3, -0.2)
        n = 120
        traj = gm.evolve(start, n, g, CFG)
        self.assertEqual(traj.shape, (n + 1, 2))
        x, h = start
        expected = [(x, h)]
        for _ in range(n):
            x, h = math.tanh(g * x - B * h), (1.0 - ALPHA) * h + ALPHA * x
            expected.append((x, h))
        np.testing.assert_allclose(traj, np.array(expected), atol=1e-14, rtol=0.0)

    def test_zero_steps_returns_start(self) -> None:
        traj = gm.evolve((0.3, -0.2), 0, 1.2, CFG)
        np.testing.assert_array_equal(traj, np.array([[0.3, -0.2]]))

    @unittest.skipUnless(LONGDOUBLE_IS_EXTENDED, "longdouble is not wider than float64 here")
    def test_longdouble_path_agrees_with_float_path_short_horizon(self) -> None:
        start = (0.3, -0.2)
        f64 = gm.evolve(start, 50, 1.2, CFG)
        ld = gm.evolve(start, 50, 1.2, CFG, dtype=np.longdouble)
        self.assertEqual(ld.dtype, np.longdouble)
        self.assertLess(float(np.max(np.abs(ld.astype(np.float64) - f64))), 1e-10)

    def test_rejects_unsupported_dtype(self) -> None:
        with self.assertRaises(ValueError):
            gm.evolve((0.3, -0.2), 5, 1.2, CFG, dtype=np.float32)


class NormalFormTests(unittest.TestCase):
    def setUp(self) -> None:
        self.nf = gm.normal_form(CFG)
        self.g = float(gm.critical_gain(CFG))
        self.trace = self.g + D_OFFSET
        self.theta = math.acos(self.trace / 2.0)

    def test_crossing_geometry(self) -> None:
        self.assertAlmostEqual(self.nf["critical_gain"], float(G_STAR_EXACT), delta=1e-14)
        self.assertAlmostEqual(self.nf["theta"], self.theta, delta=1e-14)
        self.assertGreater(self.nf["theta"], 0.0)
        self.assertLess(self.nf["theta"], math.pi / 2.0)
        self.assertAlmostEqual(self.nf["transversality"], 0.425, delta=1e-14)

    def test_transversality_matches_finite_difference(self) -> None:
        h = 1e-6
        radius_plus = abs(gm.eigenvalues(self.g + h, CFG)[0])
        radius_minus = abs(gm.eigenvalues(self.g - h, CFG)[0])
        self.assertAlmostEqual((radius_plus - radius_minus) / (2.0 * h), 0.425, delta=1e-6)

    def test_lyapunov_coefficient_is_minus_half(self) -> None:
        self.assertAlmostEqual(self.nf["lyapunov"], -0.5, delta=1e-12)

    def test_cubic_matches_formula(self) -> None:
        lam = gm.eigenvalues(self.g, CFG)[0]
        q = gm.modal_basis(self.g, CFG)
        p1 = 0.5 - 1j * q[1].real / (2.0 * (-q[1].imag))
        cubic = complex(*self.nf["cubic"])
        self.assertLess(abs(cubic - (-p1 * lam * lam * np.conj(lam))), 1e-12)

    def test_resonance_distances(self) -> None:
        expected = [abs(cmath.exp(1j * k * self.theta) - 1.0) for k in (1, 2, 3, 4)]
        np.testing.assert_allclose(self.nf["resonance_distances"], expected, atol=1e-12)
        self.assertTrue(all(value > 0.0 for value in expected))

    def test_statuses(self) -> None:
        self.assertEqual(self.nf["crossing_status"], "transverse")
        self.assertEqual(self.nf["nonresonance_status"], "strong_nonresonant")
        self.assertEqual(self.nf["nondegeneracy_status"], "supercritical")
        self.assertEqual(self.nf["status"], "nondegenerate_supercritical")

    def test_projection_and_eigenvector_entries_are_pairs(self) -> None:
        q = np.array([complex(*entry) for entry in self.nf["eigenvector"]])
        p = np.array([complex(*entry) for entry in self.nf["projection"]])
        self.assertAlmostEqual(complex(p @ q), 1.0, delta=1e-12)
        self.assertAlmostEqual(abs(complex(p @ np.conj(q))), 0.0, delta=1e-12)

    def test_json_serialisable_without_nan(self) -> None:
        json.dumps(self.nf, allow_nan=False)

    def test_real_eigenvalues_are_invalid(self) -> None:
        nf = gm.normal_form(dict(CFG, b=0.0))
        self.assertEqual(nf["status"], "invalid")
        self.assertIsNone(nf["theta"])
        json.dumps(nf, allow_nan=False)


class RefineOrbitTests(unittest.TestCase):
    G = 1.8

    def setUp(self) -> None:
        self.x_star = _fixed_point(self.G)
        self.s = 1.0 - self.x_star**2
        self.radius_fixed = math.sqrt(self.s * (self.G * D_OFFSET + ALPHA * B))

    def test_fixed_point_refines_and_is_stable(self) -> None:
        start = (self.x_star + 1e-4, self.x_star - 2e-4)
        out = gm.refine_orbit(start, 1, self.G, CFG)
        self.assertTrue(out["valid"])
        self.assertEqual(out["reason"], "ok")
        self.assertLessEqual(out["residual"], CFG["orbit_residual_max"])
        self.assertLessEqual(out["newton_steps"], gm.NEWTON_MAX_STEPS)
        self.assertEqual(out["least_period"], 1)
        self.assertAlmostEqual(out["state"][0], self.x_star, delta=1e-9)
        self.assertAlmostEqual(out["state"][1], self.x_star, delta=1e-9)
        self.assertTrue(out["stable"])
        self.assertAlmostEqual(out["multiplier_radius"], self.radius_fixed, delta=1e-12)

    def test_multipliers_match_analytic_jacobian_trace_and_determinant(self) -> None:
        out = gm.refine_orbit((self.x_star, self.x_star), 1, self.G, CFG)
        mult = np.array([complex(*m) for m in out["multipliers"]])
        trace = self.s * self.G + D_OFFSET
        det = self.s * (self.G * D_OFFSET + ALPHA * B)
        self.assertLess(trace * trace - 4.0 * det, 0.0)
        self.assertAlmostEqual(complex(mult.sum()).real, trace, delta=1e-12)
        self.assertAlmostEqual(complex(mult.prod()).real, det, delta=1e-12)

    def test_exact_fixed_point_needs_no_newton_steps(self) -> None:
        out = gm.refine_orbit((self.x_star, self.x_star), 1, self.G, CFG)
        self.assertEqual(out["newton_steps"], 0)

    def test_period_two_on_fixed_point_reports_lower_period(self) -> None:
        out = gm.refine_orbit((self.x_star, self.x_star), 2, self.G, CFG)
        self.assertFalse(out["valid"])
        self.assertEqual(out["reason"], "lower_period")
        self.assertEqual(out["least_period"], 1)
        self.assertAlmostEqual(out["multiplier_radius"], self.s * (self.G * D_OFFSET + ALPHA * B), delta=1e-12)

    def test_nonfinite_state_is_reported(self) -> None:
        out = gm.refine_orbit((float("nan"), 0.0), 1, self.G, CFG)
        self.assertFalse(out["valid"])
        self.assertEqual(out["reason"], "nonfinite_state")
        json.dumps(out, allow_nan=False)

    def test_rejects_invalid_period(self) -> None:
        for bad in (0, 1.5, True):
            with self.subTest(period=bad):
                with self.assertRaises(ValueError):
                    gm.refine_orbit((self.x_star, self.x_star), bad, self.G, CFG)


if __name__ == "__main__":
    unittest.main()
