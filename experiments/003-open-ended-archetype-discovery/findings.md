# Experiment 003 findings

**Confirmed recurrence.** The independently seeded confirmation cohort reproduced positive nearest-neighbor co-activation in 32 of 32 runs from each unstructured start distribution. The candidate is the within-frame covariance of the active indicators at adjacent sites, averaged over all sites, axial directions, and scheduled late frames. Recognition compares that covariance with the null distribution for uniform placement at each frame's actual active count.

| Confirmation start | Recognized | Exact 97.5% lower bound | Mean run covariance | Range of run covariances |
| --- | ---: | ---: | ---: | ---: |
| Independent Bernoulli | 32/32 | 0.8911 | 0.01953 | 0.01940–0.01981 |
| Uniform fixed count | 32/32 | 0.8911 | 0.01957 | 0.01942–0.01971 |

The planned threshold was 30 of 32 in both families. The two one-sided exact intervals, each extending from 0.8911 to 1, give at least 95% simultaneous coverage by Bonferroni. No runs were excluded. Confirmation cutoffs ranged from 0.000380 to 0.000385. The spatial score is invariant to toroidal translation at every frame, including rigid motion between frames.

The evidence supports recurring local clustering in this 48 × 48 lattice at its nominal rates. Different spatial shapes can yield the same nearest-neighbor covariance. Establishing a particular morphology, its persistence as an individual object, or its identity across runs would require additional measurements.

## Discovery and freeze

Spatial distances 1, 2, and 4 and temporal lags 1, 2, and 4 each qualified in 32 of 32 discovery runs in both families after Holm correction. The fixed tie-break selected spatial distance 1. Spatial distances 8 and 12 had no calls. Temporal lag 8 had 20 and 16 calls, and lag 16 had two and zero calls, for the Bernoulli and fixed-count families respectively. Only the selected measurement was scored in confirmation.

The [protocol](protocol.md), [config](config.json), and [preflight record](results/preflight.json) were committed at `ef1e2e4` before discovery. The [candidate](results/candidate.json) and [discovery scores](results/discovery-records.json.gz) were committed at `fd5ee29` before confirmation. The [confirmation decision](results/confirmation.json) binds the candidate and [confirmation scores](results/confirmation-records.json.gz) by SHA-256. Score hashes apply to the decompressed JSON. The audit verified the raw field hashes and recomputed scores for all 128 runs. Packed active fields and the compiled simulator are in the discovery worktree's ignored directory `.research/runs/run.74j16U0d/003/`.

Before discovery, preflight passed legacy byte comparisons, initial count and observation schedule checks, exact spatial null moments on a small torus, rigid transport, and known alternating activity. Across 128 independent synthetic null records, there were zero spatial false calls per measurement and zero to two temporal calls per measurement. The full repository suite passed all 271 tests.

## Proposed test of local coupling

Use a new cohort with three arms. Repeat the full lattice, disable neighbor coupling at the original spontaneous rate, and disable coupling while raising only the spontaneous rate to match overall active fraction. Retain the torus, initial distributions, active exit and recovery rates, observation schedule, and frozen nearest-neighbor recognition rule. The original-rate control tests the combined effect of removing coupling and changing activity. The matched control tests whether local clustering declines when mean activity is held comparable.

For zero coupling, a site spends mean times `1/h`, 1, and 5 in its successive states, so its stationary active fraction is `p = h/(1 + 6h)`. Estimate the full lattice's late active fraction from a separate calibration cohort of 16 runs per family. Use its pooled mean to set `h = p/(1 - 6p)` if `p < 1/6`. The confirmation cohort averaged about 10.24% active, which gives a feasibility estimate of `h ≈ 0.266`. The separate calibration sets the actual rate.

Freeze that rate and fresh seed lists before evaluation. Use 32 independent runs per arm and start family. Verify that the matched and full arms differ by at most 0.005 in mean late active fraction in each family, with multiplicity-adjusted intervals for the differences contained within ±0.005. Compare recurrence rates by family using simultaneous one-sided exact bounds on full-arm and control-arm proportions. A lower bound above 0.10 for the recurrence-rate advantage over the activity-matched control, in both families, would support a contribution from local coupling under this intervention. Report an unsuccessful activity match or an imprecise recurrence contrast as unresolved. A reduction against the original-rate control alone leaves the effect of changed mean activity unresolved. These intervention runs remain unperformed.
