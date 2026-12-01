from itertools import permutations
import unittest

import numpy as np

from archetypal_dynamics import lattice_endpoint_identity as identity
from archetypal_dynamics import lattice_motion_aware as aware
from archetypal_dynamics import lattice_motion_aware_study as study
from archetypal_dynamics import lattice_motion_transfer as transfer


class MotionAwareTests(unittest.TestCase):
    def setUp(self):
        self.points = np.random.default_rng(8321).uniform(0, 48, size=(4, 5, 2))

    def test_complex_closure_equals_a_direct_distinct_triple_sum(self):
        a, b, k = map(np.asarray, identity.TRIADS[0])
        explicit = []
        orders = np.asarray(list(permutations(range(5), 3)))
        for frame in self.points:
            angles = (frame[orders[:, 0]] @ a + frame[orders[:, 1]] @ b - frame[orders[:, 2]] @ k)
            explicit.append(np.exp(-2j * np.pi * angles / 48).mean())
        np.testing.assert_allclose(aware.frame_closure(self.points)[:, 0], explicit, atol=1e-14)

    def test_independent_frame_shifts_leave_power_and_complex_closure_unchanged(self):
        offsets = np.array([[1.5, -2], [12, 5], [0.5, 22], [-1, 2.5]])
        shifted = (self.points + offsets[:, None]) % 48
        np.testing.assert_allclose(aware.frame_power(shifted), aware.frame_power(self.points), atol=1e-14)
        np.testing.assert_allclose(aware.frame_closure(shifted), aware.frame_closure(self.points), atol=1e-14)

    def test_gap_power_matches_the_frozen_within_frame_diagnostic(self):
        points = np.random.default_rng(8322).uniform(0, 48, size=(448, 92, 2))
        windows = [points[w] for w in transfer.benchmark.WINDOWS]
        baseline = transfer.measure(points)
        result = aware.scores(*windows)
        self.assertAlmostEqual(result["gap_power"]["64"], baseline["within_frame"], places=14)

    def test_relative_phase_remains_visible_under_independent_motion(self):
        benchmark = transfer.benchmark
        limits = transfer.detector_config()["limits"]
        case = benchmark.Case("phase90", "translation", "fast")
        row = study.evaluate((case, "diagonal", "partial", "movers", np.random.SeedSequence(8324), limits))
        self.assertTrue(row["truth"]["absence"])
        self.assertFalse(row["truth"]["identity"])
        self.assertGreater(row["candidate_scores"]["shape_distance"]["192"], 0.003)

    def test_globally_worst_cell_quantiles_determine_threshold(self):
        def cell(label, absence, power):
            return ((label,), [
                {"truth": {"absence": absence}, "candidate_scores": {"gap_power": {"64": score}}}
                for score in power
            ])

        result = study.boundary([
            cell("gap", True, [0.0, 0.0]), cell("high-noise gap", True, [0.01, 0.01]),
            cell("persistent", False, [0.05, 0.05]), cell("low-power persistent", False, [0.04, 0.04]),
        ], "gap", "64")
        self.assertEqual(result["low_cell"], "high-noise gap")
        self.assertEqual(result["high_cell"], "low-power persistent")
        self.assertAlmostEqual(result["threshold"], 0.025)

    def test_combination_retains_the_original_endpoint_presence_gate(self):
        row = {
            "support": "lattice", "baseline_calls": {"presence": False},
            "candidate_scores": {"gap_power": {"64": 0.0}, "shape_distance": {"192": 0.0}},
        }
        result = study.candidate_calls(row, {"lattice": {"gap": 0.01, "identity": 0.002}})
        self.assertEqual(result, {"absence": True, "identity": True, "presence": False, "combined": False})

    def test_incomplete_cells_cannot_calibrate(self):
        with self.assertRaises(ValueError):
            study.development([])
