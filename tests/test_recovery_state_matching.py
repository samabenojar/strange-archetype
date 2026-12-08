import unittest
import numpy as np

from archetypal_dynamics.recovery_state_matching import match_state


class MatchStateTests(unittest.TestCase):
    def test_aligns_probability_and_preserves_other_state(self):
        state = np.array([[[1.,-1.],[3.,4.]]])
        roles = np.array([[0,1]])
        for model in ("reference","policy"):
            result = match_state(state,model,roles,.95,.25)
            if model=="reference":
                np.testing.assert_allclose(result.mean(axis=-1),state.mean(axis=-1))
                logit = (result[...,1]-result[...,0])/.25
            else:
                np.testing.assert_array_equal(result[...,1],state[...,1])
                logit = result[...,0]
            np.testing.assert_allclose(1/(1+np.exp(-logit)),[[.05,.95]])
