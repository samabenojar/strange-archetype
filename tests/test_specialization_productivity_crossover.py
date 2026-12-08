import unittest

from archetypal_dynamics.specialization_productivity_crossover import first_passing, trial


class CrossoverTests(unittest.TestCase):
    def test_choice_and_zero_yield_boundary(self):
        self.assertEqual(first_passing([.75,.85,.95],[[0],[.1],[.2]],.08),.85)
        first = trial(4,7,{"rounds":16,"generalist_yield":.75},[0,1])
        self.assertEqual(first[1][0],[0,0,0])
        self.assertEqual(first,trial(4,7,{"rounds":16,"generalist_yield":.75},[0,1]))
