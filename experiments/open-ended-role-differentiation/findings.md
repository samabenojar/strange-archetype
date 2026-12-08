# Candidate roles fell short of the development gate

In 128 independent foraging runs, the two inferred groups contained **26.56% and 73.44%** of agents. Agents matched their own second-window label **13.77 percentage points** more often than expected when those labels were permuted within runs (97.5% pointwise interval 10.99 to 16.50). The observed gain fell below the frozen **15-point** development gate.

The paired same-role replacement advantage was **+0.025 deliveries per 256 sweeps** (97.5% pointwise interval −0.067 to +0.114) across 106 runs with matched targets. There were 633 matched targets among 1,024 attempted slots and 541 deliveries across the original late observation windows. The early behavioral separation supplied little evidence of a functional complementarity effect at the tested scale. The simulation stopped at development and reserved confirmation remained unopened.

The two categories describe context-adjusted behavior under this particular foraging task and learner. This experiment leaves open whether other environments, behaviors, or role measurements would reveal complementary organization. The development bootstrap seed for the persistence interval shares a seed namespace with one reserved confirmation initialization. No confirmation draw was used. A future protocol should give the bootstrap its own purpose-tagged stream. The frozen development decision uses the point estimate and is unaffected.

Protocol and code were committed at `3a5357e` before development. [Protocol](protocol.md) · [Development records](results/development.json)

With the locked environment, reproduce from the branch root using a fresh path with `python -m archetypal_dynamics.open_ended_role_differentiation development --out PATH`.

The archived scientific records reproduced byte for byte on replay.
