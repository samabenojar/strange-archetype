"""Tests for the Milestone 1C confirmation primitives. Not run during the freeze."""

import json
import math
import unittest
from pathlib import Path

import numpy as np

from archetypal_dynamics.confirmation_core import (
    calibration_path,
    calibration_snr,
    fixed_points,
    jacobian,
    matched_resonator,
    oscillation,
    stability,
)
from archetypal_dynamics.model import simulate

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "experiments" / "001c-mechanism" / "config.json").read_text())
TOTAL = CFG["zero_burn"] + 2 * CFG["zero_block"] + 1


def _one_step(x: float, h: float, e: float, *, g: float, b: float, alpha: float) -> np.ndarray:
    x_path, h_path = simulate(
        np.float64(x), np.float64(h), np.array([e]), g=g, b=b, alpha=alpha
    )
    return np.array([x_path[1], h_path[1]])


class JacobianTests(unittest.TestCase):
    def test_matches_central_differences_of_model_step(self) -> None:
        rng = np.random.default_rng(7)
        eps = 1e-6
        for _ in range(20):
            x, h = rng.uniform(-1.0, 1.0, size=2)
            e = rng.uniform(-0.5, 0.5)
            g = rng.uniform(0.0, 1.5)
            b = rng.uniform(0.0, 1.0)
            alpha = rng.uniform(0.05, 0.95)
            numeric = np.column_stack(
                [
                    (
                        _one_step(x + eps, h, e, g=g, b=b, alpha=alpha)
                        - _one_step(x - eps, h, e, g=g, b=b, alpha=alpha)
                    )
                    / (2 * eps),
                    (
                        _one_step(x, h + eps, e, g=g, b=b, alpha=alpha)
                        - _one_step(x, h - eps, e, g=g, b=b, alpha=alpha)
                    )
                    / (2 * eps),
                ]
            )
            analytic = jacobian(x, h, e, g=g, b=b, alpha=alpha)
            np.testing.assert_allclose(analytic, numeric, atol=1e-7)

    def test_zero_feedback_has_zero_offdiagonal_column(self) -> None:
        j = jacobian(0.3, -0.2, 0.1, g=1.2, b=0.0, alpha=0.15)
        self.assertEqual(j[0, 1], 0.0)

    def test_saturated_input_damps_response(self) -> None:
        j = jacobian(0.3, -0.3, 10.0, g=1.0, b=0.5, alpha=0.15)
        self.assertLess(abs(j[0, 0]), 1e-6)
        self.assertLess(abs(j[0, 1]), 1e-6)

    def test_fixed_point_derivative(self) -> None:
        g, b, alpha = 1.2, 0.0, 0.15
        x_star = fixed_points(g, b)[2]
        d = 1.0 - x_star * x_star
        expected = np.array([[g * d, -b * d], [alpha, 1.0 - alpha]])
        np.testing.assert_allclose(jacobian(x_star, x_star, 0.0, g=g, b=b, alpha=alpha), expected)


class FixedPointTests(unittest.TestCase):
    def test_subcritical_has_only_origin(self) -> None:
        self.assertEqual(fixed_points(0.95, 0.6), [0.0])
        self.assertEqual(fixed_points(1.2, 0.6), [0.0])

    def test_critical_has_only_origin(self) -> None:
        self.assertEqual(fixed_points(1.0, 0.0), [0.0])

    def test_negative_drive_has_only_origin(self) -> None:
        self.assertEqual(fixed_points(-0.5, 0.0), [0.0])

    def test_supercritical_roots_satisfy_fixed_point_equation(self) -> None:
        roots = fixed_points(1.2, 0.0)
        self.assertEqual(len(roots), 3)
        self.assertEqual(roots[1], 0.0)
        self.assertAlmostEqual(roots[0], -roots[2], places=15)
        root = roots[2]
        self.assertLess(abs(math.tanh(1.2 * root) - root), 1e-12)
        self.assertAlmostEqual(math.atanh(root) / root, 1.2, places=9)

    def test_nonfinite_rejected(self) -> None:
        with self.assertRaises(ValueError):
            fixed_points(float("nan"), 0.0)


