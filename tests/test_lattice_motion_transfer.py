import unittest
from unittest.mock import patch

import numpy as np

from archetypal_dynamics import lattice_motion_benchmark as benchmark
from archetypal_dynamics import lattice_motion_transfer as transfer
from archetypal_dynamics import lattice_support as support


class MotionTransferTests(unittest.TestCase):
    def plant(self, case, geometry="axial"):
        return benchmark.plant(case, geometry, np.random.default_rng(transfer.TEST_SEED))

    def test_ground_truth_comes_from_the_scheduled_intensity(self):
        for case in benchmark.CASES:
            with self.subTest(case=case.name):
                trajectory = self.plant(case)
                early, gap, late = trajectory.epochs
                self.assertEqual(tuple(map(lambda epoch: len(epoch.phases), trajectory.epochs)), (192, 64, 192))
                self.assertTrue(np.any(early.amplitudes))
                self.assertEqual(not np.any(gap.amplitudes), case.genuine_gap)
                self.assertTrue(np.any(late.amplitudes))
                self.assertEqual(transfer.truth(case)["combined"], case.path == "return")
        early, _, late = self.plant(benchmark.Case("phase90", "translation", "slow")).epochs
        difference = late.reference_phases[0] - early.reference_phases[0]
        np.testing.assert_allclose(difference, (0, np.pi / 2), atol=1e-12)

    def test_lattice_positions_and_realized_trace_are_reproducible(self):
        trajectory = self.plant(benchmark.Case("return", "translation", "fast"))
        for name in ("lattice", "movers"):
            for scenario in ("renewal", "partial"):
                with self.subTest(support=name, renderer=scenario):
                    def render():
                        return benchmark.observe(trajectory, name, scenario, np.random.SeedSequence(4))
                    points = render()
                    np.testing.assert_array_equal(points, render())
                    self.assertEqual(points.shape, (448, 92, 2))
                    self.assertTrue(np.all((points >= 0) & (points < 48)))
                    if name == "lattice":
                        np.testing.assert_array_equal(points, np.floor(points))
                        self.assertTrue(all(len(np.unique(frame, axis=0)) == 92 for frame in points))

    def test_rigid_transport_preserves_instantaneous_shape_but_smears_coherent_shape(self):
        trajectory = self.plant(benchmark.Case("phase90", "translation", "fast"), "diagonal")
        control = self.plant(benchmark.Case("phase90", "stationary"), "diagonal")
        moving, stationary = transfer.oracle(trajectory), transfer.oracle(control)
        self.assertGreater(moving["instantaneous_shape"], 0.005)
        self.assertAlmostEqual(moving["instantaneous_shape"], stationary["coherent_shape"])
        self.assertLess(moving["coherent_shape"], moving["instantaneous_shape"])
        self.assertEqual(moving["gap_cross"], 0)

    def test_nonrigid_phase_drift_leaves_power_without_harmonic_transport(self):
        trajectory = self.plant(benchmark.Case("persistent", "phase_drift", "fast"))
        early, gap, late = trajectory.epochs
        self.assertTrue(np.any(np.diff(early.phases[:, 0])))
        np.testing.assert_array_equal(early.phases[:, 1], early.phases[0, 1])
        self.assertTrue(np.any(late.amplitudes))
        self.assertTrue(np.all(gap.offsets == 0))
        oracle = transfer.oracle(trajectory)
        self.assertGreater(oracle["gap_within"], 0.05)
        self.assertLess(oracle["gap_cross"], oracle["gap_within"])

    def test_gap_only_motion_has_static_endpoints(self):
        early, gap, late = self.plant(benchmark.Case("persistent", "gap_only", "moderate")).epochs
        np.testing.assert_allclose(np.diff(early.phases, axis=0), 0)
        np.testing.assert_allclose(np.diff(late.phases, axis=0), 0)
        np.testing.assert_array_equal(early.phases[-1], gap.phases[0])
        np.testing.assert_array_equal(gap.phases[-1], late.phases[0])

    def test_frozen_gates_are_inclusive_and_independent(self):
        limits = transfer.detector_config()["limits"]
        scores = {
            "early_power": limits["presence"]["threshold"],
            "late_power": limits["presence"]["threshold"],
            "cross_frame": limits["absence"]["threshold"],
            "shape_distance": limits["end_shape"]["lattice"]["threshold"],
        }
        result = transfer.decisions(scores, limits, "lattice")
        self.assertTrue(all(result.values()))
        scores["shape_distance"] += 0.0001
        self.assertEqual(
            transfer.decisions(scores, limits, "lattice"),
            {"absence": True, "identity": False, "presence": True, "combined": False},
        )
        scores["shape_distance"] = 0.0
        scores["late_power"] = 0.0
        self.assertEqual(
            transfer.decisions(scores, limits, "lattice"),
            {"absence": True, "identity": True, "presence": False, "combined": False},
        )

    def test_run_level_decision_keeps_hidden_false_absence_visible(self):
        case = benchmark.Case("persistent", "translation", "fast")
        rows = [
            {"case": case.name, "geometry": "axial", "renderer": "renewal",
             "support": "movers", "direction": "parallel", "seed_spawn_key": (i,),
             "calls": {"absence": True, "identity": False, "presence": True, "combined": False},
             "truth": transfer.truth(case)}
            for i in range(32)
        ]
        with patch.object(transfer, "cells", return_value=[(case, "axial", "renewal", "movers")]):
            self.assertEqual(transfer.summarize(rows[:-1])["decision"], "inconclusive")
            result = transfer.summarize(rows)
            self.assertEqual(result["decision"], "fails")
            self.assertEqual([test["correct"] for test in result["tests"]], [0, 32])
            for row in rows:
                row["calls"]["absence"] = False
            self.assertEqual(transfer.summarize(rows)["decision"], "passes")
            for row in rows[:4]:
                row["calls"]["absence"] = True
            self.assertEqual(transfer.summarize(rows)["decision"], "inconclusive")
            with self.assertRaises(ValueError):
                transfer.summarize(rows[:-1] + [rows[0]])

    def test_stationary_observation_score_agrees_with_frozen_components(self):
        case = benchmark.Case("return", "stationary")
        points = benchmark.observe(self.plant(case), "movers", "renewal", np.random.SeedSequence(4))
        scores = transfer.measure(points)
        limits = transfer.detector_config()["limits"]
        calls = transfer.decisions(scores, limits, "movers")
        result = transfer.detector.score_path(
            [scores], "cross_frame", limits["presence"]["threshold"], limits["absence"]["threshold"],
            limits["end_shape"]["movers"]["threshold"],
        )
        self.assertEqual(calls["combined"], bool(result["joint_accepts"]))
        self.assertEqual(calls["absence"], not result["absence_misses"])
        self.assertEqual(calls["identity"], bool(result["shape_accepts"]))
        self.assertAlmostEqual(scores["early_power"], support.scores(points[:192])[:, 0].mean())
