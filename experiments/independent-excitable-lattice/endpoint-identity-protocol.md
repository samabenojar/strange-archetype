# Endpoint shape identity on stationary planted fields

The [previous holdout](support-disappearance-results.md) rejected all 384
continuous-persistence controls with its power gates. Its endpoint comparison
accepted the 90° two-dimensional replacement in 12 of 32 mover blocks under
each renderer. This follow-up studies whether averaging complex Fourier
coefficients within a stationary endpoint and preserving their relative phase
improves discrimination.

Reuse the 48 × 48 torus, 92 points per frame, 96/64/96 epochs, all seven paths,
and both supports and dependence renderers in the
[support-disappearance protocol](support-disappearance-protocol.md).
Each label uses a fixed orientation and origin within its trace. Independently
rendered labels can differ in orientation and origin. The independent block is
the unit of replication.

For each endpoint use the empirical Fourier coefficient averaged over all
points and frames. Keep the complex product of the coefficients at a and b
with the conjugate coefficient at a+b. Include the 12 unordered pairs obtained
from the three historical generating pairs under the eight square symmetries.
For each square symmetry, compute the largest absolute coordinate difference
between the endpoints. Take the minimum across symmetries. A fixed translation
cancels in each product. This assay measures shape at the specified frequencies.
Within-window drift, across-support matches, and actual mechanism observations
remain pending.

Use 32 development blocks per pattern × renderer with seed 28201701 and the
previous support-disappearance development fields. Per support, take the
midpoint of the pooled A0A 95th percentile and the smallest A0B or A0C 10th
percentile among cells. Require a positive gap on each support before freezing
thresholds and opening the holdout. Record the hashes of the code, development
data, and historical freeze.

Use seed 28201702 for 32 fresh blocks per pattern × renderer. The fresh axial
amplitudes are 0.485 and 0.175. The diagonal amplitudes are 0.495 and 0.167.
The two-dimensional amplitudes are 0.35, 0.39, 0.17 and 0.06, with nuisance
mode (1,4) at phase 0.53. Use the same label phases and halve amplitudes for W.

Score endpoint identity before applying the frozen power limits. In each
pattern × renderer × support cell require at least 29 of 32 A0A accepts and
at most 3 of 32 accepts for each replacement A0B and A0C. Also report power-only
and combined accepts and both historical rules on identical observations.
For the combined rule require at least 29 A0A accepts and at most 3 accepts for
each other path in every cell. A passing synthetic holdout leaves the proposed
mechanism comparison pending further coverage work.
