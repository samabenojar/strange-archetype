import math
import unittest
from fractions import Fraction

import numpy as np

from archetypal_dynamics.analysis import (
    INCONCLUSIVE,
    NOT_SUPPORTED,
    SUPPORTED,
    Recurrence,
    error_gate,
    iaaft,
    joint_decision,
    margin_exceeded,
    midranks,
    recurrence,
    recurrence_matrices,
    sign_test_tail,
    wilson_interval,
)
from archetypal_dynamics.model import linear_spectral_radius, simulate

G, B, ALPHA = 0.95, 0.6, 0.15


class SimulateTests(unittest.TestCase):
    def test_one_step_matches_hand_value(self):
        x, h = simulate(0.5, -0.25, np.array([0.1]), g=G, b=B, alpha=ALPHA)
        self.assertEqual(x.shape, (2,))
        self.assertAlmostEqual(x[1], math.tanh(0.725), places=12)
        # h reads the old x (0.5), not the new one.
        self.assertAlmostEqual(h[1], -0.1375, places=12)

    def test_linear_one_step(self):
        x, h = simulate(0.5, -0.25, np.array([0.1]), g=G, b=B, alpha=ALPHA, linear=True)
        self.assertAlmostEqual(x[1], 0.725, places=12)
        self.assertAlmostEqual(h[1], -0.1375, places=12)

    def test_feedback_active_only_when_b_nonzero(self):
        forcing = np.array([0.1])
        x_lo, _ = simulate(0.5, -0.25, forcing, g=G, b=B, alpha=ALPHA)
        x_hi, _ = simulate(0.5, 0.25, forcing, g=G, b=B, alpha=ALPHA)
        self.assertNotAlmostEqual(x_lo[1], x_hi[1])
        x_lo0, _ = simulate(0.5, -0.25, forcing, g=G, b=0.0, alpha=ALPHA)
        x_hi0, _ = simulate(0.5, 0.25, forcing, g=G, b=0.0, alpha=ALPHA)
        self.assertAlmostEqual(x_lo0[1], x_hi0[1], places=12)

    def test_memory_equals_geometric_weighted_sum(self):
        forcing = np.random.default_rng(0).normal(size=50) * 0.5
        h0 = -0.1
        x, h = simulate(0.2, h0, forcing, g=G, b=B, alpha=ALPHA)
        expected = np.empty_like(h)
        for t in range(x.size):
            k = np.arange(t)
            expected[t] = (1 - ALPHA) ** t * h0 + ALPHA * np.sum(
                (1 - ALPHA) ** (t - 1 - k) * x[k]
            )
        np.testing.assert_allclose(h, expected, rtol=1e-12, atol=1e-14)

    def test_nonlinear_bounded_for_large_signed_forcing(self):
        forcing = np.array([1e6, -1e6, 1e6, 3.0, -1e6, 0.0])
        x, h = simulate(0.9, 0.5, forcing, g=G, b=B, alpha=ALPHA)
        self.assertTrue(np.all(np.isfinite(x)) and np.all(np.isfinite(h)))
        self.assertTrue(np.all(np.abs(x) <= 1.0))
        self.assertTrue(np.all(np.abs(h) <= 1.0))

    def test_linear_is_not_clipped(self):
        x, _ = simulate(0.0, 0.0, np.array([5.0]), g=G, b=B, alpha=ALPHA, linear=True)
        self.assertAlmostEqual(x[1], 5.0, places=12)

    def test_nonfinite_forcing_propagates(self):
        x, _ = simulate(0.0, 0.0, np.array([np.nan, 0.0]), g=G, b=B, alpha=ALPHA)
        self.assertTrue(np.isnan(x[1]))

    def test_linear_spectral_radius_configured_gains(self):
        for g in (0.75, 0.95, 1.05):
            self.assertLess(linear_spectral_radius(g, B, ALPHA), 1.0)
        # Complex pair at g=1.05: |lambda|^2 equals the determinant 0.9825.
        self.assertAlmostEqual(
            linear_spectral_radius(1.05, B, ALPHA), math.sqrt(0.9825), places=9
        )

    def test_linear_spectral_radius_detects_instability(self):
        self.assertAlmostEqual(linear_spectral_radius(2.0, 0.0, ALPHA), 2.0, places=12)


class MidrankTests(unittest.TestCase):
    def test_ties_example(self):
        np.testing.assert_allclose(midranks(np.array([0.0, 1.0, 1.0, 2.0])), [0.125, 0.5, 0.5, 0.875])

    def test_distinct_values(self):
        np.testing.assert_allclose(midranks(np.array([3.0, 1.0, 2.0])), [2.5 / 3, 0.5 / 3, 1.5 / 3])

    def test_constant_maps_to_half(self):
        np.testing.assert_allclose(midranks(np.full(4, 3.0)), np.full(4, 0.5))

    def test_nonfinite_rejected(self):
        with self.assertRaises(ValueError):
            midranks(np.array([0.0, np.nan]))


