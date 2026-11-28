import tempfile
import unittest
from pathlib import Path

import numpy as np

from archetypal_dynamics.phase_rematch_confirmation import _infer


class FrozenConfirmationTests(unittest.TestCase):
    def test_joint_mask_and_revised_validity_do_not_change_original(self):
        models = ('candidate', 'original', 'revised')
        cfg = dict(seed=910627433,
                   challenge=dict(blocks=2, benchmark_inclusive=[65, 128], primary_inclusive=[769, 1024],
                                  maximum_amplitude_error_upper_bound=.1, minimum_eligible_fraction_each_block=.9),
                   inference=dict(family_alpha=.05, interval_count=12, bootstrap_resamples=64,
                                  difference_margin=.2, equivalence_margin=.1))
        candidate, original, revised = (np.full((2, 1, 1, 10), .5) for _ in models)
        candidate[..., -1] = 4.
        full = np.ones_like(candidate, dtype=bool)
        joint = full.copy()
        joint[..., -1] = False
        draws = (candidate, original, revised)
        masks = (full, joint, full)
        payload = {(label, name): (values, mask, np.zeros(2))
                   for label in ('benchmark', 'primary') for name, values, mask in zip(models, draws, masks)}
        numeric = dict(unique=True, models={name: dict(gates=dict(precision=name != 'revised')) for name in models})
        calibration = dict(natural=dict(models={name: dict(valid=True) for name in models}),
                           response=dict(valid=True, minimum_arrival_radius=dict(candidate=.5, original=.6),
                                         limits=dict(probe_min_radius_relative=.1)))
        with tempfile.TemporaryDirectory() as out:
            reports = _infer(cfg, numeric, payload, calibration, Path(out))
        row = reports['primary']['contrasts']
        self.assertEqual(row['original']['decision'], 'equivalent')
        self.assertEqual(row['original']['min_joint_eligible'], .9)
        self.assertEqual(row['original']['interval'], dict(mean=0., lower=0., upper=0.))
        self.assertEqual(row['revised']['decision'], 'inconclusive due to validity')
        self.assertEqual(row['revised']['reasons'], ['revised: precision gate failed'])
        self.assertGreater(row['revised']['interval']['lower'], .2)
