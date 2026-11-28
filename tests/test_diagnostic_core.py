"""Tests for the Milestone 1B diagnostic primitives."""

import math
import unittest

import numpy as np

from archetypal_dynamics.diagnostic_core import (
    BENCHMARKS,
    benchmark,
    impulse,
    logistic_diagnostic,
    phase_surrogate,
    raw_recurrence,
    stream_rng,
    trace_metrics,
)

SEED = 314159
BENCH_CFG = {
    "burn": 16,
    "samples": 64,
    "period": 24,
    "ar_gain": 0.8,
    "chaotic_r": 4.0,
    "cycle_r": 3.5,
    "peak_lag_min": 1,
    "peak_lag_max": 10,
    "ridge": 1e-6,
    "impulse_steps": 64,
    "impulse_amplitudes": [0.25, -1.0],
}
IMPULSE_CFG = {"impulse_steps": 64, "impulse_amplitudes": [0.25, -1.0]}


def _logistic_orbit(r: float, x0: float, total: int) -> np.ndarray:
    path = np.empty(total + 1)
    path[0] = x0
    for t in range(total):
        path[t + 1] = r * path[t] * (1.0 - path[t])
    return path


def _bench(name: str, cfg: dict, group: int = 0) -> np.ndarray:
    return benchmark(name, cfg, stream_rng(SEED, group, 0, 0, 0), stream_rng(SEED, group, 0, 0, 1))


class StreamRngTests(unittest.TestCase):
    def test_same_address_repeats(self):
        first = stream_rng(SEED, 1, 2, 3, 4).standard_normal(8)
        second = stream_rng(SEED, 1, 2, 3, 4).standard_normal(8)
        np.testing.assert_array_equal(first, second)

    def test_neighbouring_address_differs(self):
        base = stream_rng(SEED, 1, 2, 3, 4).standard_normal(8)
        for address in ((1, 2, 3, 5), (1, 2, 4, 4), (1, 3, 3, 4), (2, 2, 3, 4)):
            with self.subTest(address=address):
                other = stream_rng(SEED, *address).standard_normal(8)
                self.assertFalse(np.array_equal(base, other))


class BenchmarkTests(unittest.TestCase):
    def test_retained_length_and_unknown_name(self):
        for name in BENCHMARKS:
            with self.subTest(name=name):
                self.assertEqual(_bench(name, BENCH_CFG).shape, (BENCH_CFG["samples"],))
        with self.assertRaises(ValueError):
            _bench("unknown", BENCH_CFG)

    def test_iid_uses_noise_stream_only(self):
        burn, samples = BENCH_CFG["burn"], BENCH_CFG["samples"]
        expected = stream_rng(SEED, 0, 0, 0, 1).standard_normal(burn + samples + 1)[burn + 1 :]
        actual = benchmark(
            "iid", BENCH_CFG, stream_rng(SEED, 0, 0, 0, 0), stream_rng(SEED, 0, 0, 0, 1)
        )
        other_initial = benchmark(
            "iid", BENCH_CFG, stream_rng(SEED, 9, 9, 9, 9), stream_rng(SEED, 0, 0, 0, 1)
        )
        np.testing.assert_array_equal(actual, expected)
        np.testing.assert_array_equal(other_initial, expected)

    def test_ar1_matches_recursion(self):
        burn, samples = BENCH_CFG["burn"], BENCH_CFG["samples"]
        total = burn + samples
        actual = benchmark(
            "ar1", BENCH_CFG, stream_rng(SEED, 1, 0, 0, 0), stream_rng(SEED, 1, 0, 0, 1)
        )
        path = [stream_rng(SEED, 1, 0, 0, 0).standard_normal()]
        innovations = stream_rng(SEED, 1, 0, 0, 1).standard_normal(total)
        scale = math.sqrt(1.0 - 0.8**2)
        for t in range(total):
            path.append(0.8 * path[-1] + scale * innovations[t])
        np.testing.assert_allclose(actual, np.array(path[burn + 1 :]), rtol=0, atol=1e-12)

    def test_ar1_stationary_variance_near_one(self):
        cfg = {**BENCH_CFG, "samples": 20000}
        x = _bench("ar1", cfg, group=1)
        self.assertLess(abs(float(np.var(x)) - 1.0), 0.1)

    def test_sine_matches_closed_form(self):
        burn, samples = BENCH_CFG["burn"], BENCH_CFG["samples"]
        phase = stream_rng(SEED, 2, 0, 0, 0).uniform(0.0, 2.0 * math.pi)
        actual = _bench("sine", BENCH_CFG, group=2)
        index = np.arange(burn + 1, burn + 1 + samples)
        expected = np.sin(2.0 * math.pi * index / BENCH_CFG["period"] + phase)
        np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-12)

    def test_sine_is_periodic(self):
        x = _bench("sine", BENCH_CFG, group=2)
        period = BENCH_CFG["period"]
        np.testing.assert_allclose(x[:-period], x[period:], rtol=0, atol=1e-12)

    def test_logistic_chaotic_follows_map(self):
        x = _bench("logistic_chaotic", BENCH_CFG, group=3)
        np.testing.assert_allclose(x[1:], 4.0 * x[:-1] * (1.0 - x[:-1]), rtol=0, atol=1e-12)

    def test_logistic_cycle_follows_map_and_settles(self):
        cfg = {**BENCH_CFG, "burn": 128, "samples": 64}
        x = _bench("logistic_cycle", cfg, group=4)
        np.testing.assert_allclose(x[1:], 3.5 * x[:-1] * (1.0 - x[:-1]), rtol=0, atol=1e-12)
        self.assertLess(float(np.max(np.abs(x[4:] - x[:-4]))), 1e-9)


