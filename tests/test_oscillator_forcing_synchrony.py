import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from archetypal_dynamics import oscillator_forcing_synchrony as study


class OscillatorSynchronyTests(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads((study.STUDY / "config.json").read_text())

    def test_drive_endpoints_variance_and_independence(self):
        phase, tape = study.drives(223, 8, 4096)
        drive = study.inputs(tape[:, :, 0], tape[:, :, 1], self.cfg["correlations"])
        np.testing.assert_array_equal(drive[:, :, 0], tape[:, :, 1])
        np.testing.assert_array_equal(drive[:, :, 2], tape[:, :, 0])
        self.assertAlmostEqual(np.corrcoef(drive[:, :, 1].ravel(), tape[:, :, 0].ravel())[0, 1], .5, delta=.03)
        np.testing.assert_allclose(drive.var(axis=(0, 1)), 1, atol=.04)
        self.assertEqual(len(set(row.tobytes() for row in tape)), len(phase))

    def test_known_local_contraction_and_distinct_distant_phase(self):
        fake = SimpleNamespace(radius=1., angle=.2, floor=.01,
                               settings={"support_diagnostic_innovation_abs": 3., "support_diagnostic_offset_abs": .24})
        cfg = {**self.cfg, "growth_burn": 4, "terminal_window": 8, "horizons": [16, 32]}
        phase, tape = study.drives(417, 4, 32)
        with patch.object(study, "model_step", side_effect=lambda model, name, z, xi: .98 * z * np.exp(.25j)):
            records = study.block_observations(fake, "revised", phase, tape, 0., cfg)
        for rec in records.values():
            np.testing.assert_allclose(rec["growth"], np.log(.98), atol=1e-8)
            np.testing.assert_allclose(rec["separation"], 2., atol=1e-12)
            np.testing.assert_allclose(rec["alignment"], 1., atol=1e-12)
            np.testing.assert_allclose(rec["distant_eligible"], 1)
            self.assertGreater(np.min(rec["growth_signal_min_ulps"]), 64)

    def test_precision_and_source_pins(self):
        study.source_hashes(self.cfg)
        model = study.decisive_rematch.load_models(study.ROOT / "experiments/001l-oscillator-circle-rematch/protocol.md")
        for name in study.MODELS:
            error = study.numerical_audit(model, name, self.cfg, 1.5)
            self.assertLess(error, self.cfg["precision_absolute"])
