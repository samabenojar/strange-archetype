# Spatial mechanism feasibility findings

**Decision: revise measurement.** Both mechanisms ran at the proposed nominal parameters on the 48 × 48 torus. The 184 × 128 budget lacked complete lattice windows. The 92 × 256 budget was count-feasible for both mechanisms, but mover persistence exceeded the stress panel's coverage and known synthetic matches were frequently rejected under dependence. The full comparison was neither frozen nor run. The pilot provides no conclusion on whether the mechanisms develop similar higher-order organization.

## Observations and dependence

Four independent uniform starts per mechanism were observed at integer physical times. The table refers to scheduled late windows. A complete window met its fixed count in every frame.

| Mechanism | Points × frames | Native points per frame | Frames meeting count | Complete windows | Covered by dependence screen | Median lag-1 profile correlation | Median effective frames |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Excitable lattice | 184 × 128 | 141–343 | 986/1,024 | 0/8 | Unavailable | Unavailable | Unavailable |
| Excitable lattice | 92 × 256 | 141–343 | 1,024/1,024 | 4/4 | 4/4 | 0.103 | 231.2 |
| Adaptive movers | 184 × 128 | 461 | 1,024/1,024 | 8/8 | 1/8 | 0.949 | 10.8 |
| Adaptive movers | 92 × 256 | 461 | 1,024/1,024 | 4/4 | 0/4 | 0.965 | 13.4 |

The full lattice trajectories ranged from 111 to 1,084 active sites. Late native lattice count lag-one correlation ranged from 0.53 to 0.68 across scheduled windows. With fixed identity priorities, consecutive 92-point lattice frames shared 35.9% of the selected sites on average. Mover frames retained all selected identities and their spatial profiles still varied. The mover count series was constant. Profile correlations and effective frames summarize all three coordinates in complete windows. The effective-frame estimate uses eight batches and is descriptive. For movers, estimates ranged from 8.0 to 20.7 at 184 points and from 7.8 to 39.6 at 92 points. Neither a high native count nor a nominal frame budget guarantees measurement precision. [Recorded trial data](results.json)

The paired mover timestep refinement changed the late mean speed from 0.35158 to 0.35088 lattice spacings per time unit, an absolute difference of 0.00070 against the 0.05 screen. This validates the prespecified mean-speed check for one seed. It leaves convergence of the bispectrum profile with timestep untested.

## Measurement validity

The unchanged detector passed all six fresh IID strata. At 0.5 retention, just two of six strata passed. At 0.9 retention, all six strata failed. Entries below summarize the range of accepted matches across the three strata and three support pairings and the maximum accepted nonmatches within each phase family. Each group has 32 trials, with ≥29 matches and ≤3 nonmatches required.

| Points × frames | Retention | Strata passed | True matches accepted | Quadrature false accepts, max | Reversal false accepts, max |
| --- | ---: | ---: | ---: | ---: | ---: |
| 184 × 128 | 0 | 3/3 | 30–32 | 0 | 0 |
| 184 × 128 | 0.5 | 2/3 | 28–32 | 1 | 0 |
| 184 × 128 | 0.9 | 0/3 | 11–20 | 6 | 0 |
| 184 × 128 | 0.99 | 0/3 | 1–15 | 6 | 3 |
| 92 × 256 | 0 | 3/3 | 31–32 | 0 | 0 |
| 92 × 256 | 0.5 | 0/3 | 25–31 | 2 | 0 |
| 92 × 256 | 0.9 | 0/3 | 8–14 | 7 | 0 |
| 92 × 256 | 0.99 | 0/3 | 0–6 | 4 | 2 |

The controlled stress test preserves known spatial laws while repeating whole lattice clouds and letting individual continuous points persist or refresh. The chosen retention probabilities have different meanings on the two supports. These processes do not reproduce excitable fronts or adaptive trajectories. In particular, their batch-variance coverage was too low for most observed mover windows. The IID calibration remains informative about the three fixed spatial coordinates under its original sampling law, with a verified blind spot for a harmonic with fundamental (3,0). Its thresholds cannot be relied on for a mechanism comparison at the tested cadence. The independently generated [lattice checkpoint](../../../../strange-archetypes-independent-excitable-lattice/experiments/independent-excitable-lattice/feasibility-results.md) at commit `9674ac6` also found incomplete 184-point lattice windows and a failed 92-point dependence screen, using more start families and a different retention model.

## Follow-up decision

Keep both IID configurations as reference benchmarks. Develop candidate observation schedules or estimators on separate calibration runs, prioritizing the count-feasible 92-point setting and explicitly testing physical lag and finite-window bias under continuous motion and lattice turnover. Any revised budget or threshold needs independent labelled validation at the intended cadence, with the original acceptance rules fixed in advance. Before confirmation, freeze nontriviality, equivalence, recurrence and control criteria at the independent-run level. The present pilot provides evidence for choosing a measurement development direction only.

## Validation and reproduction

- All 231 repository tests passed, including four focused simulation and measurement checks.
- The estimator passed explicit distinct-index, translation, square-symmetry, uniform-field and analytic phase-shift checks. All three archived IID panels replayed their available distances and decisions exactly.
- Recalculation from the archived block distances reproduced every synthetic acceptance count and decision. The output configuration and its SHA-256 match the frozen input.
- [Frozen pilot protocol](protocol.md), [configuration](config.json), [complete pilot results](results.json) and [reproduction commands](reproduction.md).