class PhaseSurrogateTests(unittest.TestCase):
    def test_magnitudes_preserved_for_even_and_odd_lengths(self):
        for n in (64, 65):
            with self.subTest(n=n):
                x = np.random.default_rng(n).standard_normal(n)
                surrogate, error = phase_surrogate(x, stream_rng(SEED, 5, 0, 0, 3))
                self.assertEqual(surrogate.shape, x.shape)
                self.assertLess(error, 1e-10)
                original_mag = np.abs(np.fft.rfft(x - x.mean()))
                surrogate_mag = np.abs(np.fft.rfft(surrogate - surrogate.mean()))
                independent = float(
                    np.linalg.norm(surrogate_mag - original_mag) / np.linalg.norm(original_mag)
                )
                self.assertAlmostEqual(error, independent, places=12)

    def test_dc_and_nyquist_preserved(self):
        x = np.random.default_rng(8).standard_normal(64)
        surrogate, _ = phase_surrogate(x, stream_rng(SEED, 5, 0, 0, 3))
        self.assertAlmostEqual(float(surrogate.mean()), float(x.mean()), places=10)
        np.testing.assert_allclose(
            np.fft.rfft(surrogate)[-1], np.fft.rfft(x)[-1], rtol=0, atol=1e-9
        )

    def test_different_streams_give_different_surrogates(self):
        x = np.random.default_rng(9).standard_normal(64)
        first, _ = phase_surrogate(x, stream_rng(SEED, 5, 0, 0, 3))
        second, _ = phase_surrogate(x, stream_rng(SEED, 5, 0, 1, 3))
        self.assertFalse(np.allclose(first, second))

    def test_constant_input_raises(self):
        with self.assertRaises(ValueError):
            phase_surrogate(np.ones(16), stream_rng(SEED, 5, 0, 0, 3))


