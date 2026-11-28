# Frozen protocol: 001I noise-response matching

**Frozen before generating any 1I calibration, validation or challenge outcomes.** Evaluate whether the 1H long-window signed-alignment gap persists after jointly matching the simpler oscillator's local input response and amplitude-dependent rotation. Preserve prior archives and decisions. The historical 1H result was short-window equivalence and a late negative candidate-minus-circle contrast (−.335, adjusted interval [−.408, −.261]); its one-step angular-response mismatch was 23.9%. Neither enters 1I inference. Read with `config.json`.

## Three systems, fixed before confirmation

1. **Candidate:** original two-state tanh map, g=1.2, b=.6, α=.15. The input inside tanh is .05 times each standardized innovation ξ.
2. **Original circle:** replay the exact control equation and coefficients from 1H, including the archived noise multiplier, without refitting. Verify the 1H summary hash and use its `circle` record and `deterministic.modal_input` in the 1H update.
3. **Matched circle:** same unforced radial law, base rotation and circle radius as the original, with fitted amplitude-dependent rotation and fitted additive increments in polar coordinates from ξ. No separate memory estimator or original feedback loop. There is no fourth arm: the effect of matching twist is not separately identifiable from the effect of matching input response.

All systems use 1H's common positive-imaginary candidate modal coordinate z, normalized with q_x=1. Construct the candidate graph R from the hash-verified 1D first late block using the existing periodic radial interpolation. Require a finite positive reference, maximum modal gap ≤ the configured limit and agreement of its mean at the 16 challenge phases with the archived circle radius within the kick tolerance. Write R̄ for that circle radius. The exact origin uses `arg(0)=0`; phase there is not observable in the challenge.

## Deterministic probe fit and held-out response gate

For a phase φ and relative radial offset d, start the candidate at `R(φ)(1+d)exp(iφ)` and both circles at `R̄(1+d)exp(iφ)`. In every probe, angular differences are principal arguments of complex ratios. Measure three candidate targets from one transition:

- **Twist:** unforced angle at offset d minus unforced angle at offset 0, at the same φ.
- **Angular input response:** forced arrival angle minus unforced arrival angle, at the same `(φ,d)`.
- **Radial input response:** forced minus unforced raw arrival radius, divided by R̄.

Fit twist `d T(φ)`. Fit each input response independently as `ξ[A(φ)+d B(φ)]+ξ² C(φ)`. Every capital profile has the same fixed Fourier basis `[1, cos φ, sin φ, cos 2φ, sin 2φ, cos 3φ, sin 3φ]`. Use unweighted float64 least squares (`numpy.linalg.lstsq`, `rcond=None`); require finite, full-rank fits. Use exactly the cross product of fit phases `2πj/32`, configured fit radii and standardized inputs; fit twist once per phase/radius using the unforced probes. Nothing is fit to the trajectories or outcomes of the challenge.

For the matched circle at state `(r,φ)`, evaluate profiles at `d=clip(r/R̄−1,−.4,+.4)`. Add `d T(φ)` and the fitted angular input response to the original base rotation. Add R̄ times the fitted radial input response to the original deterministic radial update `R̄+ρ(r−R̄)`. Floor the arriving radius at `.01 R̄`. At ξ=0 on the circle the added terms vanish: the circle, its on-circle rotation and unforced radial law are unchanged. The phase of an off-circle start can change via twist. Record both radius-floor and clipped-offset use; a step with either intervention counts once. This explicit numerical extension is not part of the fit.

Validate on **different phases, offsets and input magnitudes**: 32 phase midpoints, the configured held-out radii and signed input levels. Recompute actual realized outputs from the updates, not from an unexecuted regression prediction. Compute `||pred−target||₂/||target||₂` separately for all three targets; each must be ≤.15, with positive finite denominator. Require all probe arrival radii ≥.10 R̄ and no matched-circle clamp on either fit or validation probes. Report signed response profiles and RMS/relative errors for both controls without using the original circle's mismatch as a validity gate. Report held-out error by input level descriptively; the gates are the pooled target errors. These local one-step matches do not match absolute unforced phase velocity at each angle, multi-step responses, or responses far from the probe region.

## Independent driven-amplitude validation

Generate 64 independent starts uniform on [−.9,.9]² in physical coordinates and independent standard-normal drives of length 8192. Use the same starts in common coordinates and the same innovations in all three models. Discard 4096 transitions and retain the next 4096 arrivals. Verify each circle's pooled raw modal RMS is within 5% of the candidate's; each model must place at least 10% of retained radii in `[.75,1.25] R̄`. For the matched model require clamp use ≤.005 of transitions in **each** retained validation run. Do not adjust any coefficients or input scales if validation fails. No natural validation or probe observation enters challenge inference. Invalid fitted models do not invalidate the original control contrast if that contrast's own gates pass.

