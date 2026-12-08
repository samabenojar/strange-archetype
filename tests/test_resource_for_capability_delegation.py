import unittest
import numpy as np

from archetypal_dynamics.resource_for_capability_delegation import execute


class DelegationTests(unittest.TestCase):
    def test_paid_access_requires_correct_capability_and_token(self):
        success, paid, budget = execute(np.array([True,True,False]),np.array([2,1,0]),
                                        np.array([2,2,1]),np.ones(3,int))
        np.testing.assert_array_equal(success,[True,False,True])
        np.testing.assert_array_equal(paid,[True,True,False])
        np.testing.assert_array_equal(budget,[0,0,1])
        with self.assertRaises(AssertionError):
            execute(np.array([True]),np.array([2]),np.array([2]),np.array([0]))
