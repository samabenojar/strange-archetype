import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np

from archetypal_dynamics import lattice_causal_propagation as study


class CausalPropagationTests(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads((study.STUDY / "config.json").read_text())

    def test_hand_driven_propagation_and_barrier(self):
        source = """
#define main original_main
#include "lattice_causal_propagation.cpp"
#undef main
#include <cassert>
int main() {
    Geometry g(0,2);
    assert(g.distance[47] == 1 && g.distance[46] == 2 && g.distance[45] == 3);
    assert(g.distance[47*48+47] == 2 && g.axis_group[46] == shells+1);
    int boundary=0;
    for (int i=0; i<sites; ++i) {
        for (int k=0; k<4; ++k) {
            int j = adjacent[i][k];
            const bool crosses = (g.distance[i] <= 2) != (g.distance[j] <= 2);
            assert((g.cut[i][k] == -1) == crosses);
            boundary += crosses;
        }
    }
    assert(boundary == 40);
    Field sham{}, pulse{}, cut{}, isolated{};
    Rates full{.02,6,1,.2}, alone{.26684883,0,1,.2};
    pulse[0] = cut[0] = isolated[0] = A;
    for (int id : {47,46,45}) {
        assert(apply(pulse,id,.5,full,adjacent));
        assert(!apply(sham,id,.5,full,adjacent));
        assert(apply(cut,id,.5,full,g.cut) == (id != 45));
        assert(!apply(isolated,id,.5,alone,adjacent));
    }
    // A source can also suppress a later activation by becoming refractory first.
    apply(pulse,0,.4,full,adjacent);
    assert(!apply(pulse,0,.01,full,adjacent));
    assert(apply(sham,0,.01,full,adjacent));
    Field all{}; all.fill(R); all[132] = Q;
    Random rng(116);
    assert(select_source(all,rng) == 132);
    all[132] = R;
    try { select_source(all,rng); return 1; } catch (const std::runtime_error&) {}
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "check.cpp").write_text(source)
            exe = path / "check"
            subprocess.run(["c++","-std=c++20","-I",str(study.SOURCE.parent),
                            str(path/"check.cpp"),"-o",str(exe)],check=True)
            subprocess.run([str(exe)],check=True)

    def test_effect_selection_and_family_disagreement(self):
        def point(distance, window, lo, hi, means):
            return {"distance":distance,"window":window,"ci":[lo,hi],"family_means":means}
        early = point(3,0,.01,.03,[.02,.02])
        late = point(3,2,-.03,-.02,[-.023,-.022])
        self.assertEqual(study.choose([early,late],.005)["sign"], -1)
        self.assertEqual(study.choose([late,early],.005)["window"], 2)
        self.assertIsNone(study.choose([point(3,0,.01,.04,[-.001,.04])],.005))
        self.assertIsNone(study.choose([point(3,0,0,.03,[.01,.01])],.005))

    def test_synthetic_gate_and_counts(self):
        c = self.cfg
        c["development"]["histories"] = 16
        c["confirmation"]["histories"] = 16
        c["bootstrap_samples"] = 100
        sizes = study.group_sizes(c)
        np.testing.assert_array_equal(sizes[:5], [1,4,8,12,16])
        self.assertEqual(sum(sizes[:49]), 48**2)
        np.testing.assert_array_equal(sizes[-3:], [4,4,4])
        meta = np.zeros((16,2,4),dtype=int)
        meta[:,:,0] = np.arange(16)[:,None]
        meta[:,:,3] = 100
        counts = np.zeros((16,5,6,len(sizes)), dtype=int)
        counts[:,1,1,3] = 2
        result, profile = study.analyze(meta,counts,c,"development")
        self.assertEqual(result["decision"],"qualifies")
        self.assertEqual(result["selected"]["distance"],3)
        confirmation, _ = study.analyze(meta,counts,c,"confirmation",result["selected"])
        self.assertEqual(confirmation["decision"],"confirmed")
        self.assertIn("axial,4,0,1,4,",profile)
        counts[0,0,5,7] = 1
        with self.assertRaises(ValueError):
            study.analyze(meta,counts,c,"development")