class RawRecurrenceTests(unittest.TestCase):
    def test_identical_series_fully_recurrent(self):
        x = np.arange(8.0)
        result = raw_recurrence(x, x, length=4, epsilon=0.05)
        self.assertTrue(result.valid)
        self.assertEqual((result.D, result.K, result.exact), (5, 5, 5))
        self.assertEqual(result.S, 1.0)

    def test_offset_within_epsilon_is_close_but_not_exact(self):
        x = np.arange(8.0)
        result = raw_recurrence(x, x + 0.01, length=4, epsilon=0.05)
        self.assertTrue(result.valid)
        self.assertEqual((result.D, result.K, result.exact), (5, 5, 0))
        self.assertEqual(result.S, 1.0)

    def test_no_close_starts_is_invalid(self):
        x = np.arange(8.0)
        result = raw_recurrence(x, x + 10.0, length=4, epsilon=0.05)
        self.assertFalse(result.valid)
        self.assertEqual(result.reason, "no close starts")

    def test_constant_trace_is_invalid(self):
        x = np.ones(8)
        result = raw_recurrence(x, np.arange(8.0), length=4, epsilon=0.05)
        self.assertFalse(result.valid)
        self.assertIsNotNone(result.reason)


class TraceMetricsTests(unittest.TestCase):
    def test_sine_lag_one_and_peak(self):
        x = np.sin(2.0 * math.pi * np.arange(480) / 24)
        metrics = trace_metrics(x, BENCH_CFG)
        self.assertLess(abs(metrics["lag1"] - math.cos(2.0 * math.pi / 24)), 0.01)
        self.assertGreater(metrics["peak"], 0.95)

    def test_affine_invariance_of_lag_one_and_scaling_of_sd(self):
        x = np.random.default_rng(7).standard_normal(200)
        base = trace_metrics(x, BENCH_CFG)
        moved = trace_metrics(2.0 * x + 3.0, BENCH_CFG)
        self.assertAlmostEqual(moved["lag1"], base["lag1"], places=12)
        self.assertAlmostEqual(moved["sd"], 2.0 * base["sd"], places=12)

    def test_logistic_map_is_predictable_by_cubic_not_linear(self):
        x = _logistic_orbit(4.0, 0.3, 2000)[1:]
        metrics = trace_metrics(x, BENCH_CFG)
        self.assertFalse(metrics["floor"])
        self.assertGreater(metrics["gain"], 0.9)

    def test_iid_gain_is_finite(self):
        x = stream_rng(SEED, 0, 0, 0, 1).standard_normal(2000)
        metrics = trace_metrics(x, BENCH_CFG)
        self.assertFalse(metrics["floor"])
        self.assertTrue(math.isfinite(metrics["gain"]))

    def test_exact_linear_trace_hits_floor(self):
        x = np.sin(2.0 * math.pi * np.arange(480) / 24)
        metrics = trace_metrics(x, {**BENCH_CFG, "ridge": 1e-12})
        self.assertTrue(metrics["floor"])
        self.assertIsNone(metrics["gain"])

    def test_gain_and_floor_are_consistent_for_sine(self):
        x = np.sin(2.0 * math.pi * np.arange(480) / 24)
        metrics = trace_metrics(x, BENCH_CFG)
        if metrics["floor"]:
            self.assertIsNone(metrics["gain"])
        else:
            self.assertTrue(math.isfinite(metrics["gain"]))

    def test_invalid_traces_raise(self):
        cases = [
            (np.ones(50), BENCH_CFG),
            (np.r_[np.zeros(49), np.nan], BENCH_CFG),
            (np.random.default_rng(1).standard_normal(20), {**BENCH_CFG, "peak_lag_max": 19}),
            (np.random.default_rng(1).standard_normal(10), {**BENCH_CFG, "peak_lag_max": 1}),
        ]
        for x, cfg in cases:
            with self.subTest(n=x.size):
                with self.assertRaises(ValueError):
                    trace_metrics(x, cfg)


