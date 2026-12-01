import unittest

import numpy as np

from archetypal_dynamics.social_opportunity import CURRENT, PER_WINDOW, POOLED, score_opportunities
from archetypal_dynamics.social_roles import generate


class SocialOpportunityTests(unittest.TestCase):
    def test_pooling_weights_eligible_indices_and_keeps_both_peer_gates(self):
        events, _ = generate(42, "random")
        events.effective = events.effective.copy()
        events.effective[:] = False
        events.effective[0, ..., :4] = True
        events.effective[1, ..., :12] = True
        events.opened[:] = False
        events.opened[0, 2, 1, 0, :2] = True
        events.opened[1, 2, 1, 0, :12] = True
        events.opened[:, 2, 1, 0, 12:] = True
        events.peers[:, 2, 1, 0, :2] = [1, 3]
        measurement = score_opportunities(events)
        self.assertEqual(measurement.scores[POOLED][2], 14 / 16)
        self.assertEqual(measurement.scores[PER_WINDOW][2], 0.5)
        self.assertAlmostEqual(measurement.scores[CURRENT][2], -3 / 14)
        events.peers[1, 2, 1, 0, :12] = 3
        self.assertEqual(score_opportunities(events).scores[POOLED][2], -np.inf)
