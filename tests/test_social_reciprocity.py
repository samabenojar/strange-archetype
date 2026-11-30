import unittest

import numpy as np

from archetypal_dynamics import social_reciprocity as study
from archetypal_dynamics.social_roles import replay


class ReciprocityTests(unittest.TestCase):
    def test_probes_match_eligible_travel_and_real_peers_in_both_layouts(self):
        rng = np.random.default_rng(4)
        routes = study.familiar_routes(rng, 3)
        plans = study.make_probes(rng, routes)
        for window, plan in enumerate(plans):
            familiar = routes ^ window
            distance, traffic, detour = np.moveaxis(plan.travel, -1, 0)
            self.assertTrue(replay(distance, traffic, detour, 0, True)[0].all())
            self.assertFalse(replay(distance, traffic, detour, 0, False)[0].any())
            for cell, (own, peer) in enumerate(study.CELLS):
                route = familiar ^ (1 - own)
                selected = plan.peers[..., cell]
                peer_route = familiar[np.arange(3)[:, None, None], selected]
                np.testing.assert_array_equal(
                    peer_route == route[..., None], np.full(selected.shape, peer, dtype=bool)
                )
                self.assertFalse((selected == np.arange(8)[None, :, None]).any())

    def test_shuffle_preserves_experience_and_excludes_original_source_and_self(self):
        rng = np.random.default_rng(5)
        experienced = study.familiar_routes(rng, 100)
        partner, slots, cross = study.exchange_pairs(rng, experienced)
        return_source = study.shuffle_returns(rng, partner, slots, cross)
        rows = np.arange(100)[:, None]
        actor = np.arange(8)[None, :]
        np.testing.assert_array_equal(partner[rows, partner], np.broadcast_to(actor, partner.shape))
        np.testing.assert_array_equal(np.sort(return_source), np.broadcast_to(actor, partner.shape))
        self.assertFalse((return_source == actor).any())
        self.assertFalse((return_source == partner).any())
        np.testing.assert_array_equal(experienced[rows, return_source], experienced[rows, partner])
        np.testing.assert_array_equal(
            experienced[rows, partner[rows, return_source]], experienced
        )

    def test_delayed_credit_charges_the_preceding_action(self):
        table = np.zeros((1, 8, 2, 2, 2, 2, 2))
        inputs = np.zeros((1, 8), dtype=int)
        opened = np.ones((1, 8), dtype=int)
        arrived = np.array([[True, False] * 4])
        study.credit_decision(table, (inputs,) * 4, opened, arrived)
        np.testing.assert_allclose(table[0, :, 0, 0, 0, 0, 1], [.4, -.1] * 4)
        np.testing.assert_array_equal(table[..., 0], 0)

    def test_cutoff_is_strict_and_both_windows_need_distinct_peers(self):
        eligible = np.full((1, 2, 8), 104)
        opens = np.zeros((1, 2, 8, 4), dtype=int)
        opens[..., 3] = 13
        peers = np.full((1, 2, 8), 3, dtype=np.uint8)
        self.assertFalse((study.score(eligible, opens, peers) > study.CUTOFF).any())
        opens[0, 0, :2, 3] += 1
        peers[0, 1, 1] = 1
        self.assertEqual(np.flatnonzero(study.score(eligible, opens, peers) > study.CUTOFF).tolist(), [0])

    def test_probes_leave_saved_policies_intact_and_replay(self):
        rng = np.random.default_rng(6)
        routes = study.familiar_routes(rng, 2)
        plans = study.make_probes(rng, routes)
        policies = study.learn(routes, seed=7, blocks=2, rounds=3)
        clean = policies.copy()
        first = study.measure(plans, policies)
        replayed_policies = study.learn(routes, seed=7, blocks=2, rounds=3)
        second = study.measure(plans, replayed_policies)
        np.testing.assert_array_equal(replayed_policies, clean)
        np.testing.assert_array_equal(policies, clean)
        for actual, expected in zip(first, second, strict=True):
            np.testing.assert_array_equal(actual, expected)
