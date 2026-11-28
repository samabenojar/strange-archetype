# Support calibration and fresh labelled validation

This follow-up tests whether a simple calibration can remove support-dependent attenuation without trading away discrimination. It keeps the point count, cadence, three Fourier orbits, maximum-coordinate distance, and recurrence criteria from the [previous study](../measurement-revision/protocol.md). It doubles independent records from 16 to 32 per condition to reduce sampling noise. The actual excitable lattice and adaptive-mover outcomes are excluded from fitting, validation, and candidate comparison. Freeze this design and its implementation before generation. Commit the fitted gain and both development thresholds before fresh validation.

## Support calibration

Keep the continuous profiles unchanged. Subtract the exact expected uniform-lattice profile from the lattice profiles. The expectation equals the distinct-point statistic evaluated on all 2,304 sites because a uniform fixed-size subset makes every ordered distinct triple equally likely. Multiply each centered lattice coordinate by one gain. Fit each gain by least squares through zero against the analytic continuous oracle, using means over 1,536 independent 92-point product-weight lattice samples per field. Fit separate gains for the three targeted coordinates. The training panel uses the original development laws, each scaled by 0.75, 0.9, and 1.04, with targeted phases 0, π/2, and π. Archive every training mean and oracle. Require finite gains in [0.5, 2.0]. This is a calibration for the labelled lattice sampling law, not a general correction for correlated occupancy.

## Shape discrimination

Use the [labelled motion processes](../measurement-revision/protocol.md) with continuous local motion and lattice turnover. Use 32 independent stationary records of 64 frames at spacing 8 per condition and the five original pairings. Use the original development laws on a seed independent of the gain fit. Freeze a common distance threshold by the same development-only match q95 versus weakest nonmatch q10 rule. Also freeze the uncorrected detector's threshold by that rule at the same larger budget, as a paired diagnostic of the effect of correction. Retain the match q95 if tails overlap and record failure. Advance the corrected detector only if it has a development gap.

The fresh holdout uses independent streams and fields with new amplitudes and nuisance components. Apply no fitting or selection to holdout results. In each stratum, require ≥29/32 true matches for each support pairing and ≤3/32 false accepts of quadrature and reversal separately. In the corrected detector, lattice profiles receive the same frozen mapping regardless of the field. The uncorrected detector processes the same trajectories, with the same budget and its own locked threshold.

| Holdout field | Modes | Amplitudes | Nuisance phase |
| --- | --- | --- | --- |
| Axial | (2,0), (4,0), (1,3) | 0.50, 0.16, 0.05 | 0.74 |
| Diagonal | (2,2), (4,4), (3,1) | 0.48, 0.18, 0.05 | −0.43 |
| Two-dimensional | (2,0), (0,2), (2,2), (1,3) | 0.37, 0.39, 0.16, 0.05 | 0.53 |

Fundamental phases are zero. Change only the second harmonic (axial/diagonal) or the (2,2) sum mode (two-dimensional) in nonmatches.

## Recurrence with connected trajectories

Run on fresh, separately seeded two-dimensional labelled trajectories. Use the holdout base shape A and its sign reversal B. Use 32 blocks per support, each with 32 independent trajectories observed through all four epochs. Each epoch is 768 time units. At its start, change the target density when the labels change and carry all positions and identity histories forward. Skip the first 256 time units in every epoch and average the next 64 observations at cadence 8. Use the same physical schedule for both supports and all cases. Starting at A in each block use A–B–A–B for positives, A–A–A–A for the stationary stochastic control, and A–B–A–A for the one-off control. Include the static and rigid drift sentinels on fresh clouds. These externally forced density changes test observable recurrence across physically connected paths. They do not test spontaneous cycling.

Use the already fixed A–B–A–B rule. All four profiles need magnitude ≥0.003. Both same-regime distances must be within the frozen similarity threshold, and all four between-regime distances must exceed max(0.004, threshold). Require ≥29/32 positives and ≤3/32 for each control on each support. Report early and late epoch profile means for the connected cases as a transition diagnostic. Keep every result.

## Decision

Advance the labelled assay only if the support fit, corrected development, corrected shape holdout, and corrected recurrence gates all pass. A labelled pass still requires measurement-coverage testing on the actual mechanisms and a separately frozen comparison protocol. In particular, support correction is calibrated on product-weight lattice occupancy and has no established validity for active clusters. Scheduled alternation will miss cycles with irregular timing or phases unsynchronized to the observation clock. The older 184-point and 92-point IID results remain available as reference benchmarks.
