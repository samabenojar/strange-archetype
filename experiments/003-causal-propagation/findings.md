# One activation changes the downstream lattice response

Forcing one quiescent site active increased subsequent activation in the shell three graph steps away during the first simulation-time unit. The effect was **+0.03215 additional activations per site** (95% stratified history-bootstrap interval **+0.02734 to +0.03735**). This corresponds to **+0.386 events across the 12-site shell** per source intervention. The effect cleared the frozen 0.005 events/site/time margin in 1,024 fresh histories. Both starting families showed a positive mean, +0.03060 for Bernoulli and +0.03369 for fixed-count starts.

At the selected endpoint, 242 histories had a positive paired net count, 754 were unchanged, and 28 had a negative net count. The activity-matched uncoupled control had exactly zero differences away from the source, and the barrier control had exactly zero differences beyond distance two at every proposal. The barrier also changed shell-three background activity. The sham rate there was 0.10962 events/site/time under intact coupling and 0.07528 under the barrier. The analysis pairs each source activation with a sham under the same coupling condition. The intact effect shows that the insertion can propagate through local interactions. The barrier establishes which edges an effect must cross to reach those sites. It also changes the background in which they respond.

The intact shell-three profile was positive in the second time unit and negative on average from times 2–4 and 4–8. At exact axial offsets 1, 2 and 4 during the first unit, the estimates were +0.24951, +0.06592, and +0.00317 events/site/time. These profiles are descriptive. Confirmation addressed one distance and time window. The result establishes a mean causal effect under the tested generator and eligible source selection. It leaves the exact sequence of transmission and the scale of propagation beyond the confirmed shell unresolved.

## Records and reproduction

Commit `cb0b60c` froze the protocol, simulation, and candidate search before development. The 512-history development stage selected shell three in the first unit, with an estimate of +0.03239 [0.02572, 0.03923]. Commit `4641ca2` froze that candidate before the independent confirmation. Both baseline activity matches passed. The branch suite passed 341 tests. [Frozen protocol](protocol.md) · [Development freeze](results/development/freeze.json) · [Confirmation summary](results/confirmation/summary.json) · [Radial and axial profiles](results/confirmation/profiles.csv)

From the worktree root, use the locked Python environment and a C++20 compiler.

```sh
run_dir=$(mktemp -d /tmp/causal-propagation.XXXXXXXX)
python -m archetypal_dynamics.lattice_causal_propagation development --out "$run_dir/development"
python -m archetypal_dynamics.lattice_causal_propagation confirmation \
    --freeze experiments/003-causal-propagation/results/development/freeze.json \
    --out "$run_dir/confirmation"
```

Both stages reproduced the committed scientific output files byte for byte in fresh directories.
