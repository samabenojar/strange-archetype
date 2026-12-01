# Candidate feasibility and serial-dependence screen

The two [frozen bispectrum configurations](bispectrum-frozen.json) use
the 48 × 48 torus, unit-time observations, the original triad orbits and maximum absolute
coordinate distance. The 184-point threshold came from the original development panel and
passed fresh validation. The 92-point threshold came from fresh 256-frame development
and passed its independent holdout. In each stratum the screen accepts at least 29 of 32
matches per support pairing and at most 3 of 32 nonmatches per phase change.

## Feasibility pilot

Use four independent blocks, each with uniform, compact and dispersed starts for both
mechanisms. Seed the 24 runs from root 28181601. Use the nominal rates and parameters in the
[proposal](proposed-protocol.md), on the 48 × 48 torus. Draw starts independently at 461
points. The disk and size 96 lie outside the bispectrum calibration. In the square, sample
initial compact centres uniformly in physical area and wrap distances. Cap dispersed
initialization at one million proposals per run and report any failure.

The lattice uses exact Poisson thinning of independent site proposals, with
proposal rate 6.02 per site and a state-specific acceptance probability. For movers, update
positions with current heading and speed, turn with independent Gaussian angular increments
and update crowding memory by its exact decay given the counts at the step start. Use
0.05T steps. Compare with a 0.025T pilot on independent seeds as a diagnostic of count and
profile persistence, without using those runs to pick a timestep or relax the gate.

Record all native counts at integer times 0 through 639. Use the frozen windows listed in
the configuration. In each window and for each count, assign an independent fixed uniform
random priority to each identity and retain the lowest-priority points among those present.
Report the fraction of frames meeting the fixed count, native count summaries, the retained
shape profiles' lag-one correlations and effective frame counts. Any unavailable frame
disqualifies that window for the fixed-count configuration. Use all three profile coordinates.
Estimate integrated autocorrelation time as one plus twice the sum of the initial positive
sample autocorrelations through lag 32. A coordinate with effectively zero variance has an
unestimable time and disqualifies the dependence validation for that configuration. The
effective frame count is the window length divided by the estimated time.

## Labelled serial-dependence screen

Use fresh seeded synthetic match and nonmatch laws from the original holdout. For each count
and support set the retention probability using the ceiling of the 90th percentile of the
pilot's integrated autocorrelation times across all windows, runs and coordinates for that
support. With estimated time tau, set retention to (tau - 1)/(tau + 1). Record the effective
frame counts, selected times and probabilities. If a count is unavailable in any primary
pilot window, or dependence cannot be estimated, that count does not qualify for comparison.

Within an observation, draw one cloud at the start and independently repeat the preceding
cloud or refresh it from the same law with the support-specific probabilities. An origin
and square symmetry are independently drawn per record. The score is translation invariant,
so the retention affects the spatial profile in the same way whether the retained cloud is
stationary or moves by a common translation. This is a labelled stress test of dependent
measurements calibrated to the pilot's shape-profile persistence. It models retention of
whole clouds, which can differ from simultaneous turnover and motion within either
mechanism. Use root seed 28181602 for the 184-point screen and 28181603 for the 92-point
screen. Apply the frozen thresholds and acceptance criteria to all three strata.

A failed or unavailable configuration cannot advance. A pass establishes discrimination
under the pilot-calibrated persistence surrogate on the small torus. Before a mechanism
comparison, validate against labelled data with within-cloud turnover and motion and
verify the estimator's applicability to any additional geometry, scale and count policy.
The original full comparison additionally requires the proposal's spatial-change and
nontriviality gates, controls, and simultaneous blockwise decisions. It cannot proceed
on the basis of a spatial shape-only screen.
