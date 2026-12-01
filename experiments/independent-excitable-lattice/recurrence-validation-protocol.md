# Spacing, matched reliability, and pattern return

This is a new measurement study. The [failed feasibility checkpoint](feasibility-results.md)
and its [frozen settings](bispectrum-frozen.json) remain the historical record. The new
study uses 92 points on the 48 × 48 torus, the original three bispectrum coordinates, and
at most 256 observations per record. All times are in the common model unit T.

## Development

Replay the 24 primary feasibility runs, using the original seeds, and extend the same
sequences to time 2175. Fix identity priorities for the analysis interval starting at 128.
Compare lags 1, 2, 4, 8, 16, 32, 64 and 128 for both supports and all coordinates. Estimate
information both for a fixed budget of 16 and for the available samples in the fixed full
interval. Stop the autocorrelation sum at the first nonpositive sample correlation. Apply
the finite-budget taper 1 minus lag index divided by observations. Report medians over
run-coordinate combinations. Treat these as descriptive estimates, with the continuation
and the short pilot sharing trajectories.

Develop at common cadences 16, 32, 64 and 128, using 12 independent blocks in each
pattern × renderer cell. At each cadence and support, freeze the renewal retention
parameter at the larger of the 90th percentile of the pilot's lagged profile correlation
and the old checkpoint's one-step geometric retention raised to the cadence. The
16-observation pilot and the 256-observation panel have different purposes. The pilot
measures serial dependence within its observed horizon. The labelled panel models
dependence over the longer record implied by sampling 256 times at the chosen cadence.

Use two renderers. The renewal renderer repeats a whole point cloud with the specified
retention and refreshes from the original lattice or continuous law otherwise. The partial
renderer draws a keep mask independently per identity, retaining each with the same
parameter. On the lattice, resample the other positions conditional on the retained sites
and on all points being distinct. This is a blocked Gibbs update of the product of the
site intensity weights conditioned on distinct sites and fixed count. For movers, update
by wrapped Gaussian proposals with standard deviation 0.5 spacings per observation with
Metropolis acceptance under the labelled intensity. Independently refresh nonretained
positions from that intensity. Both renderers preserve their stationary observation laws.
Both work in the frame of the planted pattern. A common translation can occur between
observations without changing the score. Report realized lag-one correlations. The partial
renderer exercises within-cloud updates with the same retention input. Its output
correlation can differ from the pilot, and it is a synthetic sensitivity model for the
observation process.

## Scoring and selection

For shape comparisons, average each 256-frame profile and take the largest absolute
coordinate difference. Compare independent true matches and 90° and 180° nonmatches
within and across supports. For cross-support nonmatches, plant the change on each support
in turn and count the block as a false accept if either passes. Compare common thresholds
first. If the pooled same-shape 95th percentile and the smallest nonmatch 10th percentile
over cells overlap, use separately developed thresholds for the three support pairings.
Each threshold is the midpoint of its two quantiles. Keep all cells and phase changes
separate in the holdout decision.

For pattern return, treat observations [0,80), [88,168) and [176,256) as early,
interruption and late epochs. Independently rendered phase regimes can change between
epochs. Unchanged epochs in a path reuse the appropriate pieces of the same stationary
record. Freeze two limits on the largest absolute coordinate distance. The early-to-late
distance must be at or below the return limit, and both adjacent distances must exceed the
departure limit. This operationally detects shape returning after a sampled departure.
Persistent or translating shapes with the same fingerprint should fail it. Accept ABA
(a 90° phase change followed by return) and A0A (collapse to a uniform field then return).
Reject AAA (persistent shape), ABB (one-way change), ABC (changes without return), and
000 (uniform throughout). A, B, C denote phases 0, π/2 and π. This rule concerns the
sampled morphology. Rapid changes between epochs, some unrepresented wavelengths,
and dynamics with the same profile remain unresolved.

Calibrate return and departure limits by the same pooled lower q95 and smallest upper
q10 midpoint rule, falling back to separate limits per support only when there is no
common gap. For return, the lower reference group is ABA, A0A, AAA and 000 and the
upper group is ABB and ABC. For departure, lower is AAA, ABB and 000 and upper
is ABA, A0A and ABC. Select the smallest cadence with positive gaps and at least 11/12
true accepts and at most 1/12 false accepts in every development cell. If none clears
development, freeze the cadence with the fewest failed cells, breaking ties on the
largest minimum gap and then shorter cadence. Treat its holdout as diagnostic.

## Fresh holdout and scope

The [freeze](recurrence-validation-frozen.json) records the selected cadence, cutoffs,
and holdout seed. Use 32 fresh independent blocks per cell. The holdout travelling
wave amplitudes are 0.50 and 0.165, and the two-dimensional amplitudes are 0.37, 0.38,
0.155 and 0.07. Its nuisance mode is (1,3) at phase 0.81 and its common velocity is
(0.29,0.14). The holdout requires at least 29/32 true accepts and at most 3/32 false
accepts in **every** cell. A development failure remains a failure of eligibility,
irrespective of diagnostic holdout outcomes. A pass would concern these labelled shape
and recurrence contrasts on the small torus. Long-duration count feasibility, native
variable counts, disk and larger-domain validation, and actual cross-mechanism
organization are outside this study.
