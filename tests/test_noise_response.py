import unittest
from types import SimpleNamespace

import numpy as np

from archetypal_dynamics.geometry_math import from_modal, to_modal
from archetypal_dynamics.discrimination_core import evolve
from archetypal_dynamics.noise_response import audit, decision, metrics
from archetypal_dynamics.noise_response_fit import matched_step


class NoiseResponseTests(unittest.TestCase):
    def test_matched_circle_preserves_unforced_cycle_and_separates_noise_components(self):
        params = (2., .5, .3, .5+0j)
        rules = dict(amplitude_argument_clip=[-.4,.4],radius_floor_relative=.01,harmonics=3)
        twist = np.zeros(7)
        twist[0] = .4
        angular = np.zeros((3,7))
        angular[0,0] = .1
        radial = np.zeros((3,7))
        radial[0,0] = .05
        coeff = twist,angular,radial
        z,clipped,floored = matched_step(np.array([2.,2.2,2.2]),np.array([0.,0.,1.]),params,coeff,rules)
        np.testing.assert_allclose(np.abs(z),[2.,2.1,2.2])
        np.testing.assert_allclose(np.angle(z),[.3,.34,.44])
        self.assertFalse(np.any(clipped | floored))

    def test_audit_replays_old_state_update_for_all_three_branches(self):
        model = dict(g=1.2,b=.6,alpha=.15)
        q = np.array([1.,1j])
        anchor = SimpleNamespace(q=q)
        cfg = dict(candidate=dict(sigma=.05),challenge=dict(minimum_phase_radius_relative=.1),
                   precision=dict(state_absolute_tolerance=1e-9))
        starts = from_modal(np.array([[.5,.5j,-.5],[.2j,.15,.25]]),q)
        xi = np.array([[1.,-1.,.2],[0.,.5,1.]])
        states = evolve(starts,.05*xi[:,None],model)
        if np.finfo(np.longdouble).nmant<=np.finfo(np.float64).nmant:
            self.skipTest('longdouble is not wider')
        result = audit('candidate',starts,xi,to_modal(states,q),states,None,anchor,cfg,model,(1.,.5,.2,.5+0j),1.,())
        self.assertTrue(result['valid'])

    def test_reversal_score_excludes_near_origin_without_excluding_amplitude(self):
        z = np.array([1.,.05*np.exp(-.2j),1.2*np.exp(-.2j)])[None,None,:,None]
        result = metrics(z,1.,.1,.2)
        np.testing.assert_array_equal(result['eligibility'].ravel(), [False,True])
        np.testing.assert_array_equal(result['reversals'].ravel(), [False,True])
        np.testing.assert_allclose(result['amplitude'].ravel(),[.95,.2])

    def test_effect_and_equivalence_bounds_are_strict_and_gated(self):
        cfg = dict(difference_margin=.2,equivalence_margin=.1)
        for lo,hi,reasons,expected in [(.21,.40,[],'candidate higher'),(-.40,-.21,[],'candidate lower'),
                                       (-.09,.09,[],'equivalent'),(-.10,.09,[],'unresolved'),
                                       (-.40,-.20,[],'unresolved'),(-.40,-.21,['match failed'],'inconclusive due to validity')]:
            self.assertEqual(decision(dict(lower=lo,upper=hi),reasons,cfg),expected)
