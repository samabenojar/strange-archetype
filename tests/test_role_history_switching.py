import unittest

import numpy as np

from archetypal_dynamics.role_history_switching import block_metrics, credit, predictions, summarize


class TestRoleHistorySwitching(unittest.TestCase):
    def test_score_orientation_and_transplant(self):
        values = np.array([[[1.0, 0.0], [1.5, -0.5]]])
        expected = np.array([[1, 1, 1]])
        np.testing.assert_array_equal(predictions(values, 0), expected)
        np.testing.assert_array_equal(predictions(values[:, :, ::-1], 1), expected)
        np.testing.assert_array_equal(predictions(values[:, ::-1], 0), 1 - expected)
        np.testing.assert_array_equal(predictions(np.zeros_like(values), 0), [[0.5] * 3])

    def test_unresolved_and_tied_predictions(self):
        np.testing.assert_array_equal(credit(np.array([0, 0.5, 1]), 0.5), [0.5] * 3)
        self.assertEqual(credit(0.5, 0), 0.5)
        self.assertEqual(credit(1, 0), 0)

    def test_independent_blocks_and_split_panel_covariance(self):
        records = []
        for i in range(4):
            switched = int(i >= 2)
            labels = [[switched] * 4 for _ in range(8)]
            record = {"role": i % 2, "terminal_values": [[0, 0]] * 9,
                      "natural": labels, "transplant": labels, "equal": labels}
            self.assertEqual(block_metrics(record, 0)["between_partner_variance"], 0)
            records.append(record)
        # Failed donors and all of their potential clones stay out of the estimate.
        records.append({"role": 1})
        summary = summarize(records, 0, {"bootstrap_seed": 42, "bootstrap_draws": 300})
        self.assertEqual(summary["eligible_A_B"], [2, 2])
        self.assertEqual(summary["attempted"], 5)
        self.assertEqual(summary["metrics"]["between_focal_variance"][0], 0.5)
        self.assertEqual(summary["metrics"]["advantage"][0], 0)
