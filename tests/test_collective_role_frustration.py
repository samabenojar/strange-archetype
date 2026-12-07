import json
from pathlib import Path
import unittest

import numpy as np

from archetypal_dynamics.collective_role_frustration import policy_summary, simulate, update_encounter
from archetypal_dynamics.complementary_roles import learn_pairs


CONFIG = json.loads((Path(__file__).resolve().parents[1] / "experiments" / "collective-role-frustration" / "config.json").read_text())


def roles_for_defects(equal, defect_sites):
    parity = np.logical_xor(~equal, np.isin(np.arange(len(equal)), defect_sites))
    assert not np.bitwise_xor.reduce(parity)
    return np.r_[0, np.bitwise_xor.accumulate(parity[:-1])].astype(np.int8)


class TestCollectiveRoleFrustration(unittest.TestCase):
    def test_labeled_regimes_and_motion_across_seam(self):
        size = 8
        equal = np.arange(size) == 3
        def score(sites):
            traces = np.stack([roles_for_defects(equal, s) for s in sites])
            return policy_summary(traces, equal, CONFIG["recognition"])
        fixed = score([[7]] * 32)
        self.assertEqual((fixed["regime"], fixed["adjacent_moves"]), ("fixed", 0))
        moving = score([[t % size] for t in range(32)])
        self.assertEqual((moving["regime"], moving["adjacent_moves"]), ("moving", 31))
        diffuse = score([[t % size, (t+1) % size, (t+2) % size] for t in range(32)])
        self.assertEqual(diffuse["regime"], "diffuse")
        quiet = np.zeros(size, dtype=bool)
        snapshot = roles_for_defects(quiet, [])
        stable = policy_summary(np.tile(snapshot, (32, 1)), quiet, CONFIG["recognition"])
        self.assertEqual(stable["regime"], "unclassified")
        self.assertEqual(stable["defect_count_histogram"][0], 32)

    def test_ties_and_multidefect_gaps_interrupt_motion(self):
        equal = np.arange(8) == 7
        snapshots = np.stack([roles_for_defects(equal, s) for s in [[0], [1], [1], [0, 1, 2], [2]] * 2])
        snapshots[1::5, 3] = -1
        result = policy_summary(snapshots, equal, CONFIG["recognition"])
        self.assertEqual(result["tie_snapshots"], 2)
        self.assertEqual(result["adjacent_moves"], 0)
        self.assertEqual(result["regime"], "unclassified")

    def test_exact_dyad_updates(self):
        learner = CONFIG["learner"]
        uniforms = np.random.default_rng(18).random((5, 20, 2))
        values = np.zeros((5, 1, 4, 2))
        equal = np.zeros((5, 1, 4), dtype=bool)
        for u in uniforms.transpose(1, 0, 2):
            update_encounter(values, equal, np.zeros(5, int), (u[:, :1], u[:, 1:]), learner)
        _, expected = learn_pairs(uniforms, learner, 2, -1)
        np.testing.assert_array_equal(values[:, 0, :2], expected)
        np.testing.assert_array_equal(values[:, 0, 2:], 0)

    def test_pathwise_gauge_equivalence_random_events(self):
        rng = np.random.default_rng(797)
        size = 12
        relabel = np.arange(size) < 5
        equal = np.zeros((1, 2, size), dtype=bool)
        equal[0, 1] = relabel != np.roll(relabel, -1)
        values = np.zeros((1, 2, size, 2))
        for _ in range(432):
            edge = rng.integers(size)
            uniforms = []
            for site in (edge, (edge + 1) % size):
                u = rng.random()
                uniforms.append(np.array([[u, 1-u if relabel[site] else u]]))
            success = update_encounter(values, equal, np.array([edge]), uniforms, CONFIG["learner"])
            np.testing.assert_array_equal(success[:, 0], success[:, 1])
        normal = values[0, 1].copy()
        normal[relabel] = normal[relabel, ::-1]
        np.testing.assert_array_equal(normal, values[0, 0])

    def test_equal_exposure_parity_and_replay(self):
        config = {**CONFIG, "sweeps": 12, "late_sweeps": 8,
                  "discovery": {**CONFIG["discovery"], "rings": 3}}
        rings = simulate(config, "discovery", 8, "balanced")
        self.assertEqual(rings, simulate(config, "discovery", 8, "balanced"))
        for ring in rings:
            self.assertEqual(ring["exposures"], [8]*8)
            for name, arm in ring["arms"].items():
                forbidden = 0 if name == "one" else 1
                self.assertEqual(sum(arm["defect_count_histogram"][forbidden::2]), 0)
                self.assertAlmostEqual(arm["production"], 1 - sum(arm["failures_by_edge"]) / 64)
