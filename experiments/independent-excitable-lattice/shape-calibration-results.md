# Shape calibration results

**The revised shape test did not pass fresh validation. Neither emergence model was run.** This independent [synthetic test](shape-calibration-plan.md) diagnoses both an insensitive decision rule and limited sampling precision. It does not measure patterns produced by either candidate.

## Noiseless oracle

The continuum Bessel formula and independent phase-and-angle quadrature agreed to within \(3.13\times10^{-17}\) separation-wise RMS, including runs with different common phases. Both use the analytical disk-averaging factor. A nonzero distance means the descriptor sees the contrast in principle; a distance below the old 0.00933 ceiling means the old rule still calls it a match.

| Shape contrast | Old global RMS, noiseless | Revised max of separation-wise RMS, noiseless |
| --- | ---: | ---: |
| Previous development, sign flip | .0122629 | .0203555 |
| Previous holdout, sign flip | .0082733 | .0137331 |
| Previous holdout, quadrature | .0041367 | .0068665 |
| Fresh axial, sign flip | .0094897 | .0157521 |
| Fresh axial, quadrature | .0047448 | .0078761 |
| Fresh diagonal, sign flip | .0082454 | .0115291 |
| Fresh diagonal, quadrature | .0041227 | .0057645 |

The previous holdout's sign contrast was below the old decision ceiling **without any point sampling**, so sampling noise alone cannot explain its failure. The descriptor was nonzero, and the revised score increased the noiseless gap without choosing a single geometry from results. Diagonal waves on this torus have a different physical wavevector magnitude, not just a changed orientation; differences between these strata are not a rotation-invariance test in isolation.

## Sampling precision

Independent replicate distances below use the global RMS on the same radius-two coordinates, not the revised max score. Counts are points per frame.

| Count | Independent records per observation | Lattice–lattice RMS | Continuous–continuous RMS | Cross-support RMS |
| ---: | ---: | ---: | ---: | ---: |
| 184 | 6 | .0049745 | .0058874 | .0051151 |
| 184 | 12 | .0035427 | .0039769 | .0037763 |
| 92 | 6 | .0146638 | .0134248 | .0136625 |
| 92 | 12 | .0107336 | .0096082 | .0093521 |

The extra records reduced replicate noise. At 92 points, the noise remained large relative to the planted shape distances. For 12 records the signed excess of squared cross-support RMS over the mean squared within-support RMS was +0.0007681 at 184 points and −0.1630240 at 92 points, in units of \(10^{-4}\). The respective descriptive bootstrap intervals, [−0.0195996, 0.0205311] and [−0.3617031, 0.0376113], span zero. This does not establish equivalence of the observation supports. The comparison includes the distinct renderers and conditions on the probe geometry.

## Fresh holdout

Development match and nonmatch tails overlapped at both counts. The predeclared rule therefore locked max-score ceilings of **0.0068636** at 184 points and **0.0180883** at 92 points. Development and holdout had near-identical noiseless contrast strengths within each stratum. Holdout counts below are comparisons the revised test **called similar**, out of 16 each. A match needs ≥15; a nonmatch needs ≤1.

| Points | Wave | Lattice match | Continuous match | Cross-support match | Sign nonmatch | Quadrature nonmatch |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 184 | Axial | 16 | **14** | 16 | 0 | **5** |
| 184 | Diagonal | 16 | **14** | 16 | 1 | **9** |
| 92 | Axial | 16 | 15 | 16 | **12** | **14** |
| 92 | Diagonal | 16 | 16 | 16 | **8** | **15** |

The full-strength sign test improved at 184 points (13/32 false matches with the old rule on these draws, 1/32 with the revised score and budget). The weaker quadrature contrast still overlapped known matches, and at 92 points even the full-strength sign contrast did not separate. The improvement combines revised scoring, a changed threshold, and increased sampling; it is not an isolated estimate of the scoring change on sampled fields.

Next, test a more sample-efficient, rotation-aware third-order statistic on synthetic targets beyond these harmonic waves. Define the smallest relevant shape differences before selecting its settings, then validate at sparse counts on fresh data. Do not widen margins or pick an orientation after this holdout. The bounded-disk, varying-count, identity-preserving and joint-assay gates also remain open.

## Replay

```sh
exe=$(mktemp /tmp/strange-shape.XXXXXX)
trap 'rm -f "$exe"' EXIT
g++ -std=c++20 -O3 -Wall -Wextra -Werror experiments/independent-excitable-lattice/calibrate.cpp -o "$exe" && "$exe" --shape
```

Compiled with warnings as errors. The oracle check passed and both holdouts completed. The full command took 104.82 seconds and exited with the intentional failed-calibration status, 2.
