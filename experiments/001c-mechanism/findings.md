# Milestone 1C scientific findings

**Joint decision: unsupported.** Fresh unforced runs confirmed finite-window oscillation at g=1.2. The nominal forced runs did not establish the frozen predictive advantage. These are separate findings, not competing interpretations of one statistic. See the [frozen protocol](protocol.md), [mathematical baseline](stability.md), [full generated report and figures](results/report.md), and [replay manifest](results/manifest.json). Milestones 1 and 1B were not modified.

## Zero drive: repeatable oscillation, not an exact period

The origin is the only fixed point at both full-model gains. Its spectral radius rises from 0.9474 at g=.95 to 1.0536 at g=1.2, crossing one at g≈1.07059 through a complex pair. This establishes a local stability change, not its nonlinear bifurcation type. The identity-response model at candidate parameters is unstable and was not scored; the stable comparison matches the candidate origin eigenangle and the baseline pole modulus.

The candidate passed both late-block criteria in 32/32 independent pairs (Wilson 95% interval 0.893–1.000); none of the linear, ablated or original-gain pairs passed. Candidate median late-block centred RMS was 0.423; median selected lag was 24 steps, and the joint state return residual was 0.036 of the late-block RMS radius at the selected lag (pair medians). The stable linear control could have a peak ACF near one despite a late RMS of about 7.1×10⁻³⁸: correlation alone does not separate oscillation from decay. The near return and finite observation establish neither an exact period nor quasiperiodicity, an attractor, or chaos.

## Nominal forcing: calibrated measure, no required gain

At σ=.5 the positive calibration passed in 32/32 pairs at strength .55 and 29/32 at the weaker descriptive strength .25. The linear negative had zero false positives and median gain −0.0178: adding regressors still carried an out-of-sample estimation cost, but the calibration cleared it without adjusting the test. This establishes sensitivity to the specified nonlinear conditional mean under that forcing, not to arbitrary nonlinear dependencies. At σ=.1 and .9 the weaker calibration had zero detections; the stronger calibration had 32/32 and 30/32.

The **primary** forced observable is held-out nonlinear improvement relative to each series' own linear predictor; cross-run recurrence and ACF are **descriptive**, not decision gates. At σ=.5 candidate median gain was −0.0061, and the largest of the 32 pair-level gains was +0.00723, below the +0.02 floor even before any comparison. Median paired candidate-minus-control differences were +0.00628 (stable resonator), −0.00486 (ablation), +0.00423 (original gain) and −0.01651 (IAAFT). Each contrast had 0/32 successes, Wilson interval 0–0.107, exact tail 1. All 64 nominal IAAFT errors passed (maximum 0.00621, cutoff 0.05). Candidate descriptive S=0.00584 exceeded the original gain's 0.00358 but was below the resonator's 0.02522 and IAAFT's 0.00843. This is not an equivalence result.

At descriptive σ=.1 the candidate cleared the count criterion against the stable resonator, ablation and original gain separately, but not against IAAFT (19/32, exact tail 0.189). At σ=.9 each comparison had 0/32 successes. Neither cell substitutes for the frozen nominal test. Under identical nominal forcing, median pair separation from the +10⁻⁶ x0 perturbation was about 1.5×10⁻¹⁴ at step 128 and rounded to zero by step 512. This is a finite-precision, same-drive observation, not a Lyapunov estimate or a general result about sensitivity.

## Recommendation

Defer Milestone 2. The identifiable follow-up is an independently frozen low-noise experiment that tests for organization beyond amplitude- and spectrum-matched controls and calibrates power on a known noisy oscillatory positive. Do not promote the descriptive σ=.1 cell to confirmation or infer archetypal emergence from the unforced oscillation.