class LogisticDiagnosticTests(unittest.TestCase):
    def test_fixed_point_has_zero_exponent(self):
        result = logistic_diagnostic(np.full(8, 2.0 / 3.0), 3.0)
        self.assertAlmostEqual(result["exponent"], 0.0, places=12)
        self.assertEqual(result["lag4_residual"], 0.0)

    def test_chaotic_orbit_exponent_near_ln_two(self):
        x = _logistic_orbit(4.0, 0.3, 20000)[100:]
        result = logistic_diagnostic(x, 4.0)
        self.assertGreater(result["exponent"], 0.4)
        self.assertLess(result["exponent"], 0.9)

    def test_settled_cycle_is_contracting_and_periodic(self):
        x = _logistic_orbit(3.5, 0.2, 264)[200:]
        result = logistic_diagnostic(x, 3.5)
        self.assertLess(result["exponent"], 0.0)
        self.assertLess(result["lag4_residual"], 1e-9)

    def test_critical_point_raises(self):
        with self.assertRaises(ValueError):
            logistic_diagnostic(np.full(6, 0.5), 2.0)


class ImpulseTests(unittest.TestCase):
    def test_complex_pair_and_radius(self):
        summary, _ = impulse(IMPULSE_CFG, {"g": 0.95, "b": 0.6, "alpha": 0.15})
        self.assertTrue(summary["complex"])
        self.assertAlmostEqual(summary["radius"], math.sqrt(0.8975), places=10)

    def test_real_repeated_root(self):
        summary, _ = impulse(IMPULSE_CFG, {"g": 0.5, "b": 0.0, "alpha": 0.5})
        self.assertFalse(summary["complex"])
        self.assertAlmostEqual(summary["radius"], 0.5, places=12)

    def test_memoryless_impulse_closed_form(self):
        steps = IMPULSE_CFG["impulse_steps"]
        quarter = steps // 4
        amplitudes = IMPULSE_CFG["impulse_amplitudes"]
        summary, traj = impulse(IMPULSE_CFG, {"g": 0.0, "b": 0.0, "alpha": 0.5})
        self.assertEqual(traj.shape, (2, steps + 1))
        np.testing.assert_array_equal(traj[:, 0], 0.0)
        np.testing.assert_allclose(traj[:, 1], [math.tanh(a) for a in amplitudes], atol=1e-15)
        self.assertEqual(summary["sign_changes"], [0, 0])
        np.testing.assert_allclose(
            summary["early_rms"],
            [abs(math.tanh(a)) / math.sqrt(quarter) for a in amplitudes],
            rtol=1e-12,
        )
        self.assertEqual(summary["late_rms"], [0.0, 0.0])
        a1, a2 = amplitudes
        expected = abs(math.tanh(a1) / a1 - math.tanh(a2) / a2) / math.sqrt(steps)
        self.assertAlmostEqual(summary["normalized_difference"], expected, places=12)

    def test_sign_preserving_response_has_no_sign_changes(self):
        summary, _ = impulse(IMPULSE_CFG, {"g": 0.5, "b": 0.0, "alpha": 0.5})
        self.assertEqual(summary["sign_changes"], [0, 0])

    def test_oscillatory_response_changes_sign_and_is_nonlinear(self):
        summary, _ = impulse(IMPULSE_CFG, {"g": 0.95, "b": 0.6, "alpha": 0.15})
        self.assertGreater(min(summary["sign_changes"]), 0)
        self.assertGreater(summary["normalized_difference"], 0.0)

    def test_invalid_inputs_raise(self):
        params = {"g": 0.5, "b": 0.0, "alpha": 0.5}
        with self.subTest("non-finite parameter"):
            with self.assertRaises(ValueError):
                impulse(IMPULSE_CFG, {**params, "g": float("nan")})
        with self.subTest("one amplitude"):
            with self.assertRaises(ValueError):
                impulse({"impulse_steps": 64, "impulse_amplitudes": [1.0]}, params)
        with self.subTest("too few steps"):
            with self.assertRaises(ValueError):
                impulse({"impulse_steps": 3, "impulse_amplitudes": [0.25, -1.0]}, params)
        with self.subTest("zero amplitude"):
            with self.assertRaises(ValueError):
                impulse({"impulse_steps": 64, "impulse_amplitudes": [0.0, 1.0]}, params)


if __name__ == "__main__":
    unittest.main()