class StabilityTests(unittest.TestCase):
    def test_boundary_and_active_branch(self) -> None:
        boundary = stability(CFG)["boundary"]
        self.assertAlmostEqual(boundary["complex_pair_gain"], 0.91 / 0.85, places=12)
        self.assertAlmostEqual(boundary["unit_real_eigenvalue_gain"], 1.6, places=12)
        self.assertEqual(boundary["active"], "complex_pair")
        self.assertAlmostEqual(boundary["gain"], boundary["complex_pair_gain"], places=12)

    def test_origin_spectra_match_frozen_values(self) -> None:
        result = stability(CFG)
        baseline = result["configured"]["baseline"]["fixed_points"][0]
        candidate = result["configured"]["candidate"]["fixed_points"][0]
        for record, re, im, radius in (
            (baseline, 0.9, 0.295804, 0.947365),
            (candidate, 1.025, 0.243670, 1.053565),
        ):
            self.assertAlmostEqual(record["radius"], radius, places=6)
            self.assertAlmostEqual(record["eigenvalues"][0][0], re, places=6)
            self.assertAlmostEqual(record["eigenvalues"][0][1], -im, places=6)
            self.assertAlmostEqual(record["eigenvalues"][1][1], im, places=6)

    def test_grid_radius_below_one_iff_below_boundary(self) -> None:
        result = stability(CFG)
        gate = result["boundary"]["gain"]
        for gain, radius in zip(result["gains"], result["radii"]):
            self.assertEqual(radius < 1.0, gain < gate, msg=f"gain {gain}")

    def test_ablated_candidate_has_nonzero_fixed_points(self) -> None:
        ablated = stability(CFG)["configured"]["ablated"]["fixed_points"]
        self.assertEqual(len(ablated), 3)
        self.assertAlmostEqual(ablated[0]["x"], -ablated[2]["x"], places=12)
        self.assertGreater(ablated[2]["x"], 0.0)

    def test_full_candidate_has_only_origin(self) -> None:
        candidate = stability(CFG)["configured"]["candidate"]["fixed_points"]
        self.assertEqual(len(candidate), 1)

    def test_json_round_trip_and_keys(self) -> None:
        result = stability(CFG)
        text = json.dumps(result, allow_nan=False)
        self.assertEqual(json.loads(text)["gains"], result["gains"])
        self.assertIn(repr(1.2), result["points"]["full"])
        self.assertIn(repr(1.2), result["points"]["ablated"])
        self.assertIn(repr(0.95), result["points"]["full"])
        self.assertEqual(len(result["points"]["linear"]), 1)
        self.assertIn(CFG["baseline_g"], result["gains"])
        self.assertIn(CFG["candidate_g"], result["gains"])


class MatchedResonatorTests(unittest.TestCase):
    def test_returns_numeric_triple(self) -> None:
        matched = matched_resonator(CFG)
        self.assertEqual(set(matched), {"g", "b", "alpha"})
        self.assertTrue(all(isinstance(v, float) for v in matched.values()))

    def test_poles_match_target_modulus_and_angle(self) -> None:
        matched = matched_resonator(CFG)
        poles = np.linalg.eigvals(
            np.array([[matched["g"], -matched["b"]], [matched["alpha"], 1 - matched["alpha"]]])
        )
        target = np.linalg.eigvals(
            np.array([[CFG["candidate_g"], -CFG["b"]], [CFG["alpha"], 1 - CFG["alpha"]]])
        )
        baseline_poles = np.linalg.eigvals(
            np.array([[CFG["baseline_g"], -CFG["b"]], [CFG["alpha"], 1 - CFG["alpha"]]])
        )
        self.assertAlmostEqual(float(np.max(np.abs(poles))), float(np.max(np.abs(baseline_poles))), places=12)
        self.assertAlmostEqual(
            float(np.max(np.abs(np.angle(poles)))), float(np.max(np.abs(np.angle(target)))), places=12
        )

    def test_spectral_radius_below_one(self) -> None:
        matched = matched_resonator(CFG)
        poles = np.linalg.eigvals(
            np.array([[matched["g"], -matched["b"]], [matched["alpha"], 1 - matched["alpha"]]])
        )
        self.assertLess(float(np.max(np.abs(poles))), 1.0)

    def test_real_candidate_eigenvalues_rejected(self) -> None:
        with self.assertRaises(ValueError):
            matched_resonator({**CFG, "candidate_g": 0.0})

    def test_unstable_baseline_rejected(self) -> None:
        with self.assertRaises(ValueError):
            matched_resonator({**CFG, "baseline_g": 1.2})

    def test_invalid_alpha_and_feedback_rejected(self) -> None:
        with self.assertRaises(ValueError):
            matched_resonator({**CFG, "alpha": 0.0})
        with self.assertRaises(ValueError):
            matched_resonator({**CFG, "b": -0.1})


