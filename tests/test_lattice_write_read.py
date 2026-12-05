import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np

from archetypal_dynamics import lattice_write_read as study


class LatticeWriteReadTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads((study.STUDY / "config.json").read_text())

    def test_independent_site_stationarity_and_decay(self):
        h, mu, recovery = .25, 1., .2
        stationary = np.array([1/h, 1/mu, 1/recovery])
        stationary /= stationary.sum()
        generator = study.generator(h, mu, recovery)
        np.testing.assert_allclose(stationary @ generator, 0, atol=1e-15)
        np.testing.assert_allclose(stationary @ study.matrix_function(generator, 1.), stationary)
        np.testing.assert_allclose(stationary @ study.matrix_function(generator, 2., True),
                                   2*stationary)
        self.assertLess(study.independent_disk_effect(self.config, 1), -.1)
        self.assertLess(abs(study.independent_disk_effect(self.config, 40)), 1e-6)
        self.config["read_drive"] = 0
        self.assertEqual(study.independent_disk_effect(self.config, 1), 0)

    def test_cpp_geometry_rates_and_erasure(self):
        source = """
#define main original_entry
#include "lattice_write_read.cpp"
#undef main
#include <cassert>
int main() {
    Regions r(0, 24, 5, 2);
    assert(r.counts[1] == 81 && r.counts[3] == 68);
    assert(r.label[47] == 1 && r.label[42] == 3);
    Field f{};
    f[1] = active;
    Rates rates{.02, 6, 1, .2};
    assert(!update(f, 0, 1.521, rates, 0));
    assert(update(f, 0, 1.519, rates, 0));
    update(f, 0, .5, rates, 0);
    assert(f[0] == refractory);
    update(f, 0, .25, rates, 0);
    assert(f[0] == refractory);
    update(f, 0, .19, rates, 0);
    assert(f[0] == quiescent);
    for (int id=2; id<200; ++id) f[id] = refractory;
    Field original = f;
    Random rng(99123);
    erase(f, rng);
    assert(f != original);
    assert(std::count(f.begin(), f.end(), refractory) == 198);
    for (int id=0; id<sites; ++id) assert((original[id] == active) == (f[id] == active));
    std::array<int,5> result{};
    read(f, r, rates, 0, 1, 666, false, result);
    for (int count : result) assert(count == 0);
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "check.cpp").write_text(source)
            executable = path / "check"
            subprocess.run(["c++", "-std=c++20", "-I", str(study.SOURCE.parent),
                            str(path / "check.cpp"), "-o", str(executable)], check=True)
            subprocess.run([str(executable)], check=True)

    def test_planted_ring_effect_gate_and_sham(self):
        c = self.config
        c["development"]["blocks"] = 32
        c["bootstrap_draws"] = 1000
        def analyze(planted, sham):
            rows = [study.HEADER]
            for i in range(32):
                for model in (0, 1):
                    for write in (0, 1):
                        for erased in (0, 1):
                            increment = 0 if model else planted * write + sham
                            values = [i, model, 20, write, erased, (-1)**(i//2),
                                      237, 73, 81, 68, 0, 24, 0, 0, increment, 0]
                            rows.append(",".join(map(str, values)))
            return study.analyze("\n".join(rows), c, "development", [20])
        self.assertEqual(analyze(1, 0)["selection"], {"delay":20, "direction":1})
        self.assertEqual(analyze(-1, 0)["selection"], {"delay":20, "direction":-1})
        self.assertIsNone(analyze(0, 0)["selection"])
        self.assertIsNone(analyze(1, 1)["selection"])

