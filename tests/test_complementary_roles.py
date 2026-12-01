import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from archetypal_dynamics.complementary_roles import (
    clopper_pearson, learner_actions, paired_interval, score_pairs,
)
from archetypal_dynamics.complementary_roles_run import run_stage


class PersistenceTests(unittest.TestCase):
    def test_specialization_tracks_the_same_assignment_across_windows(self):
        fixed_ab = [[0, 1]] * 200
        fixed_ba = [[1, 0]] * 200
        alternating = [[0, 1], [1, 0]] * 100
        reversal = [[0, 1]] * 100 + [[1, 0]] * 100
        same_action = [[0, 0]] * 200
        at_cutoff = ([[0, 1]] * 80 + [[1, 0]] * 20) * 2
        below_cutoff = ([[0, 1]] * 79 + [[1, 0]] * 21) * 2
        actions = np.array([
            fixed_ab, fixed_ba, alternating, reversal, same_action,
            at_cutoff, below_cutoff,
        ])
        scores = score_pairs(actions, [[1, 100], [101, 200]], 0.8)
        self.assertEqual(
            [row['orientation'] for row in scores],
            ['AB', 'BA', None, None, None, 'AB', None],
        )
        self.assertEqual(
            [row['persistence'] for row in scores],
            [1, 1, 0.5, 0, 0, 0.8, 0.79],
        )
        self.assertEqual(
            [row['joint_production'] for row in scores],
            [[1, 1]] * 4 + [[0, 0]] + [[1, 1]] * 2,
        )


class LearnerTests(unittest.TestCase):
    def test_both_arms_start_with_same_choices_and_update_from_own_payoff(self):
        uniforms = np.array([[[0.4, 0.6], [0.6, 0.4]]])
        learner = {"initial_action_value": 0, "softmax_temperature": 0.25, "learning_rate": 0.1}
        joint = learner_actions(uniforms, learner, different_payoff=2, same_payoff=-1)
        control = learner_actions(uniforms, learner, different_payoff=0.5, same_payoff=0.5)
        np.testing.assert_array_equal(joint, [[[0, 1], [0, 1]]])
        np.testing.assert_array_equal(control, [[[0, 1], [1, 0]]])

    def test_duplicate_production_reduces_both_chosen_values(self):
        uniforms = np.array([[[0.2, 0.3], [0.45, 0.45]]])
        learner = {"initial_action_value": 0, "softmax_temperature": 0.25, "learning_rate": 0.1}
        joint = learner_actions(uniforms, learner, different_payoff=2, same_payoff=-1)
        np.testing.assert_array_equal(joint, [[[0, 0], [1, 1]]])


class PhaseTests(unittest.TestCase):
    def test_holdout_requires_passing_development_and_frozen_inputs(self):
        config_path = Path("experiments/complementary-role-specialization/config.json")
        config = json.loads(config_path.read_text())
        config["validation"]["conditions"] = ["fixed_ab", "alternating"]
        config["validation"]["development"]["pairs_per_condition"] = 128
        config["validation"]["development"]["seed_base"] = 9900010
        config["validation"]["holdout"]["seed_base"] = 9901010
        config["validation"]["holdout"]["pairs_per_condition"] = 128
        with TemporaryDirectory() as directory:
            out = Path(directory) / "out"
            config_copy = Path(directory) / "config.json"
            (config_copy.parent / "protocol.md").write_text("Test protocol")
            duplicate_config = dict(config, validation=dict(config["validation"], conditions=["fixed_ab"] * 2))
            config_copy.write_text(json.dumps(duplicate_config))
            with self.assertRaisesRegex(ValueError, "unique"):
                run_stage("scripted-develop", config_copy, out)
            config_copy.write_text(json.dumps(config))
            with self.assertRaisesRegex(ValueError, "scripted-develop"):
                run_stage("scripted-holdout", config_copy, out)
            report = run_stage("scripted-develop", config_copy, out)
            self.assertTrue(report["passed"])
            config_copy.write_text(json.dumps(config, indent=2))
            with self.assertRaisesRegex(ValueError, "changed"):
                run_stage("scripted-holdout", config_copy, out)
            config_copy.write_text(json.dumps(config))
            self.assertTrue(run_stage("scripted-holdout", config_copy, out)["passed"])

    def test_exact_interval_at_unanimous_outcomes(self):
        # For all successes, p**n = 0.0125 at the lower limit.
        low, high = paired_interval(32, 0, 32, 0.975)
        self.assertAlmostEqual(low, 2 * 0.0125 ** (1 / 32) - 1)
        self.assertEqual(high, 1.0)

    def test_mixed_count_inverts_both_tails(self):
        # For one of two successes, the lower tail inversion solves 1-(1-p)**2.
        low, high = clopper_pearson(1, 2, 0.975)
        self.assertAlmostEqual(low, 1 - (1 - 0.0125) ** 0.5)
        self.assertAlmostEqual(high, 1 - low)