class RecurrenceTests(unittest.TestCase):
    def test_fields(self):
        self.assertEqual(Recurrence._fields, ("D", "K", "exact", "S", "valid", "reason"))

    def test_shifted_ramp(self):
        x = np.arange(8.0)
        r = recurrence(x, x + 10.0, length=4, epsilon=0.05)
        self.assertEqual((r.D, r.K, r.exact), (5, 5, 0))
        self.assertEqual(r.S, 1.0)
        self.assertTrue(r.valid)
        self.assertIsNone(r.reason)

    def test_reversed_ramp(self):
        x = np.arange(8.0)
        r = recurrence(x, x[::-1].copy(), length=4, epsilon=0.05)
        self.assertEqual((r.D, r.K, r.exact), (2, 0, 0))
        self.assertEqual(r.S, 0.0)
        self.assertTrue(r.valid)

    def test_identical_windows_increment_exact(self):
        x = np.arange(8.0)
        r = recurrence(x, x.copy(), length=4, epsilon=0.05)
        self.assertEqual((r.D, r.K, r.exact), (5, 5, 5))
        self.assertEqual(r.S, 1.0)

    def test_exact_counts_raw_equality_not_ranks(self):
        x = np.arange(1.0, 9.0)
        y = np.array([1.0, 2.0, 3.0, 4.0, 50.0, 60.0, 70.0, 80.0])
        r = recurrence(x, y, length=4, epsilon=0.05)
        # Ranks coincide, so the diagonal is close; only the first window is raw-identical.
        self.assertEqual((r.D, r.K, r.exact), (5, 5, 1))

    def test_constant_trace_invalid(self):
        r = recurrence(np.ones(8), np.arange(8.0), length=4, epsilon=0.05)
        self.assertFalse(r.valid)
        self.assertEqual(r.reason, "constant trace")
        self.assertIsNone(r.D)
        self.assertIsNone(r.S)

    def test_nonfinite_trace_invalid(self):
        x = np.arange(8.0)
        x[3] = np.nan
        r = recurrence(x, np.arange(8.0), length=4, epsilon=0.05)
        self.assertFalse(r.valid)
        self.assertEqual(r.reason, "nonfinite trace")

    def test_insufficient_samples_invalid(self):
        r = recurrence(np.arange(8.0), np.arange(8.0), length=9, epsilon=0.05)
        self.assertFalse(r.valid)
        self.assertEqual(r.reason, "insufficient samples")

    def test_zero_close_starts_invalid_not_zero_recurrence(self):
        x = np.arange(8.0)
        r = recurrence(x, x[::-1].copy(), length=8, epsilon=0.05)
        self.assertFalse(r.valid)
        self.assertEqual(r.reason, "no close starts")
        self.assertEqual((r.D, r.K, r.exact), (0, 0, 0))
        self.assertIsNone(r.S)

    def test_matrices_for_shifted_ramp(self):
        x = np.arange(8.0)
        close, sustained, exact = recurrence_matrices(x, x + 10.0, length=4, epsilon=0.05)
        self.assertEqual(close.shape, (5, 5))
        np.testing.assert_array_equal(close, np.eye(5, dtype=bool))
        np.testing.assert_array_equal(sustained, np.eye(5, dtype=bool))
        self.assertFalse(exact.any())

    def test_matrices_match_brute_force_and_counts(self):
        rng = np.random.default_rng(1)
        x = rng.normal(size=40)
        y = rng.normal(size=40)
        length, eps = 3, 0.2
        close, sustained, exact = recurrence_matrices(x, y, length=length, epsilon=eps)
        qa, qb = midranks(x), midranks(y)
        starts = x.size - length + 1
        brute_close = np.zeros((starts, starts), dtype=bool)
        brute_sustained = np.zeros_like(brute_close)
        brute_exact = np.zeros_like(brute_close)
        for i in range(starts):
            for j in range(starts):
                offsets = range(length)
                brute_close[i, j] = abs(qa[i] - qb[j]) <= eps
                brute_sustained[i, j] = all(abs(qa[i + o] - qb[j + o]) <= eps for o in offsets)
                brute_exact[i, j] = brute_sustained[i, j] and all(
                    x[i + o] == y[j + o] for o in offsets
                )
        np.testing.assert_array_equal(close, brute_close)
        np.testing.assert_array_equal(sustained, brute_sustained)
        np.testing.assert_array_equal(exact, brute_exact)
        self.assertTrue(np.all(sustained <= close))
        self.assertTrue(np.all(exact <= sustained))
        r = recurrence(x, y, length=length, epsilon=eps)
        self.assertEqual(r.D, int(close.sum()))
        self.assertEqual(r.K, int(sustained.sum()))
        self.assertEqual(r.exact, int(exact.sum()))

    def test_matrices_reject_invalid_input(self):
        with self.assertRaises(ValueError):
            recurrence_matrices(np.ones(8), np.arange(8.0), length=4, epsilon=0.05)


