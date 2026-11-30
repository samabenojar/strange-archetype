import gzip
from itertools import product
import json
from pathlib import Path
import unittest

import numpy as np

from archetypal_dynamics import lattice_bispectrum as bispectrum
from archetypal_dynamics import lattice_endpoint_identity as endpoint
from archetypal_dynamics import lattice_support as support
from archetypal_dynamics.lattice_recurrence import SCENARIOS


class EndpointIdentityTests(unittest.TestCase):
    def test_fixed_translation_and_square_symmetry(self):
        rng = np.random.default_rng(20)
        points = rng.uniform(0, support.SIDE, (4, 92, 2))
        profile = endpoint.endpoint_profile(points)
        for symmetry in bispectrum.SYMMETRIES:
            transformed = (bispectrum.transform(points, symmetry) + (1.25, 12.86)) % support.SIDE
            self.assertAlmostEqual(
                endpoint.shape_distance(profile, endpoint.endpoint_profile(transformed)),
                0.0, places=14,
            )

    def test_analytic_replacements_in_each_family(self):
        for stratum, minimum in (("axial", 0.005), ("diagonal", 0.005),
                                 ("two_dimensional", 0.0025)):
            with self.subTest(stratum=stratum):
                profiles = {}
                for label in ("A", "repeat", "B", "C"):
                    law = endpoint.field_law(stratum, label, fresh=False)
                    coefficients = {}
                    for mode, amplitude, phase in zip(law.modes, law.amplitudes,
                                                      law.phases, strict=True):
                        value = amplitude * np.exp(1j * phase) / 2
                        coefficients[mode] = value
                        coefficients[tuple(-k for k in mode)] = value.conjugate()
                    profiles[label] = endpoint.closure_profile(np.array([
                        coefficients.get(k, 0j) for k in endpoint.FREQUENCIES
                    ]))
                self.assertAlmostEqual(endpoint.shape_distance(profiles["A"], profiles["repeat"]), 0)
                for label in ("B", "C"):
                    self.assertGreater(endpoint.shape_distance(profiles["A"], profiles[label]), minimum)

    def test_historical_development_blocks_replay(self):
        recorded = Path("experiments/independent-excitable-lattice/"
                        "support-disappearance-results/development.json.gz")
        with gzip.open(recorded, "rt") as stream:
            cells = json.load(stream)["cells"]
        designs = list(product(SCENARIOS, bispectrum.STRATA))
        streams = np.random.SeedSequence(support.DEVELOPMENT_SEED).spawn(len(designs))
        for (scenario, stratum), seeds in zip(designs, streams, strict=True):
            with self.subTest(scenario=scenario, stratum=stratum):
                actual = support.recurrence_block((scenario, stratum, seeds.spawn(1)[0], False))
                expected = cells[f"{scenario}/{stratum}"][0]
                for name, paths in actual.items():
                    for path, measurements in paths.items():
                        for measurement, value in measurements.items():
                            self.assertAlmostEqual(value, expected[name][path][measurement], places=13)
