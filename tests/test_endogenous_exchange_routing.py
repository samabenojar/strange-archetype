import unittest
import numpy as np

from archetypal_dynamics.endogenous_exchange_routing import play


class RoutingTests(unittest.TestCase):
    def test_observed_recipient_success_updates_only_chosen_direction(self):
        stock = np.zeros((8,2),int)
        stock[0] = [2,0]
        stock[1] = [0,1]
        values = np.zeros((8,2))
        self.assertEqual(play(stock,np.arange(8),np.full((8,2),.9),values,"learned",
                              {"epsilon":.1,"alpha":.1},learn=True),(1,1,1))
        self.assertEqual(values[0].tolist(),[0,.1])
