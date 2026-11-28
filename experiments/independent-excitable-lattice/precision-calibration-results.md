# Precision calibration results

**The fresh validation failed the three-point shape test.** Increasing precision recovered every planted match, on the same support and across supports. It also separated every tested wavelength and rate change. It did not reliably distinguish the harmonic sign change. The [design and decision rule](precision-calibration-plan.md) were fixed before the run; neither emergence model was run.

## Sampling and representation

At the original budget, two independent records of the same reference law **on the same support** already differed by more than the original Stage 0 margins in RMS. At equal count, increasing the probe radius and averaging independent records reduced all three distances. These are RMS over independent blocks, not standard errors.

| Reference law and budget | Same lattice (pair / triple / change) | Same continuous | Across supports |
| --- | --- | --- | --- |
| Both radii, one record | .03447 / .05892 / .04011 | .03829 / .07374 / .04063 | .03673 / .06812 / .03970 |
| Radius two, one record | .01753 / .01209 / .01637 | .01889 / .01509 / .01805 | .02131 / .01404 / .01843 |
| Radius two, six records | .00686 / .00507 / .00649 | .00779 / .00616 / .00711 | .00871 / .00542 / .00759 |

Same-law noise floors for all four patterns at the retained radius-two, six-record budget:

| Underlying law | Same lattice (pair / triple / change) | Same continuous | Across supports |
| --- | --- | --- | --- |
| Reference | .00686 / .00507 / .00649 | .00779 / .00616 / .00711 | .00871 / .00542 / .00759 |
| Changed wavelength | .00532 / .00474 / .00525 | .00603 / .00478 / .00621 | .00612 / .00500 / .00596 |
| Changed shape | .00731 / .00521 / .00654 | .00741 / .00569 / .00698 | .00794 / .00545 / .00656 |
| Changed dynamics | .00784 / .00520 / .00898 | .00990 / .00581 / .01108 | .00753 / .00537 / .00888 |

For the pooled reference law, after subtracting the same-support replicate noise, the signed excess cross-support squared distances were +0.22061, −0.02412, and +0.11257 in units of \(10^{-4}\). Descriptive block-bootstrap 95% intervals were [0.06766, 0.38561], [−0.06259, 0.01609], and [0.02581, 0.20232]. This is evidence of a residual difference in mean pair and change profiles in this setup, not proof that lattice discretisation alone caused it. The estimand includes renderer and estimator effects. The intervals condition on the chosen probe layout, are not multiplicity-adjusted, and some other pattern/budget estimates were negative despite a nonnegative population target. Do not clip them or interpret them as negative bias magnitudes.

## Fresh validation

Development thresholds: pair **0.04337**, triple **0.00933**, change **0.01903**. All three designated development contrasts had positive percentile gaps. Thresholds were not changed after holdout generation. The original ceilings were diagnostic on the same larger-probe, pooled observations.

| Holdout family | Called similar, original ceilings | Called similar, revised thresholds | Changed feature alone rejected | Gate |
| --- | ---: | ---: | ---: | --- |
| Lattice vs lattice match | 32/32 | 32/32 | n/a | Pass |
| Continuous vs continuous match | 32/32 | 32/32 | n/a | Pass |
| Lattice vs continuous match | 32/32 | 32/32 | n/a | Pass |
| Different wavelength | 0/32 | 0/32 | 32/32 | Pass |
| Different three-point shape | 20/32 | 17/32 | 15/32 | **Fail** |
| Different dynamics | 0/32 | 0/32 | 32/32 | Pass |

The useful next test is to isolate the three-point descriptor: compute its expected separation for planted contrast strengths with effectively noiseless intensity fields, then return to sampled fields. If the distinction is already small before sampling, develop a more sensitive rotation-neutral three-point descriptor rather than only increasing record count. If it is large, increase precision against the measured replicate floor. Either path needs a new holdout; the present results do not calibrate other counts, geometries, or real tracks and do not reopen the population comparison.

## Replay

From the repository root:

```sh
exe=$(mktemp /tmp/strange-precision.XXXXXX)
trap 'rm -f "$exe"' EXIT
g++ -std=c++20 -O3 -Wall -Wextra -Werror experiments/independent-excitable-lattice/calibrate.cpp -o "$exe" && "$exe" --precision
```

Compilation passed with warnings treated as errors. The program printed all 36 pattern/budget/profile noise and interval rows, followed by development and holdout decisions. It completed in 56.81 seconds including compilation and returned its intentional failed-calibration status, 2. The original Stage 0 result remains separate.