class IaaftTests(unittest.TestCase):
    def setUp(self):
        self.x = np.random.default_rng(7).normal(size=64)

    def test_sorted_samples_preserved(self):
        rng = np.random.default_rng(11)
        s, iterations, _ = iaaft(self.x, rng, max_iter=200)
        np.testing.assert_array_equal(np.sort(s), np.sort(self.x))
        self.assertGreaterEqual(iterations, 1)
        self.assertLessEqual(iterations, 200)
        self.assertFalse(np.array_equal(s, self.x))

    def test_error_recomputed_independently(self):
        s, _, err = iaaft(self.x, np.random.default_rng(11), max_iter=200)
        target = np.abs(np.fft.rfft(self.x - self.x.mean()))
        candidate = np.abs(np.fft.rfft(s - s.mean()))
        reference = np.linalg.norm(candidate - target) / np.linalg.norm(target)
        self.assertTrue(math.isfinite(err))
        self.assertAlmostEqual(err, reference, places=12)

    def test_single_iteration_cap(self):
        s, iterations, err = iaaft(self.x, np.random.default_rng(2), max_iter=1)
        self.assertEqual(iterations, 1)
        self.assertTrue(math.isfinite(err))
        np.testing.assert_array_equal(np.sort(s), np.sort(self.x))

    def test_deterministic_given_generator_state(self):
        a = iaaft(self.x, np.random.default_rng(3), max_iter=200)
        b = iaaft(self.x, np.random.default_rng(3), max_iter=200)
        np.testing.assert_array_equal(a[0], b[0])
        self.assertEqual(a[1], b[1])
        self.assertEqual(a[2], b[2])

    def test_invalid_inputs_raise(self):
        rng = np.random.default_rng(0)
        with self.assertRaises(ValueError):
            iaaft(np.ones(8), rng, max_iter=10)
        bad = self.x.copy()
        bad[0] = np.inf
        with self.assertRaises(ValueError):
            iaaft(bad, rng, max_iter=10)
        with self.assertRaises(ValueError):
            iaaft(self.x, rng, max_iter=0)


def _reference_iaaft(x, rng, max_iter, compare="previous"):
    """Independent transcription of the IAAFT contract, recording every candidate.

    compare="previous" stops when a projection's argsort equals the immediately
    preceding projection's argsort (the contract). compare="first" is a deliberately
    wrong variant used only to select a fixture that distinguishes the two.
    """
    target = np.abs(np.fft.rfft(x))
    centered_target = np.abs(np.fft.rfft(x - x.mean()))
    denominator = np.linalg.norm(centered_target)
    sorted_x = np.sort(x)
    current = rng.permutation(x)
    perms = []
    trace = []
    for _ in range(max_iter):
        spectrum = np.fft.rfft(current)
        magnitude = np.abs(spectrum)
        safe = np.where(magnitude > 0, magnitude, 1.0)
        unit = np.where(magnitude > 0, spectrum / safe, 1.0)
        projected = np.fft.irfft(target * unit, n=x.size)
        perm = np.argsort(projected, kind="stable")
        perms.append(perm)
        candidate = np.empty_like(sorted_x)
        candidate[perm] = sorted_x
        error = np.linalg.norm(np.abs(np.fft.rfft(candidate - candidate.mean())) - centered_target) / denominator
        trace.append((candidate, error))
        if len(perms) >= 2:
            reference_perm = perms[-2] if compare == "previous" else perms[0]
            if np.array_equal(perm, reference_perm):
                break
        current = candidate
    best_index = int(np.argmin([error for _, error in trace]))  # first minimum
    return trace, best_index


class IaaftContractTests(unittest.TestCase):
    SEARCH = range(60)

    def setUp(self):
        self.x = np.random.default_rng(7).normal(size=64)

    def test_returns_first_minimum_not_final_candidate(self):
        for seed in self.SEARCH:
            trace, best_index = _reference_iaaft(self.x, np.random.default_rng(seed), 200)
            if best_index < len(trace) - 1:
                break
        else:
            self.fail("no fixed seed in the search range has a non-final best candidate")
        s, iterations, err = iaaft(self.x, np.random.default_rng(seed), max_iter=200)
        self.assertEqual(iterations, len(trace))
        np.testing.assert_array_equal(s, trace[best_index][0])
        self.assertAlmostEqual(err, trace[best_index][1], places=12)
        self.assertLess(err, trace[-1][1] + 1e-15)

    def test_stop_compares_with_immediately_preceding_projection(self):
        for seed in self.SEARCH:
            previous_trace, _ = _reference_iaaft(self.x, np.random.default_rng(seed), 200, "previous")
            first_trace, _ = _reference_iaaft(self.x, np.random.default_rng(seed), 200, "first")
            if len(previous_trace) != len(first_trace):
                break
        else:
            self.fail("no fixed seed in the search range separates the two stop rules")
        s, iterations, err = iaaft(self.x, np.random.default_rng(seed), max_iter=200)
        best_index = int(np.argmin([error for _, error in previous_trace]))
        self.assertEqual(iterations, len(previous_trace))
        np.testing.assert_array_equal(s, previous_trace[best_index][0])
        self.assertAlmostEqual(err, previous_trace[best_index][1], places=12)


