import unittest
from types import SimpleNamespace

import numpy as np

from archetypal_dynamics.geometry_math import from_modal
from archetypal_dynamics.phase_retention import NAMES, decide, masked_mean, models, phase_metrics


class PhaseRetentionTests(unittest.TestCase):
    def test_signed_phase_retention_is_independent_of_radius(self):
        anchor = SimpleNamespace(q=np.array([1, 1j]), mean_radius=1.)
        cfg = {'perturbation': {'phase_radius_floor': .1, 'angle_rad': .2}}
        modal = np.array([[1, 1], [np.exp(-.2j), .05*np.exp(.2j)], [np.exp(.2j), .5*np.exp(-.2j)]])
        states = from_modal(modal, anchor.q)[None, None]
        result = phase_metrics(states, anchor, cfg)
        np.testing.assert_allclose(result['retention'][0,0], [[1,-1],[1,-1]])
        np.testing.assert_allclose(result['amplitude'][0,0], [[0,.95],[0,.5]], atol=1e-14)
        np.testing.assert_equal(result['eligible'][0,0], [[True,False],[True,True]])
        np.testing.assert_allclose(masked_mean(result['retention'],result['eligible'],(0,1,2)), [1,-1])

    def test_fixed_slow_pole_halves_linear_envelope_at_64_steps(self):
        cfg = dict(model=dict(candidate_g=1.2,baseline_g=.95,b=.6,alpha=.15),slow_half_life=64,
                   precision=dict(pole_tol=1e-12))
        _, poles = models(cfg)
        self.assertTrue(all(p['valid'] for p in poles.values()))
        self.assertAlmostEqual(poles['slow_resonator']['radius']**64, .5)
        self.assertAlmostEqual(poles['slow_resonator']['angle_rad'], poles['resonator']['angle_rad'])

    def test_missing_control_precludes_joint_advantage_but_not_valid_equivalence(self):
        hp = dict(retention_min=.25,advantage_margin=.2,equivalence_margin=.1)
        ret = dict(lower=.4,upper=.5)
        ctr = {k:dict(lower=.21,upper=.22) for k in NAMES[1:]}
        valid = dict.fromkeys(ctr,True)
        self.assertEqual(decide(hp,ret,ctr,True,valid)['decision'],'distinctive finite-window retention')
        valid['resonator'] = False
        self.assertEqual(decide(hp,ret,ctr,True,valid)['decision'],'inconclusive due to validity')
        ctr['slow_resonator'] = dict(lower=-.09,upper=.09)
        self.assertEqual(decide(hp,ret,ctr,True,valid)['equivalent_controls'],['slow_resonator'])
        self.assertEqual(decide(hp,dict(lower=.1,upper=.2),ctr,True,valid)['decision'],'signature not supported')
        self.assertEqual(decide(hp,ret,ctr,False,valid)['equivalent_controls'],[])
