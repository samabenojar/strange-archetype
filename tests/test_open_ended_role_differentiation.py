import unittest

import numpy as np

from archetypal_dynamics.open_ended_role_differentiation import (
    DEPOT, N, SOURCE, donor_matches, initialize, state, sweep,
)


class TestRoleDifferentiation(unittest.TestCase):
    def test_item_conservation_and_shared_draw_replay(self):
        world = initialize(2,range(3))
        mirror = world.copy()
        rng = np.random.default_rng(2)
        for step in range(25):
            tape = rng.random((3,N,3))
            spawn = rng.random((3,2))
            births = ((world.ground[:,SOURCE]==0) & (spawn<0.25)).sum(axis=1)
            prior = (world.ground!=0).sum(axis=1)+(world.cargo!=0).sum(axis=1)
            _,_, delivered = sweep(world,tape,spawn,step,True)
            sweep(mirror,tape,spawn,step,True)
            after = (world.ground!=0).sum(axis=1)+(world.cargo!=0).sum(axis=1)
            np.testing.assert_array_equal(prior+births-delivered,after)
        for array, copy in zip(vars(world).values(),vars(mirror).values()):
            np.testing.assert_array_equal(array,copy)

    def test_delivery_uses_same_action_set_for_every_agent(self):
        world = initialize(1,[0])
        world.position[0,2] = DEPOT[0]
        world.cargo[0,2] = 42
        world.q[0,2,state(world)[0,2],5] = 1
        ledger = [[]]
        self.assertEqual(sweep(world,np.full((1,N,3),0.99),np.ones((1,2)),0,False,ledger)[2][0],1)
        self.assertEqual(ledger,[[[0,42,2,-1]]])

    def test_transplant_matching_excludes_self(self):
        roles = np.array([[0,0,0,0,1,1,1,1]])
        activity = np.array([[.8,.81,.5,.5,.85,.84,.3,.3]])
        self.assertIn((0,0,1,5),donor_matches(roles,activity))