class CalibrationTests(unittest.TestCase):
    def test_path_matches_explicit_recursion(self) -> None:
        rng = np.random.default_rng(3)
        forcing = 0.5 * rng.standard_normal(20)
        path = calibration_path(-0.7, forcing, 0.55)
        expected = [-0.7]
        for t in range(20):
            y = expected[-1]
            expected.append(0.55 * math.tanh(4.0 * (y * y - 0.25)) + forcing[t])
        self.assertEqual(path.shape, (21,))
        self.assertEqual(path[0], -0.7)
        np.testing.assert_allclose(path, expected, atol=1e-12)

    def test_zero_strength_is_forcing_only(self) -> None:
        forcing = np.array([0.1, -0.2, 0.3])
        np.testing.assert_allclose(calibration_path(0.3, forcing, 0.0), [0.3, 0.1, -0.2, 0.3])

    def test_invalid_forcing_rejected(self) -> None:
        with self.assertRaises(ValueError):
            calibration_path(0.0, np.zeros((2, 2)), 0.5)
        with self.assertRaises(ValueError):
            calibration_path(0.0, np.array([0.0, np.nan]), 0.5)

    def test_snr_matches_definition(self) -> None:
        rng = np.random.default_rng(11)
        x = rng.uniform(-1.0, 1.0, size=41)
        burn, samples, sigma, strength = 8, 32, 0.5, 0.55
        old = x[burn : burn + samples]
        expected = np.var(strength * np.tanh(4.0 * (old**2 - 0.25))) / sigma**2
        self.assertAlmostEqual(
            calibration_snr(x, sigma, strength, burn=burn, samples=samples), float(expected), places=12
        )

    def test_snr_ignores_unretained_samples(self) -> None:
        rng = np.random.default_rng(12)
        x = rng.uniform(-1.0, 1.0, size=41)
        base = calibration_snr(x, 0.5, 0.55, burn=8, samples=32)
        changed = x.copy()
        changed[7] = 50.0
        changed[40] = -50.0
        self.assertEqual(calibration_snr(changed, 0.5, 0.55, burn=8, samples=32), base)

    def test_snr_constant_states_are_zero(self) -> None:
        self.assertEqual(calibration_snr(np.full(41, 0.2), 0.5, 0.55, burn=8, samples=32), 0.0)

    def test_snr_invalid_inputs_rejected(self) -> None:
        x = np.zeros(41)
        with self.assertRaises(ValueError):
            calibration_snr(x, 0.0, 0.55, burn=8, samples=32)
        with self.assertRaises(ValueError):
            calibration_snr(x[:40], 0.5, 0.55, burn=8, samples=32)
        bad = x.copy()
        bad[10] = np.nan
        with self.assertRaises(ValueError):
            calibration_snr(bad, 0.5, 0.55, burn=8, samples=32)


def _cohort(x_fn, h_fn=None):
    t = np.arange(TOTAL, dtype=np.float64)
    x = x_fn(t)
    h = h_fn(t) if h_fn is not None else np.zeros(TOTAL)
    return x, h


