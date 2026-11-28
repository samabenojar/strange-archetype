# Milestone 1E: Environmental robustness and structural persistence

| Question | Frozen decision |
|---|---|
| A: finite impulse recovery | **supported** |
| B: geometric robustness at σ=.5 | **unsupported** |
| C: cross-history consistency at σ=.5 | **supported** |
| D: specificity against all three controls at σ=.5 | **unsupported** |

The test is against a deterministic reference polygon in physical `(x,h)` coordinates. A noisy run can pass the aggregate test without following the same path; it does not make the reference invariant under forcing.

## Quality gates

Reference gate: passed. Modal gap 0.001296 rad; origin distance 0.277; maximum one-step defect 5.182e-05.

Stable linear resonator spectral radius: 0.94736477 (parameters in `summary.json`).

| σ | Seed check | Deterministic gate | Valid model cells | Precision difference |
|---:|---|---|---|---:|
| 0 | pass | pass | candidate, baseline, linear, ablated | not audited |
| 0.05 | pass | pass | candidate, baseline, linear, ablated | not audited |
| 0.2 | pass | pass | candidate, baseline, linear, ablated | not audited |
| 0.5 | pass | pass | candidate, baseline, linear, ablated | 4.163e-16 (pass) |
| 0.9 | pass | pass | candidate, baseline, linear, ablated | not audited |

## A: Environmental impulses

Durable recoveries: **96/96** fixed phase/magnitude trials. Invalid trials: 0. Maximum final absolute wrapped phase difference: 1.204 rad. Geometric return does not require phase return.

| Signed impulse | Durable returns / phases | Peak distance: median | Recovery steps: median, min–max |
|---:|---:|---:|---:|
| -0.5 | 16/16 | 0.1847 | 32, 1–65 |
| -0.2 | 16/16 | 0.07577 | 27, 7–38 |
| -0.05 | 16/16 | 0.01947 | 14, 1–17 |
| +0.05 | 16/16 | 0.01947 | 14, 1–17 |
| +0.2 | 16/16 | 0.07582 | 27, 7–38 |
| +0.5 | 16/16 | 0.1847 | 32, 1–65 |

## B/C/D: Independent pair decisions

Only σ=.5 is confirmatory. For the other noise strengths counts, intervals and tails are descriptive applications of the same rules. Intervals are 95% Wilson; tails use the exact one-sided binomial test. D requires all three contrasts.

| σ | Endpoint | Successes / pairs | Wilson interval | Exact tail | Status |
|---:|---|---:|---|---:|---|
| 0 | B | 32/32 (32 usable) | [0.893, 1.000] | 2.328e-10 | supported (descriptive) |
| 0 | C | 32/32 (32 usable) | [0.893, 1.000] | 2.328e-10 | supported (descriptive) |
| 0 | baseline | 0/32 (0 usable) | n/a | n/a | inconclusive (descriptive) |
| 0 | linear | 0/32 (0 usable) | n/a | n/a | inconclusive (descriptive) |
| 0 | ablated | 0/32 (0 usable) | n/a | n/a | inconclusive (descriptive) |
| 0.05 | B | 32/32 (32 usable) | [0.893, 1.000] | 2.328e-10 | supported (descriptive) |
| 0.05 | C | 32/32 (32 usable) | [0.893, 1.000] | 2.328e-10 | supported (descriptive) |
| 0.05 | baseline | 32/32 (32 usable) | [0.893, 1.000] | 2.328e-10 | supported (descriptive) |
| 0.05 | linear | 32/32 (32 usable) | [0.893, 1.000] | 2.328e-10 | supported (descriptive) |
| 0.05 | ablated | 32/32 (32 usable) | [0.893, 1.000] | 2.328e-10 | supported (descriptive) |
| 0.2 | B | 32/32 (32 usable) | [0.893, 1.000] | 2.328e-10 | supported (descriptive) |
| 0.2 | C | 32/32 (32 usable) | [0.893, 1.000] | 2.328e-10 | supported (descriptive) |
| 0.2 | baseline | 32/32 (32 usable) | [0.893, 1.000] | 2.328e-10 | supported (descriptive) |
| 0.2 | linear | 31/32 (32 usable) | [0.843, 0.994] | 7.683e-09 | supported (descriptive) |
| 0.2 | ablated | 0/32 (32 usable) | [0.000, 0.107] | 1 | unsupported (descriptive) |
| 0.5 | B | 0/32 (32 usable) | [0.000, 0.107] | 1 | unsupported |
| 0.5 | C | 32/32 (32 usable) | [0.893, 1.000] | 2.328e-10 | supported |
| 0.5 | baseline | 0/32 (32 usable) | [0.000, 0.107] | 1 | unsupported |
| 0.5 | linear | 0/32 (32 usable) | [0.000, 0.107] | 1 | unsupported |
| 0.5 | ablated | 0/32 (32 usable) | [0.000, 0.107] | 1 | unsupported |
| 0.9 | B | 0/32 (32 usable) | [0.000, 0.107] | 1 | unsupported (descriptive) |
| 0.9 | C | 32/32 (32 usable) | [0.893, 1.000] | 2.328e-10 | supported (descriptive) |
| 0.9 | baseline | 0/32 (32 usable) | [0.000, 0.107] | 1 | unsupported (descriptive) |
| 0.9 | linear | 0/32 (32 usable) | [0.000, 0.107] | 1 | unsupported (descriptive) |
| 0.9 | ablated | 0/32 (32 usable) | [0.000, 0.107] | 1 | unsupported (descriptive) |

