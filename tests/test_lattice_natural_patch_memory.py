import unittest

import numpy as np

from archetypal_dynamics.lattice_natural_patch_events import (
    A, R, SITES, TRANSITION, classify_ending, local_endings, match_locations, regions,
)
from archetypal_dynamics.lattice_natural_patch_probe import independent_gain, relabel


class NaturalPatchTests(unittest.TestCase):
    config = {"lookback": 0, "ending_window": 1, "local_radius": 2, "surround_radius": 4}

    def test_wrapped_patch_ends_at_transition_before_later_reactivation(self):
        state = np.zeros(SITES, dtype=np.uint8)
        steps = np.array([
            (0.10, 0, A), (0.20, 47, A), (0.35, 0, R), (0.40, 47, R), (0.45, 48, A),
        ], dtype=TRANSITION)
        endings, audit = local_endings(state, steps, self.config, 0.25)
        self.assertEqual(len(endings), 1)
        time, birth_size, groups = endings[0]
        self.assertEqual((time, birth_size), (0.40, 2))
        self.assertEqual(groups[0].tolist(), [0, 47])
        self.assertEqual(audit["local_ending"], 1)

    def test_reject_terminal_split_merger_and_active_buffer(self):
        state = np.zeros(SITES, dtype=np.uint8)
        state[[0, 1, 2]] = A
        footprint = [0, 1, 2]
        local = np.concatenate(regions(footprint, self.config)[:2])
        split = np.array([(0.1, 1, R), (0.2, 0, R), (0.3, 2, R)], dtype=TRANSITION)
        self.assertEqual(classify_ending(state, footprint, local, split, 0.3), "terminal_split")
        state[4] = A
        merge = np.array([(0.05, 3, A), (0.1, 0, R), (0.2, 1, R), (0.3, 2, R)], dtype=TRANSITION)
        self.assertEqual(classify_ending(state, footprint, local, merge, 0.3), "terminal_merger")
        self.assertEqual(classify_ending(state, footprint, local, merge[1:], 0.3), "buffer_still_active")
        state[4] = 0
        self.assertEqual(classify_ending(state, footprint, local, merge, 0.3), "terminal_growth")
        nearby = merge.copy()
        nearby[0]["site"] = 96
        self.assertEqual(classify_ending(state, footprint, local, nearby, 0.3), "terminal_nearby_activation")

    def test_match_uses_equal_shape_and_no_recent_ending(self):
        state = np.zeros(SITES, dtype=np.uint8)
        recent = np.full(SITES, -np.inf)
        groups = regions([0, 47], self.config)
        burden = np.zeros(SITES, dtype=int)
        burden[[0, 47, 359, 360]] = 1
        first = match_locations(groups, state, 5, recent, burden, burden, 2, np.random.default_rng(9))
        secondary = first["burden"]
        self.assertIsNotNone(secondary)
        self.assertEqual(secondary["recent_burden"][0][0], secondary["recent_burden"][1][0])
        recent[secondary["groups"][0]] = 4
        changed = match_locations(groups, state, 5, recent, burden, burden, 2, np.random.default_rng(9))
        self.assertIsNone(changed["burden"])

    def test_shuffle_preserves_active_mask_and_each_regions_counts(self):
        field = np.array([0, 1, 2, 2, 0, 1, 2, 0], dtype=np.uint8)
        groups = (np.arange(4), np.arange(4, 7))
        shuffled = relabel(field, groups, np.random.default_rng(3))
        np.testing.assert_array_equal(field == A, shuffled == A)
        for group in groups:
            np.testing.assert_array_equal(np.bincount(field[group]), np.bincount(shuffled[group]))
        self.assertEqual(shuffled[-1], field[-1])

    def test_independent_pulse_is_more_effective_for_quiescent_sites(self):
        config = {"pulse": 0.5, "readout": 1, "boost": 0.0}
        np.testing.assert_allclose(independent_gain(config), 0, atol=1e-12)
        config["boost"] = 0.4
        gains = independent_gain(config)
        self.assertGreater(gains[0] - gains[2], 0.1)


if __name__ == "__main__":
    unittest.main()