class OscillationTests(unittest.TestCase):
    def test_exact_sine_passes(self) -> None:
        x, h = _cohort(
            lambda t: np.sin(2 * np.pi * t / 16),
            lambda t: np.cos(2 * np.pi * t / 16),
        )
        result = oscillation(x, h, CFG)
        self.assertTrue(result["valid"])
        self.assertTrue(result["passes"])
        for k in (0, 1):
            self.assertAlmostEqual(result["rms"][k], 1 / math.sqrt(2), places=9)
            self.assertTrue(62 <= result["crossings"][k] <= 64)
            self.assertGreater(result["peak"][k], 0.999)
            self.assertEqual(result["best_lag"][k] % 16, 0)
            self.assertTrue(result["block_passes"][k])
        self.assertAlmostEqual(result["ratio"], 1.0, places=9)
        self.assertLess(result["return_residual"], 1e-9)

    def test_offset_and_sign_flip_invariant(self) -> None:
        base, h = _cohort(lambda t: np.sin(2 * np.pi * t / 16), lambda t: np.cos(2 * np.pi * t / 16))
        shifted, _ = _cohort(lambda t: -np.sin(2 * np.pi * t / 16) - 2.0, lambda t: np.cos(2 * np.pi * t / 16))
        a = oscillation(base, h, CFG)
        b = oscillation(shifted, h, CFG)
        self.assertTrue(b["passes"])
        for k in (0, 1):
            self.assertAlmostEqual(a["rms"][k], b["rms"][k], places=9)
            self.assertEqual(a["crossings"][k], b["crossings"][k])
            self.assertAlmostEqual(a["peak"][k], b["peak"][k], places=9)

    def test_constant_block_fails_without_error(self) -> None:
        x, h = _cohort(lambda t: np.full_like(t, -0.3))
        result = oscillation(x, h, CFG)
        self.assertTrue(result["valid"])
        self.assertFalse(result["passes"])
        self.assertEqual(result["rms"], [0.0, 0.0])
        self.assertEqual(result["peak"], [None, None])
        self.assertIsNone(result["return_residual"])

    def test_low_amplitude_sine_fails_and_skips_residual(self) -> None:
        x, h = _cohort(lambda t: 0.05 * np.sin(2 * np.pi * t / 16))
        result = oscillation(x, h, CFG)
        self.assertTrue(result["valid"])
        self.assertFalse(result["passes"])
        self.assertGreater(result["peak"][0], 0.99)
        self.assertIsNone(result["return_residual"])

    def test_low_amplitude_undefined_acf_is_allowed(self) -> None:
        x = np.zeros(TOTAL)
        x[1025 + 508 : 1025 + 512] = [0.01, -0.01, 0.01, -0.01]
        result = oscillation(x, np.zeros(TOTAL), CFG)
        self.assertTrue(result["valid"])
        self.assertFalse(result["passes"])
        self.assertIsNone(result["peak"][0])

    def test_eligible_undefined_acf_is_invalid(self) -> None:
        x = np.zeros(TOTAL)
        x[1025 + 508 : 1025 + 512] = [1.5, -1.5, 1.5, -1.5]
        result = oscillation(x, np.zeros(TOTAL), CFG)
        self.assertFalse(result["valid"])
        self.assertIn("autocorrelation", result["reason"])
        self.assertFalse(result["passes"])
        self.assertIsNone(result["return_residual"])

    def test_nonfinite_trajectory_is_invalid(self) -> None:
        x, h = _cohort(lambda t: np.sin(2 * np.pi * t / 16))
        x[1600] = np.nan
        result = oscillation(x, h, CFG)
        self.assertFalse(result["valid"])
        self.assertEqual(result["reason"], "nonfinite trajectory")
        self.assertFalse(result["passes"])
        self.assertEqual(result["rms"], [None, None])

    def test_slow_sine_fails_only_crossings(self) -> None:
        x, h = _cohort(lambda t: np.sin(2 * np.pi * t / 512))
        result = oscillation(x, h, CFG)
        self.assertTrue(result["valid"])
        self.assertLess(result["crossings"][0], CFG["oscillation_crossings_min"])
        self.assertFalse(result["passes"])

    def test_white_noise_fails_peak_threshold(self) -> None:
        rng = np.random.default_rng(5)
        x, h = _cohort(lambda t: rng.standard_normal(TOTAL))
        result = oscillation(x, h, CFG)
        self.assertTrue(result["valid"])
        self.assertFalse(result["passes"])

    def test_amplitude_ratio_outside_band_fails(self) -> None:
        x = np.sin(2 * np.pi * np.arange(TOTAL) / 16)
        x[CFG["zero_burn"] + CFG["zero_block"] + 1 :] *= 2.0
        result = oscillation(x, np.zeros(TOTAL), CFG)
        self.assertFalse(result["passes"])
        self.assertAlmostEqual(result["ratio"], 2.0, places=6)

    def test_wrong_length_rejected(self) -> None:
        with self.assertRaises(ValueError):
            oscillation(np.zeros(TOTAL - 1), np.zeros(TOTAL - 1), CFG)

    def test_invalid_lag_config_rejected(self) -> None:
        with self.assertRaises(ValueError):
            oscillation(np.zeros(TOTAL), np.zeros(TOTAL), {**CFG, "peak_lag_max": 600})


if __name__ == "__main__":
    unittest.main()
