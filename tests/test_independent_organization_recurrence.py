import unittest

import numpy as np

from archetypal_dynamics.independent_organization_recurrence import matched, signatures, surrogates


class TestStructuralRecurrence(unittest.TestCase):
    def test_same_transformation_required_across_windows(self):
        left = np.array([[[0,0,0,1],[0,0,0,1]]])
        right = left.copy()
        right[:,1] = 1-right[:,1]
        self.assertTrue(matched(left,1-left,True)[0])
        self.assertFalse(matched(left,right,True)[0])
        self.assertFalse(matched(np.full_like(left,-1),np.full_like(left,-1),True)[0])

    def test_surrogates_preserve_relevant_marginals(self):
        x = np.random.default_rng(1).integers(2,size=(2,3,128,32))
        _, permuted, rotated = surrogates(x,2)
        np.testing.assert_array_equal(x.sum(axis=-1),rotated.sum(axis=-1))
        np.testing.assert_array_equal(np.sort(x.sum(axis=-2),axis=-1),
                                      np.sort(permuted.sum(axis=-2),axis=-1))
        np.testing.assert_array_equal(signatures(x,"edges")[1],signatures(rotated,"edges")[1])
