# Experiment 003 natural patch memory

**A naturally formed patch's former footprint was immediately less responsive to a weak probe.** In 48 fresh independent runs, the former-minus-matched-control contrast was −0.07847 extra activations per site (95% run-bootstrap interval −0.08536 to −0.07146). This passed the frozen suppression margin of 0.025. The primary analysis matched 1,533 of 1,536 selected endings, with at least one match in every run. The event records cover locally verified cessations after a patch was initially observed with multiple active sites. Many terminal footprints had shrunk to one site.

| Delay since cessation | Footprint effect | Pointwise 95% interval |
| ---: | ---: | ---: |
| 0, primary | −0.07847 | [−0.08536, −0.07146] |
| 1 | −0.04893 | [−0.05770, −0.03976] |
| 2 | −0.02474 | [−0.03235, −0.01703] |
| 5 | +0.00687 | [−0.00453, +0.01795] |
| 10 | +0.00781 | [−0.00023, +0.01579] |
| 20 | +0.00618 | [−0.00341, +0.01594] |

The later delays are descriptive. Their estimates suggest suppression through two time units. At immediate probing, 99.8% of former-footprint sites were refractory, compared with 46.3% of control sites. An independent-site benchmark initialized from observed site states predicted an immediate effect of −0.09035. The observed effect was 0.01188 activations per site less negative (pointwise interval 0.00575 to 0.01812). Rearranging refractory labels while preserving regional state counts changed the immediate contrast by only 0.00046 (pointwise interval −0.00214 to +0.00298). State composition explains much of the immediate signature. The secondary recent-activation-burden control also showed immediate suppression (−0.05226, pointwise interval −0.05865 to −0.04624).

The surrounding unstimulated ring showed exploratory immediate suppression (−0.01518, pointwise interval −0.01700 to −0.01329). That result motivates a direct test of transmission through local coupling. The probe intervention estimates a response at a given checkpoint. The former-patch comparison is observational because the patch formed spontaneously.

Commit `56066b2` froze the immediate footprint candidate before confirmation. The original and replay archives matched byte for byte, including full transition histories. The 48 decompressed trajectory hashes and all source and configuration hashes matched the recorded provenance. Full trajectories remain in the worktree's ignored run directories.

[Protocol](protocol.md) · [Development freeze](results/development/freeze.json) · [Confirmation summary](results/confirmation/summary.json) · [Event records](results/confirmation/events.jsonl.gz)
