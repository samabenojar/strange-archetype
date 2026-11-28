import unittest

import numpy as np

from archetypal_dynamics.oscillator_comparison import circle, decision, metric


class OscillatorComparisonTests(unittest.TestCase):
    def test_unforced_circle_rotates_and_contracts_radius(self):
        z = circle(np.array([1., 3., 2j]), np.zeros(3), (2., .5, np.pi/2, .2j))
        np.testing.assert_allclose(np.abs(z[:, 3]), [1.875, 2.125, 2.])
        np.testing.assert_allclose(z[:, 1], [1.5j, 2.5j, -2.], atol=1e-14)

    def test_amplitude_and_signed_retention_are_separate(self):
        z = np.array([1, .05*np.exp(-.2j), 2*np.exp(.2j)])[None,None,:,None]
        data = metric(z,.1,.2)
        np.testing.assert_allclose(data['alignment'].ravel(), [1,1])
        np.testing.assert_allclose(data['amplitude'].ravel(), [.95,1])
        np.testing.assert_array_equal(data['eligible'].ravel(), [False,True])

    def test_frozen_margins_and_validity(self):
        hp = dict(retention_min=.25,advantage_margin=.2,equivalence_margin=.1)
        ret = dict(lower=.5)
        self.assertEqual(decision(ret,dict(lower=.21),True,hp),'advantage')
        self.assertEqual(decision(ret,dict(lower=-.09,upper=.09),True,hp),'equivalence')
        self.assertEqual(decision(ret,dict(lower=-.1,upper=.09),True,hp),'unresolved')
        self.assertEqual(decision(None,None,False,hp),'inconclusive due to validity')
