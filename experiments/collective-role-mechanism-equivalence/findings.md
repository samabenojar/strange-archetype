# Equivalent initial specialization under two update rules

The reference Q learner and the direct policy learner both produced stable complementary roles in all **4,096 donor pairs per mechanism**. The paired rate difference was **0.00 percentage points**, with a simultaneous 95% interval of **−7.76 to +7.76 points**. Both organization lower limits exceeded 80%, and the difference interval fit the prespecified ±10-point equivalence margin for initial specialization.

Win–stay, lose–shift qualified only **352 of 4,096** donor pairs (8.59%, simultaneous interval 4.71% to 12.48%). The reference advantage was 91.41 points (83.64 to 99.17). The stochastic rule can produce rewarded opposite actions without maintaining the same division of labor across observation windows.

The full cross-mechanism claim remains unsupported. The protocol required a common perturbation cohort of at least 1,500 independent blocks with both donors qualified in every mechanism. Only **15 of 2,048** blocks qualified. In these 15 blocks, early conflict production averaged 49.47% for the reference, 88.93% for win–stay lose–shift, and 0.93% for direct policy learning. These selected-block recovery values are descriptive. The study establishes equivalence for the initial role endpoint between the reference and direct policy learner. It leaves their recovery equivalence unresolved.

The protocol and development record were committed at `a51d04f` and `104c076` before their respective next stages. [Protocol](protocol.md) · [Development](results/development.json) · [Confirmation](results/confirmation.json)

With the locked project environment, reproduce from the branch root using new paths. Run `python -m archetypal_dynamics.collective_role_mechanism_equivalence development --out PATH` and then `python -m archetypal_dynamics.collective_role_mechanism_equivalence confirmation --development PATH --out NEW_PATH`.

The archived scientific records reproduced byte for byte on replay.
