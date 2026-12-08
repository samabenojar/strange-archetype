# Matching starting preferences left the early recovery gap intact

All 8,192 fresh blocks qualified for both learners. After matching each learner's probability of selecting its trained role to **95%**, Q learners completed **69.16%** of same-role conflict tasks in the first 25 rounds versus **11.16%** for direct policy learners.

| Policy minus Q contrast | Estimate (pp) | Simultaneous 95% interval (pp) |
| --- | ---: | ---: |
| Native initial state, early conflict penalty | +49.68 | [42.84,56.52] |
| Matched preference, early conflict penalty | +52.24 | [45.40,59.08] |
| Reduction in the gap attributable to matching | −2.56 | [−16.24,11.11] |

The early penalty subtracts conflict production from each learner's compatible-swap production. The matched gap exceeds the prespecified 10-point margin, and attenuation was unresolved. In the matched arm all conflict pairs from both mechanisms qualified at the late endpoint descriptively. Matching the starting probability left each model's other carried state and update rule in place. The experiment shows that initial choice probability alone is insufficient to account for the early gap. It does not isolate which remaining state or update feature causes it.

[Protocol](protocol.md) · [Development](results/development.json) · [Confirmation](results/confirmation.json)

Both stages reproduced byte for byte. Reproduce from the study root with the locked environment using `python -m archetypal_dynamics.recovery_state_matching development --out PATH` followed by `python -m archetypal_dynamics.recovery_state_matching confirmation --development PATH --out NEW_PATH`.
