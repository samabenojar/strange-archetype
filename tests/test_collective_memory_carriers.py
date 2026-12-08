import unittest
import numpy as np

from archetypal_dynamics.collective_memory_carriers import effects, reverse_values


class MemoryCarriersTests(unittest.TestCase):
    def test_reversal_preserves_value_magnitudes_and_cohorts(self):
        q = np.broadcast_to([2.,-1.],(1,2,4,32,2))
        new = np.arange(32)[None] < 16
        output = reverse_values(q,new)
        np.testing.assert_array_equal(np.sort(output,axis=-1),np.sort(q,axis=-1))
        self.assertTrue((output[:,:,1,:16,0]==-1).all())
        self.assertTrue((output[:,:,1,16:,0]==2).all())
        self.assertTrue((output[:,:,2,:16,0]==2).all())

    def test_factorial_contrast_identifies_newcomer_only_control(self):
        np.testing.assert_array_equal(effects(np.array([[.5,-.5,.5,-.5]])),[[1,0,1]])
