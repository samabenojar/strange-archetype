# Common forcing and oscillator synchrony

At the original 001L noise amplitude, both frozen oscillators contracted small full-state differences under identical environmental input. Trajectories starting half a cycle apart also ended closer in phase when they received the same Gaussian innovations. The 128 fresh input blocks met both practical margins in both models at 1,024 and 2,048 steps. [Protocol](protocol.md) · [Frozen dose selection](selection.md) · [Confirmation records](results/confirmation.json)

| Model | Horizon | Common-input mean log growth per step | Distant separation, independent minus shared |
| --- | ---: | ---: | ---: |
| Feedback candidate | 1,024 | −0.00232 [−0.00290, −0.00175] | 0.609 [0.409, 0.801] |
| Revised circle | 1,024 | −0.00320 [−0.00389, −0.00253] | 0.648 [0.460, 0.832] |
| Feedback candidate | 2,048 | −0.00253 [−0.00288, −0.00217] | 0.787 [0.641, 0.935] |
| Revised circle | 2,048 | −0.00322 [−0.00367, −0.00276] | 0.895 [0.743, 1.045] |

Brackets give Bonferroni-adjusted percentile intervals with approximately 95% coverage across the eight contrasts. The independent input block is the resampling unit. The horizons use overlapping data from the same trajectories. Growth uses steps 257 through the stated horizon. Distant separation averages 1−cos(phase difference) over the last 256 steps, on a scale from zero for matching phases to two for opposite phases.

## What changing the input did

At 2,048 steps the feedback candidate's distant separations averaged 0.930, 0.664 and 0.143 at input correlations 0, 0.5 and 1. The revised circle averaged 0.967, 0.715 and 0.072. With zero forcing, initially opposite phases stayed opposite in this test (mean score 2.000 in both systems at each horizon), and mean local slopes were within 0.000031 of zero.

Under fully shared nominal forcing, mean signed alignment of the original ±0.20-radian kicks fell from 0.447 to 0.086 between the shorter and longer windows for the candidate and from 0.382 to 0.037 for the circle. This readout describes retention of a signed offset. The separate growth experiment directly measured the response to small full-state displacements. The distant-start experiment assessed how far contraction extended across these particular initial phases. A finite average separation above zero remained at the longer horizon. The study did not test asymptotic synchronization, all starting states, or equivalence between models on these new measurements.

## Discovery and measurement limits

The 48-block discovery cohort selected dose 1. At half dose, candidate growth (−0.00075 per step) fell short of the −0.001 contraction margin. At 1.5 times nominal forcing, candidate excursions outside the calibration diagnostic bounds reached 26.88%, exceeding the 25% limit. Those dose outcomes are exploratory. The intermediate-correlation result is descriptive throughout. [Discovery records](results/discovery.json)

At the selected dose, nominal-holdout calibration excursions across the full horizon reached 13.16% for the candidate and 4.18% for the circle. Minimum phase eligibility across all blocks was 99.22%. The three perturbation sizes agreed within 0.00000035 per step. The rescaled differences stayed over 200 million machine epsilons of local scale, and fully shared distant-start separations never reached the numerical floor during either terminal window. Duplicate-state replay was exact; short extended-precision audits stayed below 1.6 × 10⁻¹⁵ at this dose. Radius and innovation checks quantify extrapolation, while the empirical result remains conditional on the two fixed models and white Gaussian inputs.

## Reproduction

The protocol and runner were frozen in `a8eb74c`; the dose and endpoint selection were committed in `c797d7c` before opening the confirmation seed. Use the commands in the [protocol](protocol.md) with fresh output paths and one BLAS thread. The discovery and confirmation archives contain per-block measurements, source hashes and innovation hashes. The full project suite passed all 341 tests.

Fresh discovery and confirmation replays reproduced both archived JSON files byte for byte.