## Shared-input challenge and separate observables

Use 128 new independent blocks, each with 16 fixed angles `2πj/16` and one length-1024 standard-normal vector per angle. Use the same vector across all three systems and all branches. Initialize each model's shadow on its own unforced set at that phase. Initialize the two kick branches by raw-radius-preserving rotations of −.20 and +.20 rad in the common coordinate. Start the matched and original circles at identical states. Verify starting radii and angular displacements to the configured kick tolerance. This repeats the 1H kick definition, not its draws.

The primary window is steps **769–1024**; steps **65–128** are a distinct benchmark. Preserve all arrivals from t=0 through t=1024 in summaries; report the other configured windows descriptively. A phase sample is eligible when both branch and shadow radii are ≥.10 R̄. Report signed alignment `sin(sign·Δφ)/sin(.20)`, unsigned circular separation `1−cos(Δφ)`, and the fraction with `sign·wrap(Δφ)<0` among eligible samples (signed-offset reversals). The principal-angle reversal statistic can also count wraps, so report it as such, not as a count of continuous crossings. Also report absolute raw-radius error / R̄ using **all** samples including ineligible phase observations. Signed alignment is not a probability and does not alone measure synchronization.

For each model's absolute alignment summary, use that model's mask. For each candidate-minus-control contrast average paired differences over that pair's **joint** mask. Require ≥.90 eligibility in every block for the candidate and separately for each joint mask in each decision window. No dropping blocks or narrower fallback windows. For interpretation, require each involved model's adjusted amplitude-error upper bound <.10 in that window. For the matched model also require clamp use ≤.005 over all challenge transitions (phases, branches and times) **in each block**. Report failures explicitly; publish finite descriptive values even when an endpoint is invalid.

## Frozen inference and interpretation

Average within each block before computing means; 128 blocks are the independent units. Use identical indices for 50,000 paired block-bootstrap resamples with replacement. Family of **12 two-sided percentile intervals**: in each of two decision windows, candidate mean signed alignment, both candidate-minus-control alignment contrasts, and three amplitude-error means. Use `numpy.quantile` linear interpolation at `.05/24` and `1−.05/24` for the entire family, even if some intervals are unavailable. Report absolute control alignments, circular separation and reversals descriptively. Do not subtract contrast estimates computed on different masks to infer attenuation.

Apply separately to each control in each window, in this order:

- **Inconclusive due to validity:** reference, numerical, support, observability, amplitude or applicable response/clamp gate failed or is unavailable. Match failure prevents interpreting a retention difference as survival after matching.
- **Meaningful difference:** contrast interval wholly above +.20 or wholly below −.20 (strict); report the direction.
- **Equivalent on signed alignment:** contrast interval strictly inside (−.10,+.10).
- **Unresolved:** valid data satisfy neither rule. A difference smaller than the meaningful margin is not necessarily equivalence.

Main inference uses the late candidate-versus-matched comparison. If the original contrast is meaningfully negative and the matched contrast is equivalent, the joint local matching is sufficient to reproduce the measured signed alignment under this design. If the matched contrast is equivalent but the original difference is not confirmed, report equivalence without claiming closure of a replicated gap. A valid meaningful difference after matching shows that the three matched local responses did not suffice; it does not identify the feedback loop as the cause. These statements concern one control family, one noise level, fixed kicks and a finite window; neither equivalence of all phase behavior nor permanent phase memory follows.

## Seeds and replay

Use float64 and PCG64 `SeedSequence([seed,cohort,replicate,index,stream])`. Cohort 0 natural validation: index 0, stream 0 starts and stream 1 innovations. Cohort 1 challenge: index=phase and stream 1 innovations. Cohort 2 bootstrap: replicate=index=stream=0. Probes are deterministic and use no random draws. Require finite complete inputs/outputs and unique intended independent innovation vectors within each cohort. Share inputs via common archived arrays. Verify a zero kick reproduces the shadow in the batched update for each model. Independently replay the first challenge block in wider longdouble (candidate decimal parameters, exact float64 fitted and archived control coefficients cast to wider precision). Require physical state max absolute error ≤1e−9 and agreement of phase-eligibility and, where applicable, clamp masks. Otherwise mark that model's comparisons invalid. Archive original inputs, fits, held-out responses, natural validation, block scores, phase/amp diagnostics, gates, config/protocol hashes, source hashes and software versions. Never replace prior run outputs. No simulations have been run at this freeze.
