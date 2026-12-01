from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from archetypal_dynamics import social_feedback as study
from archetypal_dynamics import social_reciprocity as model


class FeedbackTests(unittest.TestCase):
    def test_intervention_follows_return_source_and_accounts_for_affected_update(self):
        audit = study.FeedbackAudit(1)
        actors = np.zeros((1, 8), dtype=int)
        traffic = np.zeros((1, 1), dtype=int)
        state = (actors, actors, traffic, actors)
        tables = np.zeros((1, 8, 2, 2, 2, 2, 2))
        values = np.zeros((1, 8, 2))
        opened = np.zeros((1, 8), dtype=int)
        linked = np.arange(8)[None, :] ^ 1
        unlinked = np.arange(8)[None, :] ^ 2
        can_arrive = np.ones((1, 1), dtype=bool)
        misses = np.zeros((1, 8), dtype=bool)
        for arm, next_source in enumerate((linked, unlinked)):
            audit(0, 0, 0, arm, tables, state, values, opened, linked, can_arrive, misses, misses)
            audit(0, 0, 1, arm, tables, state, values, opened, linked, can_arrive, misses, misses)
            # Focal actor 1 opened in fact at round 1. Actor 0 updated its closed
            # action with the arrival. Under forced close, that update is removed.
            actual = opened.copy()
            actual[0, 1] = 1
            audit.last[arm] = (*audit.last[arm][:2], actual, *audit.last[arm][3:])
            learned = tables.copy()
            learned[0, 0, 0, 0, 0, 0, 0] = .5
            learned[0, 0, 0, 0, 0, 1, 1] = 1
            history = actors.copy()
            history[0, 0] = 1
            audit(0, 0, 2, arm, learned, (*state[:-1], history), values, opened,
                  next_source, can_arrive, misses, misses)
        direct = audit.records[0][-1][0]
        self.assertAlmostEqual(direct[4], .2)
        self.assertAlmostEqual(direct[5], 1 / (1 + 4 / np.e))
        self.assertAlmostEqual(direct[6], direct[5] - direct[4])
        np.testing.assert_allclose(audit.records[1][-1][0, 4:7], [.2, .2, 0])

    def test_audit_preserves_original_learning(self):
        routes = model.familiar_routes(np.random.default_rng(4), 4)
        plain = model.learn(routes, 5, 2, 3)
        audit = study.FeedbackAudit(4)
        instrumented = model.learn(routes, 5, 2, 3, audit=audit)
        np.testing.assert_array_equal(plain, instrumented)
        self.assertEqual(np.asarray(audit.records).shape, (2, 8, 4, 11))

    def test_centered_credit_cancels_only_closed_gate_arrivals(self):
        tables = np.zeros((1, 8, 2, 2, 2, 2, 2))
        zeros = np.zeros((1, 8), dtype=int)
        opened = np.ones_like(zeros)
        arrived = np.ones_like(zeros, dtype=bool)
        closed_arrival = np.array([[True, False] * 4])
        model.credit_decision(tables, (zeros,) * 4, opened, arrived, closed_arrival)
        np.testing.assert_allclose(tables[0, :, 0, 0, 0, 0, 1], [-.1, .4] * 4)

    def test_paired_bound_respects_direction_and_zero_discordance(self):
        baseline = np.zeros(1024, dtype=bool)
        improved = baseline.copy()
        improved[:120] = True
        effect, lower = study.paired_difference(improved, baseline)
        self.assertEqual(effect, 120 / 1024)
        self.assertGreater(lower, .05)
        self.assertLess(study.paired_difference(baseline, baseline)[1], 0)

    def test_confirmation_requires_a_matching_development_freeze(self):
        config = Path(__file__).resolve().parents[1] / "experiments/002g-social-feedback/config.json"
        with TemporaryDirectory() as directory:
            output = Path(directory) / "untouched"
            for stage, message in (("confirm", "development freeze required"), ("typo", "unknown stage")):
                with self.assertRaisesRegex(ValueError, message):
                    study.run(stage, config, output)
            self.assertFalse(output.exists())