## Geometry and time-order summaries

Entries are medians of member summaries, not pooled time-point inference. `d50` is median Euclidean curve distance; `amp50` is median physical norm. `R24` is lag-24 full-state recurrence, not the original cross-run statistic. Shuffling preserves the state cloud exactly and destroys time ordering; it does not preserve autocorrelation.

| σ | Condition | d50 | Tube .05 | Tube .10 | amp50 | R24 | Shuffled R24 | Half-block TV |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | candidate | 1.944e-05 | 1 | 1 | 0.4877 | 1 | 0.07613 | 0.003418 |
| 0 | baseline | 0.277 | 0 | 0 | 3.126e-61 | 1 | 1 | 0.004395 |
| 0 | linear | 0.277 | 0 | 0 | 5.246e-61 | 1 | 1 | 0.001953 |
| 0 | ablated | 0.4336 | 0 | 0 | 0.9314 | 1 | 1 | 0 |
| 0.05 | candidate | 0.02756 | 0.7614 | 0.964 | 0.4719 | 0.4234 | 0.05648 | 0.05127 |
| 0.05 | baseline | 0.2391 | 0 | 0 | 0.09458 | 0.352 | 0.3401 | 0.02783 |
| 0.05 | linear | 0.2288 | 0.0002441 | 0.00708 | 0.1118 | 0.3044 | 0.2517 | 0.03564 |
| 0.05 | ablated | 0.4292 | 0 | 0 | 0.9269 | 0.8973 | 0.8961 | 0 |
| 0.2 | candidate | 0.08889 | 0.2915 | 0.55 | 0.4908 | 0.05133 | 0.02554 | 0.06372 |
| 0.2 | baseline | 0.129 | 0.1832 | 0.382 | 0.291 | 0.04936 | 0.05034 | 0.0625 |
| 0.2 | linear | 0.1429 | 0.1823 | 0.3558 | 0.4495 | 0.02394 | 0.01965 | 0.06665 |
| 0.2 | ablated | 0.3345 | 0.05518 | 0.1118 | 0.8244 | 0.1097 | 0.05918 | 0.1401 |
| 0.5 | candidate | 0.1659 | 0.1544 | 0.308 | 0.625 | 0.01866 | 0.01744 | 0.06372 |
| 0.5 | baseline | 0.1297 | 0.2025 | 0.3953 | 0.5051 | 0.021 | 0.02112 | 0.06104 |
| 0.5 | linear | 0.6377 | 0.05237 | 0.1023 | 1.116 | 0.003929 | 0.003193 | 0.05322 |
| 0.5 | ablated | 0.2584 | 0.09229 | 0.1859 | 0.7446 | 0.01694 | 0.01658 | 0.08545 |
| 0.9 | candidate | 0.2409 | 0.1049 | 0.2114 | 0.7567 | 0.01744 | 0.01719 | 0.0542 |
| 0.9 | baseline | 0.201 | 0.1307 | 0.257 | 0.6876 | 0.0178 | 0.01744 | 0.05542 |
| 0.9 | linear | 1.548 | 0.01611 | 0.03174 | 2.05 | 0.0009823 | 0.0009823 | 0.03979 |
| 0.9 | ablated | 0.2902 | 0.08472 | 0.1699 | 0.8033 | 0.01498 | 0.0151 | 0.06104 |

