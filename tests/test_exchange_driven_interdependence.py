import unittest
import numpy as np

from archetypal_dynamics.exchange_driven_interdependence import done, exchanges


class ExchangeTests(unittest.TestCase):
    def test_blind_preserves_volume_but_can_miss_recipient(self):
        stock = np.zeros((1,8,2),int)
        stock[0,0] = [2,0]
        stock[0,1] = [0,1]
        stock[0,7] = [1,1]
        order = np.arange(8)[None]
        direct,blind,count = exchanges(stock,order,np.ones_like(order),-np.ones_like(order))
        self.assertEqual(count[0],1)
        self.assertEqual(done(direct).sum(),2)
        self.assertEqual(done(blind).sum(),1)
        np.testing.assert_array_equal(direct.sum(axis=1),blind.sum(axis=1))
