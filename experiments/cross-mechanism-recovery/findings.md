# Equivalent starting roles recovered at different speeds

All 8,192 fresh donor blocks qualified for both the Q and direct policy learners. For same-role conflicts, early joint production was **52.39%** for Q learners and **1.37%** for direct policy learners. With compatible partners the rates were **99.95%** and **98.65%**, respectively.

| Outcome | Policy minus Q (pp) | Simultaneous 95% interval (pp) |
| --- | ---: | ---: |
| Early conflict penalty, rounds 1–25 | +49.71 | [42.67, 56.75] |
| Stable recovery in both late windows | −2.67 | [−6.19, 0.85] |

The early difference exceeds the 10-point practical threshold, so the joint recovery-equivalence claim fails. The late difference falls within the equivalence margin, with stable recovery in 100% of Q pairs and 97.33% of direct policy pairs. Both late organization lower limits exceed 80%. In rounds 26–50 and 51–100, Q learners completed 99.61% and 99.94% of jobs, and policy learners 1.47% and 1.64%. These intermediate windows are descriptive.

This comparison isolates the response of the two frozen learners under matched interactions. Their update rule, exploration as a function of state, and state representation differ jointly. The experiment cannot attribute the delay to one of those features.

[Protocol](protocol.md) · [Development records](results/development.json) · [Confirmation records](results/confirmation.json)

Both stages reproduced byte for byte. From the worktree root with the locked environment, run `python -m archetypal_dynamics.cross_mechanism_recovery development --out PATH` and then `python -m archetypal_dynamics.cross_mechanism_recovery confirmation --development PATH --out NEW_PATH`.
