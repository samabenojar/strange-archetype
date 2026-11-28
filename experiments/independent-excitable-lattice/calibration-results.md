# Stage 0 results: stop before candidate generation

The [predeclared calibration gate](calibration-plan.md) **failed**. Neither candidate was run, the confirmation protocol was not frozen, and the disk and larger domain were not evaluated. This is a measurement failure, not a result for or against cross-mechanism convergence.

| Labelled synthetic comparison | Accepted as similar | Required | Median pair RMS | Median triple RMS | Median change RMS |
| --- | ---: | ---: | ---: | ---: | ---: |
| Match, equal observed count | 0/32 | ≥29/32 | 0.03187 | 0.06529 | 0.03716 |
| Match, unequal observed count | 0/32 | ≥29/32 | 0.02175 | 0.03841 | 0.02734 |
| Nonmatch, wavelength | 0/32 | ≤3/32 | 0.08602 | 0.05825 | 0.05815 |
| Nonmatch, third-order shape | 0/32 | ≤3/32 | 0.03308 | 0.06307 | 0.03856 |
| Nonmatch, dynamics | 0/32 | ≤3/32 | 0.03205 | 0.06065 | 0.05150 |

The proposed ceilings were 0.02, 0.01, and 0.02, respectively. The triple-profile distance alone exceeded 0.01 in every true match: its minimum was 0.03892 at equal counts and 0.02355 at unequal counts. Rejecting every nonmatch does not establish discrimination when the same rule rejects every match. Equal observation count did not rescue the assay. The unequal-count match had smaller median distances in this panel; the test does not isolate count from all sampling-design effects, and it does not calibrate native tracks or varying counts.

Exact clock stretches by factors of two and five recovered identical profiles when rendered at corresponding component-clock samples. A copied static field had zero change. Neither stretch passed the physical-clock classifier (0/32 each), but neither did the unstretched physical-clock match. That result verifies exact clock relabelling, not reliable detection of a real rate difference or robustness to the models' characteristic time scales.

**Post-run noise check.** At 8% density, a radius-one probe has mean count \(\lambda\simeq0.25\). Under an illustrative independent Poisson approximation, \(Z\) has variance \(1/\lambda\); for two independently sampled records the RMS noise in a product of \(k\) centred counts is approximately \(\sqrt{2/(M\lambda^k)}\), with \(M=128^2\) probe-frame draws. This gives about 0.044 for pairs and 0.088 for triples at radius one, versus ceilings 0.02 and 0.01. Even before accounting for overlapping probes, the triple term would need roughly 1.3 million effective draws at that radius just to bring this per-coordinate noise estimate down to 0.01. This calculation assumes independent draws and uniform intensity, so it is a design approximation, not a bound or an attribution of the measured discrepancies. Budget synthetic sample sizes against the intended margins before a new holdout; do not inflate an equivalence margin merely because an estimator is noisy.

## Scope and replay

[calibrate.cpp](calibrate.cpp) implements the first-panel circular probes on native support, with 184 versus 184 or 461 points per frame. The lattice renderer uses randomized-order systematic sampling with prescribed first-order inclusion probabilities; the continuous renderer uses rejection sampling. For this first panel the random-placement spatial reference uses analytic count-conditioned moments (hypergeometric for distinct lattice sites, multinomial for continuous positions) at the same disjoint probe layouts. The triple reference is the cumulant of those moments, not a Monte Carlo estimate of finite-sample plug-in bias. These independent frame draws test matching intensity fields under sampling; they do not model agent or site identities carried across time. The first panel cannot certify whole-track thinning, the full geometry controls, or any candidate mechanism.

Reproduce from the repository root:

```sh
exe=$(mktemp /tmp/strange-calibration.XXXXXX)
trap 'rm -f "$exe"' EXIT
g++ -std=c++20 -O3 -Wall -Wextra -Werror experiments/independent-excitable-lattice/calibrate.cpp -o "$exe" && "$exe"
```

Compilation passed with warnings treated as errors. The program completed in 7.60 seconds including compilation and returned its intentional assay-failure status, 2. No ceilings were retuned. A worthwhile next calibration would separate sampling noise from observation-support bias on a development panel, then validate an estimator or revised margins on a fresh labelled holdout. Do not use this panel as that holdout.