| σ | Candidate pair TV | Pair amplitude difference | Pair R24 difference | Δ vs baseline | Δ vs linear | Δ vs ablated |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.001953 | 0.0001777 | 0 | 1 | 1 | 1 |
| 0.05 | 0.03735 | 0.006298 | 0.01375 | 0.9627 | 0.9564 | 0.9628 |
| 0.2 | 0.04688 | 0.01257 | 0.006262 | 0.1688 | 0.1941 | 0.4351 |
| 0.5 | 0.04492 | 0.01133 | 0.001719 | -0.08734 | 0.2048 | 0.1234 |
| 0.9 | 0.03601 | 0.01254 | 0.002947 | -0.04431 | 0.1784 | 0.04199 |

D requires both margins in the same pair. The return component is the maximum normalized ordered-minus-shuffled return excess over the same lag range for every trace. The forced comparison does not apply at σ=0.

| σ | Control | Occupancy margin passes | Return margin passes | Median paired normalized return-excess difference |
|---:|---|---:|---:|---:|
| 0 | baseline | 32/32 | n/a | n/a |
| 0 | linear | 32/32 | n/a | n/a |
| 0 | ablated | 32/32 | n/a | n/a |
| 0.05 | baseline | 32/32 | 32/32 | 0.6307 |
| 0.05 | linear | 32/32 | 32/32 | 0.649 |
| 0.05 | ablated | 32/32 | 32/32 | 0.659 |
| 0.2 | baseline | 32/32 | 32/32 | 0.1075 |
| 0.2 | linear | 32/32 | 31/32 | 0.09577 |
| 0.2 | ablated | 32/32 | 0/32 | -0.2598 |
| 0.5 | baseline | 0/32 | 0/32 | 0.01008 |
| 0.5 | linear | 32/32 | 0/32 | -0.01643 |
| 0.5 | ablated | 31/32 | 0/32 | -0.07295 |
| 0.9 | baseline | 0/32 | 0/32 | 0.001607 |
| 0.9 | linear | 32/32 | 0/32 | -0.02663 |
| 0.9 | ablated | 0/32 | 0/32 | -0.008955 |

## Interpretation and recommendation

A measures restoring geometry after removal of a finite disturbance. B requires broad coverage of the reference under uninterrupted drive. C measures repeatability of a finite-window binned distribution, not synchronization, equality of path laws, or preservation of the deterministic curve. D is limited to the prespecified simpler alternatives and conjunction of geometry and reference-free ordering; the stable resonator is matched in pole criteria and input coefficient, not output variance. Normalized return excess adjusts for overall amplitude scale and static occupancy, not all linear dynamics or all distributional differences.

A negative control comparison does not establish equivalence. Noise-driven robustness does not identify an invariant random curve, and neither periodicity nor chaos is classified here. Milestone 1C remains unsupported on its separate noisy prediction test; 1D motion type remains unresolved.

Defer higher-order confirmation at nominal forcing. A separately frozen study can test alternative force scales or amplitude-matched controls, and must define higher-order organization independently. Do not begin agent-based Milestone 2.

## Figures and replay

- [Deterministic reference and fixed phase-0 impulse trajectories](impulse_paths.png)
- [Distance to the reference after each phase-0 impulse](impulse_distance.png)
- [Recovery times across all disturbance magnitudes and phases](phase_recovery.png)
- [Candidate lagged state-space occupancy under each noise level](noise_geometry.png)
- [Occupancy of the two geometric tubes across noise strengths](noise_occupancy.png)
- [Fixed independently driven examples and all-pair geometry statistics](independent_histories.png)
- [Matched nominal controls: geometry and temporal effects of shuffling](controls.png)

See [protocol](protocol.md), [config](config.json), [simulation manifest](manifest.json), [publication manifest](publication-manifest.json), and [numerical summary](summary.json). `members.csv` and `pairs.csv` retain individual results; NPZ files retain original drives and states. The report is rendered from saved data without simulation.
