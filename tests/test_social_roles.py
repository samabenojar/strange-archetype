import unittest
import numpy as np

from archetypal_dynamics.social_roles import generate, replay, scores, solo_history


class SocialRolesTests(unittest.TestCase):
    def test_prior_solo_history_reverses_on_fresh_routes(self):
        for actor in range(8):
            for route in range(2):
                self.assertEqual({int(solo_history(w, actor, route)) for w in range(2)}, {0, 3})

    def test_replay_with_identical_traffic_and_cost(self):
        self.assertEqual(replay(4, 1, 2, 0, False), (False, 5))
        self.assertEqual(replay(4, 1, 2, 0, True), (True, 6))
        self.assertEqual(replay(4, 1, 2, 3, False), (False, 8))

    def test_missing_and_repeated_help(self):
        events, _ = generate(42, "random")
        events.opened[:] = False
        events.opened[:, 2, 1, 0] = True
        self.assertEqual(np.flatnonzero(scores(events) > 0).tolist(), [2])
        events.peers[1, 2, 1, 0] = 3
        self.assertFalse(np.isfinite(scores(events)[2]))
        events.present.flat[0] = False
        self.assertIsNone(scores(events))

    def test_replay_and_label_isolation(self):
        first, truth = generate(84, "helper")
        second, repeated_truth = generate(84, "helper")
        self.assertEqual(truth, repeated_truth)
        truth.clear()
        for field in vars(first):
            np.testing.assert_array_equal(getattr(first, field), getattr(second, field))
        np.testing.assert_array_equal(scores(first), scores(second))
