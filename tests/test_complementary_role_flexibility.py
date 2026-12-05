import unittest

import numpy as np

from archetypal_dynamics.complementary_role_flexibility import (
    favored_schedule, partner_actions, play, same_trajectory, simulate,
)
from archetypal_dynamics.complementary_role_flexibility_metrics import metrics
from archetypal_dynamics.complementary_role_flexibility_run import ORIGINAL, STUDY
from archetypal_dynamics.lattice_discovery import read_json


class FlexibilityDesignTests(unittest.TestCase):
    def test_schedules_are_balanced_and_matched_suffix_starts_at_a_transition(self):
        for nominal in (100, 5, None):
            for terminal in (0, 1):
                for length in (0, 12):
                    rng = np.random.default_rng(17)
                    schedule = favored_schedule(800, nominal, terminal, length, rng)
                    self.assertEqual(np.bincount(schedule).tolist(), [400, 400])
                    self.assertEqual(schedule[-1], terminal)
                    if length:
                        np.testing.assert_array_equal(schedule[-length:], terminal)
                        self.assertEqual(schedule[-length - 1], 1 - terminal)
                    if nominal is not None:
                        self.assertEqual(np.count_nonzero(np.diff(schedule)), 800 // nominal - 1)
        first = favored_schedule(800, 10, 0, 12, np.random.default_rng(17))
        second = favored_schedule(800, 10, 0, 12, np.random.default_rng(18))
        self.assertFalse(np.array_equal(first, second))

    def test_same_reliability_draws_give_mirrored_partner_actions(self):
        favored = np.array([[0, 1, 0, 1]])
        draws = np.array([[0.89, 0.9, 0.1, 0.95]])
        first = partner_actions(favored, draws, 0.9)
        np.testing.assert_array_equal(first, [[1, 1, 1, 1]])
        np.testing.assert_array_equal(partner_actions(1 - favored, draws, 0.9), 1 - first)

    def test_only_the_chosen_value_changes_and_replay_preserves_states(self):
        learner = read_json(ORIGINAL)["learner"]
        partner = np.array([[1, 1, 1]], dtype=np.uint8)
        draws = np.array([[0.1, 0.99, 0.2]])
        initial = np.array([[0.0, 0.0]])
        result = play(partner, draws, learner, (2, -1), initial, trace=True)
        np.testing.assert_array_equal(result.choices, [[0, 1, 0]])
        np.testing.assert_array_equal(result.production, [[True, False, True]])
        np.testing.assert_allclose(result.value_path, [[[0.2, 0], [0.2, -0.1], [0.38, -0.1]]])
        np.testing.assert_array_equal(initial, [[0.0, 0.0]])
        self.assertTrue(same_trajectory(
            result, play(partner, draws, learner, (2, -1), initial.copy(), trace=True)
        ))

    def test_transplant_follows_source_and_first_choice_precedes_feedback(self):
        learner = read_json(ORIGINAL)["learner"]
        partner = np.array([[1, 1, 1]], dtype=np.uint8)
        draws = np.full(partner.shape, 0.5)
        donor = np.array([[0.02, 0.0]])
        resident = np.array([[0.0, 0.02]])
        source = play(partner, draws, learner, (2, -1), donor, trace=True)
        original = play(partner, draws, learner, (2, -1), resident, trace=True)
        transplant = play(partner, draws, learner, (2, -1), donor.copy(), trace=True)
        fixed = play(partner, draws, learner, (2, -1), resident, update=False)
        self.assertTrue(same_trajectory(source, transplant))
        self.assertEqual(original.choices[0, 0], fixed.choices[0, 0])
        self.assertNotEqual(original.choices[0, 1], fixed.choices[0, 1])

    def test_first_failure_and_later_failures_sum_to_the_primary_outcome(self):
        config = read_json(STUDY / "config.json")
        result = simulate((100, 10, 12), {"blocks": 4, "seed": 819},
                          config, read_json(ORIGINAL))
        values, _ = metrics(result, config)
        row = values["matched"]["fast"]
        np.testing.assert_array_equal(row["reversal_failures"],
                                      1 - row["reversal_first_production"]
                                      + row["reversal_later_failures"])