class DecisionTests(unittest.TestCase):
    def test_margin_boundary_is_not_success(self):
        # Kf/Df - Kc/Dc = 0.02 exactly; a float comparison would wrongly succeed.
        self.assertFalse(margin_exceeded(8, 25, 3, 10, Fraction("0.02")))
        self.assertFalse(margin_exceeded(8, 25, 3, 10, "0.02"))

    def test_margin_clear_success(self):
        self.assertTrue(margin_exceeded(9, 25, 3, 10, "0.02"))

    def test_margin_rejects_float(self):
        with self.assertRaises(TypeError):
            margin_exceeded(9, 25, 3, 10, 0.02)

    def test_majority_threshold_for_32_pairs(self):
        self.assertGreater(sign_test_tail(21, 32), 0.05)
        self.assertLessEqual(sign_test_tail(22, 32), 0.05)

    def test_tail_edges(self):
        self.assertEqual(sign_test_tail(0, 5), 1.0)
        self.assertEqual(sign_test_tail(5, 5), 1 / 32)

    def test_wilson_bounds_and_symmetry(self):
        lo, hi = wilson_interval(16, 32)
        self.assertLess(lo, 0.5)
        self.assertGreater(hi, 0.5)
        self.assertAlmostEqual(lo, 1 - hi, places=12)
        lo21, hi21 = wilson_interval(21, 32)
        self.assertLess(lo21, 21 / 32)
        self.assertGreater(hi21, 21 / 32)
        self.assertLessEqual(wilson_interval(0, 32)[0], 1e-12)
        self.assertGreaterEqual(wilson_interval(32, 32)[1], 1 - 1e-12)

    def test_error_gate_boundary(self):
        self.assertFalse(error_gate([0.01] * 63 + [0.051], 0.05))
        self.assertTrue(error_gate([0.01] * 63 + [0.05], 0.05))

    def test_error_gate_missing_or_nonfinite_fails(self):
        self.assertFalse(error_gate([0.01] * 63 + [None], 0.05))
        self.assertFalse(error_gate([0.01] * 63 + [float("nan")], 0.05))
        self.assertFalse(error_gate([], 0.05))

    def test_joint_supported(self):
        self.assertEqual(
            joint_decision(
                baseline_valid=True,
                gate_passed=True,
                tails=[0.01, 0.05, 0.0, 0.04],
                k_exceeds_exact_all=True,
                test_level=0.05,
            ),
            SUPPORTED,
        )

    def test_gate_failure_is_inconclusive_despite_passing_contrasts(self):
        gate = error_gate([0.01] * 63 + [0.051], 0.05)
        self.assertEqual(
            joint_decision(
                baseline_valid=True,
                gate_passed=gate,
                tails=[0.0, 0.0, 0.0, 0.0],
                k_exceeds_exact_all=True,
                test_level=0.05,
            ),
            INCONCLUSIVE,
        )

    def test_invalid_baseline_is_inconclusive(self):
        self.assertEqual(
            joint_decision(
                baseline_valid=False,
                gate_passed=True,
                tails=[0.0, 0.0, 0.0, 0.0],
                k_exceeds_exact_all=True,
                test_level=0.05,
            ),
            INCONCLUSIVE,
        )

    def test_one_failed_contrast_is_not_supported(self):
        for tails in ([0.06, 0.0, 0.0, 0.0], [0.0, None, 0.0, 0.0]):
            self.assertEqual(
                joint_decision(
                    baseline_valid=True,
                    gate_passed=True,
                    tails=tails,
                    k_exceeds_exact_all=True,
                    test_level=0.05,
                ),
                NOT_SUPPORTED,
            )

    def test_exact_safeguard_required(self):
        self.assertEqual(
            joint_decision(
                baseline_valid=True,
                gate_passed=True,
                tails=[0.0, 0.0, 0.0, 0.0],
                k_exceeds_exact_all=False,
                test_level=0.05,
            ),
            NOT_SUPPORTED,
        )


if __name__ == "__main__":
    unittest.main()
