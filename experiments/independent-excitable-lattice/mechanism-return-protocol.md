# Frozen return comparison on the small torus

Apply the frozen [gap-absence rule](gap-absence-results/freeze.json) directly
to nominal interacting excitable sites and adaptive movers. Compare how
often the rule fires on their native dynamics under the same schedule.
This study addresses detector calls on the 48 × 48 torus. The proposed
multi-domain equivalence and mechanism-specificity claims need separate
measurement coverage and decision criteria.

Use four independent blocks, each with one independently seeded population
per mechanism and each of the three original start families (uniform, compact,
dispersed). Use the existing simulator and nominal dynamics, including the
0.05T mover step and exact lattice event sampling. Pair by block and family
for contrasts, with independent population and observation random streams.
Use root seed 28202001. Select 92 points with one fixed random priority
per identity across each trajectory. Retain native counts and treat any
window with a short frame as unscorable.

Use one scheduled 448-frame record per population. Observe every 128T
from 128T through 57,344T, keeping the 128T inherited observation spacing.
Score the first 192 frames for presence and early shape, the next 64 for
lagged gap power, and the last 192 for presence and late shape. The gap
contains samples spaced from 24,704T through 32,768T. The detector can
only assess the scheduled sampled interval. Apply the exact frozen power
and support-specific distance thresholds, without threshold fitting or
scanning alternative start times.

For each trajectory also score three observation controls. Uniform native
redraws use the original counts and identity-priority observation procedure,
with a fresh random configuration in each frame. A static replay repeats
the first eligible cloud. A transport replay keeps that cloud in both
endpoints and rigidly translates it by (3,1) spacings per observation during
the gap, wrapping on the torus. Static and transport controls share the
same initial cloud. Report their gates and distinguish controls with
insufficient endpoint signal. Report the within-frame gap power by epoch
as an interpretation diagnostic alongside the frozen lagged gap power.
The diagnostic cannot change the frozen call. A transport call demonstrates
that an observed coherence loss could be caused by movement.

Report counts by mechanism and start, individual component decisions,
overall calls on scorable records, and the paired difference per block
with all three starts represented. Report the native count range and
gap and endpoint scores, including the five shape-only misses from the
labelled holdout (5/384 known true returns). Do not treat synthetic gates
as accuracy estimates on natural trajectories or use a lack of calls as
evidence for equivalence. This comparison is descriptive, with the
population as the replication unit. Independent-dynamics ablations, other
scales and boundaries, and the proposal's full equivalence test remain open.
