# Stable site preferences recurred across independent histories

The frozen site-preference signature matched across **57.62% to 61.52%** of fresh cross-history pairs. Neither matched surrogate produced a match. All six recurrence contrasts cleared the prespecified 10-point margin. The smallest simultaneous lower bound was **42.99 percentage points** above its matched null.

| History pair | Original matches | Site-history permutation | Snapshot rotation | Simultaneous lower bound on either contrast |
| --- | ---: | ---: | ---: | ---: |
| Zero starts / independent biases | 298/512 | 0/512 | 0/512 | 43.57 pp |
| Zero starts / contiguous domains | 295/512 | 0/512 | 0/512 | 42.99 pp |
| Independent biases / contiguous domains | 315/512 | 0/512 | 0/512 | 46.89 pp |

Each row uses the same 512 independent three-history blocks. Inference uses bounded block differences and Bonferroni-adjusted intervals. A match requires one common alignment across two late windows and enough complementary edges in each ring. The site-history permutation preserved each learner's recorded preference history and disrupted its spatial neighborhood. Snapshot rotation preserved instantaneous arrangement and disrupted its persistence at specific sites. The complementary-edge descriptor was exploratory and failed to outperform the snapshot-rotation null in development.

The result shows recurrence of this structural signature across the three combined histories under the shared late payoff. The payoff explicitly rewards opposite neighbor actions, so the study does not show that this structure arises without such incentives. The three history families vary several factors jointly. Experiment 001's separate trajectory recurrence result remains unsupported under its own frozen design.

The protocol was committed at `3731b65`, and the site-preference descriptor was selected and committed at `58bfa7e` before opening the holdout. [Protocol](protocol.md) · [Development](results/development.json) · [Confirmation](results/confirmation.json)

With the locked environment, run `python -m archetypal_dynamics.independent_organization_recurrence development --out PATH` and then `python -m archetypal_dynamics.independent_organization_recurrence confirmation --development PATH --out NEW_PATH`.

Both stage records reproduced byte for byte on replay.
