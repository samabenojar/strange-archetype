from itertools import combinations
import unittest

import numpy as np

from archetypal_dynamics import lattice_bispectrum as bispectrum
from archetypal_dynamics.spatial_labelled import lattice_sample, local_partners, move_lattice, observe
from archetypal_dynamics.spatial_measurement_revision import recurrence


class SpatialMeasurementRevisionTests(unittest.TestCase):
    def test_lattice_sampler_and_exchange_preserve_product_weight_law(self):
        weights = np.array([0.4, 0.8, 1.2, 1.9])
        rng = np.random.default_rng(831)
        samples = lattice_sample(weights, 2, 12000, rng)
        subsets = list(combinations(range(len(weights)), 2))
        expected = np.array([weights[a] * weights[b] for a, b in subsets])
        expected /= expected.sum()
        occupancy = np.zeros((len(samples), len(weights)), dtype=bool)
        for step in range(9):
            if step in (0, 8):
                sorted_samples = np.sort(samples, axis=1)
                rates = [np.all(sorted_samples == subset, axis=1).mean() for subset in subsets]
                np.testing.assert_allclose(rates, expected, atol=0.014, rtol=0)
            peers = ([1, 0, 3, 2], [2, 3, 0, 1])[step % 2]
            move_lattice(samples, np.array(peers), weights, 0.8, occupancy, np.arange(len(samples))[:, None], rng)

    def test_local_partners_are_disjoint_periodic_neighbors(self):
        side = 8
        sites = np.indices((side, side)).reshape(2, -1).T
        for peers in local_partners(side):
            np.testing.assert_array_equal(peers[peers], np.arange(len(sites)))
            delta = (sites[peers] - sites + 1) % side - 1
            np.testing.assert_array_equal(abs(delta).sum(axis=1), 1)

    def test_legacy_uses_first_record_and_dense_times(self):
        config = {"side": 48, "count": 92, "motion_step": 0.5, "turnover_attempt": 0.2}
        law = bispectrum.panel_law("two_dimensional", holdout=True)
        sparse, dense, _ = observe(
            law, law, "continuous", range(0, 272, 8), 2, config, np.random.default_rng(832),
            motion=True, turnover=False, legacy_subset=slice(0, 1),
        )
        self.assertEqual(dense.shape, (256, 1, 3))
        np.testing.assert_array_equal(sparse[0, :32], dense[::8, 0])

    def test_recurrence_requires_separated_nonzero_repeated_states(self):
        config = {"nontriviality_floor": 0.003, "regime_separation_floor": 0.004}
        a, b = [0.006, 0, 0], [-0.006, 0, 0]
        self.assertTrue(recurrence(np.array([a, b, a, b]), 0.003, config)["accepted"])
        self.assertFalse(recurrence(np.array([a, b, a, a]), 0.003, config)["accepted"])
        self.assertFalse(recurrence(np.array([a, a, a, a]), 0.003, config)["accepted"])
        self.assertFalse(recurrence(np.array([a, [0, 0, 0], a, [0, 0, 0]]), 0.003, config)["accepted"])


if __name__ == "__main__":
    unittest.main()
