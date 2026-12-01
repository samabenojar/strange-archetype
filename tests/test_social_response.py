import unittest

import numpy as np

from archetypal_dynamics.social_response import scores
from archetypal_dynamics.social_roles import generate


class SocialResponseTests(unittest.TestCase):
    def setUp(self):
        self.events, _ = generate(42, "random")
        self.events.effective = self.events.effective.copy()
        self.events.effective[:] = False
        self.events.effective[..., :4] = True
        self.events.opened[:] = False
        self.events.peers[:, 2, 1, 0, :4] = [1, 3, 1, 3]

    def test_response_uses_both_eligibility_groups_and_both_windows(self):
        self.events.opened[:, 2, 1, 0, :4] = True
        self.events.opened[0, 2, 1, 0, 4:18] = True
        self.assertEqual(scores(self.events)[2], 0.5)
        self.events.opened[1, 2, 1, 0, 4:] = True
        self.assertEqual(scores(self.events)[2], 0.0)

    def test_response_cancels_general_novice_preference(self):
        self.events.opened[:, 2, :, 0, :4] = True
        self.assertEqual(scores(self.events)[2], 0.0)

    def test_response_requires_distinct_peers_in_each_window(self):
        self.events.opened[:, 2, 1, 0, :4] = True
        self.events.peers[1, 2, 1, 0, :4] = 3
        self.assertEqual(scores(self.events)[2], -np.inf)

    def test_unmatched_or_missing_eligibility_is_unscorable(self):
        with self.subTest("unmatched"):
            self.events.effective[0, 2, 1, 0, 0] = False
            self.assertIsNone(scores(self.events))
        with self.subTest("missing"):
            self.events.effective[0, 2] = True
            self.assertIsNone(scores(self.events))
