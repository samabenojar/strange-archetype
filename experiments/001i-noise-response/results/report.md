![J4RVIS logo](j4rvis-logo.svg)

# Milestone 1I: noise-response matching

## Conclusion

**Main reading, primary window.** The matched comparison is inconclusive due to validity. A failed match prevents reading a retention difference as survival after matching.

- Primary window, steps 769 to 1024: original contrast `candidate lower`; matched contrast `inconclusive due to validity`.
- Benchmark window, steps 65 to 128: original contrast `equivalent`; matched contrast `inconclusive due to validity`.

Gate flags as reported. Response fit valid: no. Natural validation: candidate yes, original circle yes, matched circle no. Challenge: candidate yes, original circle yes, matched circle yes.

Table 3 gives the reading and validity reasons for each control and window. The decision labels are the runner's. This report maps them to their frozen meaning and does not recompute them.

## Decision intervals

The family has 12 two-sided percentile intervals: in each decision window, the candidate mean, two candidate-minus-control contrasts and three amplitude-error means. They come from 50000 paired block-bootstrap resamples over 128 blocks, at quantiles 0.002083 and 0.997917 by linear interpolation. An unavailable interval stays in the family and is shown as unavailable. The minimum eligibility row is a gate, not a family member.

**Table 1. Decision intervals, primary and benchmark windows**

| Window | Quantity | Estimate [lower, upper] | Gate |
| --- | --- | --- | --- |
| Primary, steps 769 to 1024 | Candidate mean signed alignment | 0.3964 [0.3517, 0.4428] | Candidate eligibility at least 0.9 in each block |
| Primary, steps 769 to 1024 | Candidate minus original circle, signed alignment | -0.3652 [-0.4353, -0.2947] | Joint eligibility at least 0.9 in each block |
| Primary, steps 769 to 1024 | Candidate minus matched circle, signed alignment | 0.0670 [0.0073, 0.1289] | Joint eligibility at least 0.9 in each block |
| Primary, steps 769 to 1024 | Amplitude error, candidate | 0.0216 [0.0193, 0.0240] | Adjusted upper bound below 0.1 |
| Primary, steps 769 to 1024 | Amplitude error, original circle | 0.0163 [0.0148, 0.0178] | Adjusted upper bound below 0.1 |
| Primary, steps 769 to 1024 | Amplitude error, matched circle | 0.0116 [0.0101, 0.0132] | Adjusted upper bound below 0.1 |
| Primary, steps 769 to 1024 | Minimum candidate eligibility over blocks | 1.0000 | At least 0.9 |
| Benchmark, steps 65 to 128 | Candidate mean signed alignment | 0.9785 [0.9399, 1.0189] | Candidate eligibility at least 0.9 in each block |
| Benchmark, steps 65 to 128 | Candidate minus original circle, signed alignment | -0.0082 [-0.0403, 0.0243] | Joint eligibility at least 0.9 in each block |
| Benchmark, steps 65 to 128 | Candidate minus matched circle, signed alignment | 0.0127 [-0.0155, 0.0403] | Joint eligibility at least 0.9 in each block |
| Benchmark, steps 65 to 128 | Amplitude error, candidate | 0.0411 [0.0397, 0.0427] | Adjusted upper bound below 0.1 |
| Benchmark, steps 65 to 128 | Amplitude error, original circle | 0.0178 [0.0172, 0.0184] | Adjusted upper bound below 0.1 |
| Benchmark, steps 65 to 128 | Amplitude error, matched circle | 0.0203 [0.0192, 0.0214] | Adjusted upper bound below 0.1 |
| Benchmark, steps 65 to 128 | Minimum candidate eligibility over blocks | 1.0000 | At least 0.9 |

## Interpretation branches

**Table 2. Frozen decision rules**

| Criterion | Rule |
| --- | --- |
| Eligible phase sample | Branch and shadow radii both at least 0.1 R̄ |
| Block eligibility | At least 0.9 in each block, for the candidate and each joint mask |
| Amplitude gate | Each involved model's adjusted upper bound below 0.1 |
| Clamp gate (matched circle) | At most 0.005 of transitions in each block and each validation run |
| Meaningful difference | Interval wholly above +0.2 or wholly below -0.2; the direction is reported |
| Equivalent | Interval strictly inside (-0.1, +0.1) |
| Unresolved | Valid data satisfy neither the difference rule nor the equivalence rule |
| Inconclusive due to validity | A reference, numerical, support, observability, amplitude, response or clamp gate failed or is unavailable |
| Main inference | Late candidate-versus-matched comparison in the primary window; the benchmark window is a second decision window |

**Table 3. Decisions, reading and validity by window and control**

| Window | Control | Runner decision | Reading | Valid | Minimum joint eligibility (at least 0.9) | Reasons recorded | Flag check |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Primary, steps 769 to 1024 | Original circle | `candidate lower` | Meaningful difference, candidate lower | yes | 1.0000 | none recorded | consistent |
| Primary, steps 769 to 1024 | Matched circle | `inconclusive due to validity` | Inconclusive due to validity | no | 1.0000 | matched: driven amplitude/support or natural clamp gate failed; held-out local response/probe gate failed | consistent |
| Benchmark, steps 65 to 128 | Original circle | `equivalent` | Equivalent on signed alignment | yes | 1.0000 | none recorded | consistent |
| Benchmark, steps 65 to 128 | Matched circle | `inconclusive due to validity` | Inconclusive due to validity | no | 1.0000 | matched: driven amplitude/support or natural clamp gate failed; held-out local response/probe gate failed | consistent |

**Primary window (steps 769 to 1024).** The matched comparison is inconclusive due to validity. A failed match prevents reading a retention difference as survival after matching.

**Benchmark window (steps 65 to 128).** The matched comparison is inconclusive due to validity. A failed match prevents reading a retention difference as survival after matching.

Each control is read separately. An invalid matched fit does not invalidate the original contrast when the original's own gates pass. A precision failure applies to every comparison that uses the failing model.

## Gates

Each row gives the runner's value, the configured threshold and the runner's validity flag. The report does not recompute flags. A missing flag is an unavailable gate, which the frozen rules count as inconclusive due to validity for any comparison it applies to. A response or clamp failure applies to the matched contrast only. Original-circle response errors are descriptive: the protocol does not use them as a validity gate.

Response fit valid, as reported: no. Named gates, as reported: fit_full_rank: yes; fit_finite: yes; candidate_targets_finite: yes; candidate_arrival: yes; matched_arrival: yes; matched_targets: no; matched_clamp_free: yes.

**Table 4. Response gates, pooled over fit and validation probes**

| Circle | Twist error (at most 0.15) | Angular response error (at most 0.15) | Radial response error (at most 0.15) | Minimum probe arrival radius, over R̄ (at least 0.1) | Probe clamps, fit and validation (matched circle: none allowed) |
| --- | --- | --- | --- | --- | --- |
| Original circle | 1.0000 | 0.2488 | 0.1855 | 0.6742 | fit: any 0, steps 832, clipped missing, floored missing; validation: any 0, steps 1152, clipped missing, floored missing |
| Matched circle | 0.2591 | 0.0420 | 0.0362 | 0.6384 | fit: any 0, steps 832, clipped missing, floored missing; validation: any 0, steps 1152, clipped missing, floored missing |

Natural validation: 64 independent runs, discarding 4096 transitions and retaining 4096. Innovations unique, as reported: yes.

**Table 5. Natural validation gates**

| Circle | Pooled raw modal RMS | Relative RMS error to candidate (at most 0.05) | Retained radii in [0.75, 1.25] R̄ (at least 0.1) | Max clamp fraction (at most 0.005; matched circle) | Valid | Reasons |
| --- | --- | --- | --- | --- | --- | --- |
| Candidate | 0.32955 | 0.0000 | 0.8862 | 0.0000 | yes | none recorded |
| Original circle | 0.33015 | 0.0018 | 0.9695 | 0.0000 | yes | none recorded |
| Matched circle | 0.33015 | 0.0018 | 0.9570 | 0.0061 | no | none recorded |

Challenge: 128 blocks, 16 phases, 1024 steps, kick 0.2 rad. Innovations unique, as reported: yes.

**Table 6. Challenge checks**

| Circle | Finite | Kick check | Zero-kick check | Max clamp fraction (at most 0.005) | Valid | Reasons |
| --- | --- | --- | --- | --- | --- | --- |
| Candidate | yes | yes | yes | 0.0000 | yes | none recorded |
| Original circle | yes | yes | yes | 0.0000 | yes | none recorded |
| Matched circle | yes | yes | yes | 0.0045 | yes | none recorded |

**Table 7. Precision replay of the first challenge block**

| Circle | Precision valid | State max, absolute (at most 1e-09) | Eligibility masks equal | Clamp masks equal (where applicable) |
| --- | --- | --- | --- | --- |
| Candidate | yes | 5.62e-14 | yes | yes |
| Original circle | yes | 9.85e-14 | yes | yes |
| Matched circle | yes | 1.62e-12 | yes | yes |

## Signed, unsigned and reversal observables

Signed alignment is sin(sign·Δφ) divided by sin(kick), where sign is the kick direction. A branch that keeps the full kick offset reads 1. No retained offset reads 0. A reversed offset reads below 0. It is not a probability and does not alone measure synchronisation. Circular separation, 1 - cos(Δφ), is unsigned: it cannot tell a persisting offset from a reversed one. For a persisting kick of 0.2 rad it reads 0.0199. Signed-offset reversals are the fraction of eligible samples with sign·wrap(Δφ) < 0. The principal-angle reversal statistic counts wraps of the principal angle, so it is reported separately and is not a count of continuous crossings. Absolute raw-radius error divided by R̄ uses every sample, including phases excluded by eligibility. Descriptive windows never enter a decision.

**Table 8. Signed, unsigned and reversal observables**

| Window | Circle | Signed alignment | Circular separation | Reversals | Eligibility | Absolute raw-radius error / R̄ |
| --- | --- | --- | --- | --- | --- | --- |
| Descriptive, steps 1 to 64 | Candidate | 1.0091 | 0.0255 | 0.0000 | 1.0000 | 0.0436 |
| Descriptive, steps 1 to 64 | Original circle | 0.9962 | 0.0215 | 0.0000 | 1.0000 | 0.0173 |
| Descriptive, steps 1 to 64 | Matched circle | 0.9944 | 0.0245 | 0.0000 | 1.0000 | 0.0198 |
| Descriptive, steps 65 to 128 | Candidate | 0.9785 | 0.0335 | 0.0003 | 1.0000 | 0.0411 |
| Descriptive, steps 65 to 128 | Original circle | 0.9867 | 0.0248 | 0.0000 | 1.0000 | 0.0178 |
| Descriptive, steps 65 to 128 | Matched circle | 0.9657 | 0.0342 | 0.0000 | 1.0000 | 0.0203 |
| Descriptive, steps 129 to 256 | Candidate | 0.9029 | 0.0444 | 0.0009 | 1.0000 | 0.0388 |
| Descriptive, steps 129 to 256 | Original circle | 0.9788 | 0.0312 | 0.0000 | 1.0000 | 0.0181 |
| Descriptive, steps 129 to 256 | Matched circle | 0.8921 | 0.0500 | 0.0008 | 1.0000 | 0.0198 |
| Descriptive, steps 257 to 512 | Candidate | 0.7253 | 0.0523 | 0.0062 | 1.0000 | 0.0328 |
| Descriptive, steps 257 to 512 | Original circle | 0.9476 | 0.0444 | 0.0005 | 1.0000 | 0.0182 |
| Descriptive, steps 257 to 512 | Matched circle | 0.7180 | 0.0641 | 0.0060 | 1.0000 | 0.0180 |
| Descriptive, steps 513 to 768 | Candidate | 0.5298 | 0.0534 | 0.0138 | 1.0000 | 0.0262 |
| Descriptive, steps 513 to 768 | Original circle | 0.8558 | 0.0550 | 0.0024 | 1.0000 | 0.0174 |
| Descriptive, steps 513 to 768 | Matched circle | 0.4723 | 0.0617 | 0.0150 | 1.0000 | 0.0146 |
| Descriptive, steps 769 to 1024 | Candidate | 0.3964 | 0.0493 | 0.0204 | 1.0000 | 0.0216 |
| Descriptive, steps 769 to 1024 | Original circle | 0.7616 | 0.0588 | 0.0051 | 1.0000 | 0.0163 |
| Descriptive, steps 769 to 1024 | Matched circle | 0.3294 | 0.0537 | 0.0207 | 1.0000 | 0.0116 |

## Response fit limits

Each profile is a fixed-basis Fourier fit. Twist is one profile. Angular and radial responses are three profiles each: the ξ term A, the d·ξ term B and the ξ² term C. Coefficient arrays are not rendered from the summary here; the archives under Artifacts hold them.

**Table 9. Fit design and thresholds, from the configuration**

| Quantity | Value |
| --- | --- |
| Candidate parameters | g 1.2, b 0.6, alpha 0.15; sigma 0.05 scales each standardised innovation |
| Fit probe grid | 32 phases by five radii (-0.2, -0.1, 0, 0.1, 0.2) by four innovations; twist is fitted once per phase and radius from unforced probes |
| Validation grid | 32 phase midpoints shifted 0.5 cells by five radii (-0.175, -0.075, 0.025, 0.125, 0.175) by six innovations |
| Basis | seven terms per profile: 1, cos φ, sin φ, cos 2φ, sin 2φ, cos 3φ, sin 3φ |
| Harmonics | three |
| Gate thresholds | Target relative error at most 0.15; probe arrival radius at least 0.1 R̄ |
| Clip and floor | Offset clipped to [-0.4, 0.4]; radius floored at 0.01 R̄ |
| Clamp limit | At most 0.005 of transitions per run |

- The probes are one-step and local, covering the listed phases, offsets and standardised inputs only. Responses outside that grid are not fitted.
- The profiles are fixed Fourier series with three harmonics. Twist is linear in the offset. The input response is ξ[A(φ) + d·B(φ)] + ξ²C(φ), so offset and input couple only through B.
- Validation uses phase midpoints shifted by the configured cell offset, and radii and innovations the fit did not use. The gates are the pooled target errors.
- Matched steps clip the offset to [-0.4, 0.4] and floor the arriving radius at 0.01 R̄. The phase of an off-circle start can change through twist.

- Other response entries, as reported: limits: maximum_relative_rmse: 0.15; minimum_probe_arrival_radius_relative: 0.1; original: radius: 0.3239; rho: 0.9115; rotation: 0.2659; modal_input: 0.5, -0.3591; fit: ranks: twist: 7; angular: 21; radial: 21; required_ranks: twist: 7; angular: 21; radial: 21; regression_relative_errors: twist: 0.2615; angular: 0.04044; radial: 0.03383; coefficients: twist: 0.06182, -4.224e-10, -2.356e-11, 0.1021, 0.005986, 6.075e-10, 1.654e-10; angular: -2.348e-10, -0.06758, -0.05745, 1.273e-11, -3.797e-10, 0.001975, -0.001895, 1.984e-10, 0.08659, 0.06526, -1.709e-11, 2.907e-10, 0.005742, 0.006787, 0.0005496, 1.087e-12, -8.653e-12, 0.004391, -0.0001103, -2.03e-11, -6.977e-12; radial: -5.061e-11, 0.03906, -0.05954, 5.087e-11, 1.092e-10, -0.0001964, 0.007368, -6.115e-11, -0.03396, 0.01845, 5.381e-11, 1.33e-10, 0.00146, 0.01113, 0.001055, 1.414e-11, 1.573e-11, -0.0001486, 0.002949, -1.444e-11, 1.953e-11; target: minimum_arrival_radius: 0.6095; validation_profile_mean: twist: -0.01005, -0.004506, 0.001566, 0.008135, 0.0116; angular: 0.004377, 0.001588, 0.0001771, 0.0001771, 0.001588, 0.004377, 0.003684, 0.001334, 0.0001487, 0.0001487, 0.001334, 0.003684, 0.003172, 0.001147, 0.0001277, 0.0001277, 0.001147, 0.003172, 0.002778, 0.001003, 0.0001117, 0.0001117, 0.001003, 0.002778, 0.002613, 0.0009435, 0.000105, 0.000105, 0.0009435, 0.002613; radial: 0.009866, 0.00354, 0.0003926, 0.0003926, 0.00354, 0.009866, 0.007585, 0.00272, 0.0003016, 0.0003016, 0.00272, 0.007585, 0.005791, 0.002075, 0.00023, 0.00023, 0.002075, 0.005791, 0.004374, 0.001566, 0.0001735, 0.0001735, 0.001566, 0.004374, 0.003783, 0.001354, 0.0001499, 0.0001499, 0.001354, 0.003783; grids: fit: phases: 0, 0.1963, 0.3927, 0.589, 0.7854, 0.9817, 1.178, 1.374, 1.571, 1.767, 1.963, 2.16, 2.356, 2.553, 2.749, 2.945, 3.142, 3.338, 3.534, 3.731, 3.927, 4.123, 4.32, 4.516, 4.712, 4.909, 5.105, 5.301, 5.498, 5.694, 5.89, 6.087; relative_radii: -0.2, -0.1, 0, 0.1, 0.2; innovations: -2, -1, 1, 2; validation: phases: 0.09817, 0.2945, 0.4909, 0.6872, 0.8836, 1.08, 1.276, 1.473, 1.669, 1.865, 2.062, 2.258, 2.454, 2.651, 2.847, 3.043, 3.24, 3.436, 3.632, 3.829, 4.025, 4.222, 4.418, 4.614, 4.811, 5.007, 5.203, 5.4, 5.596, 5.792, 5.989, 6.185; relative_radii: -0.175, -0.075, 0.025, 0.125, 0.175; innovations: -2.5, -1.5, -0.5, 0.5, 1.5, 2.5.
- Original circle other entries, as reported: fit_relative_errors: twist: 1; angular: 0.2531; radial: 0.1845; validation_by_input: -2.5: angular: 0.2493; radial: 0.187; -1.5: angular: 0.2474; radial: 0.182; -0.5: angular: 0.2465; radial: 0.1795; 0.5: angular: 0.2465; radial: 0.1795; 1.5: angular: 0.2474; radial: 0.182; 2.5: angular: 0.2493; radial: 0.187; validation_profile_mean: twist: 2.827e-17, 1.101e-18, 2.692e-18, -1.19e-17, -2.064e-17; angular: -8.674e-18, -8.674e-19, 1.626e-18, -6.614e-18, 6.505e-18, 7.806e-18, -3.209e-17, 1.084e-17, 7.698e-18, 6.722e-18, 7.373e-18, 1.865e-17, -3.469e-18, -4.77e-18, -3.144e-18, 3.253e-19, 2.168e-18, 2.342e-17, -6.505e-18, -9.541e-18, -8.348e-18, -4.987e-18, 1.518e-18, -6.505e-18, 1.735e-18, 4.77e-18, -4.77e-18, -7.589e-19, 7.806e-18, 2.168e-18; radial: 0.008244, 0.002963, 0.000329, 0.000329, 0.002963, 0.008244, 0.007434, 0.002673, 0.0002968, 0.0002968, 0.002673, 0.007434, 0.006769, 0.002434, 0.0002703, 0.0002703, 0.002434, 0.006769, 0.006214, 0.002235, 0.0002482, 0.0002482, 0.002235, 0.006214, 0.005969, 0.002147, 0.0002384, 0.0002384, 0.002147, 0.005969.
- Matched circle other entries, as reported: fit_relative_errors: twist: 0.2615; angular: 0.04044; radial: 0.03383; validation_by_input: -2.5: angular: 0.04483; radial: 0.03781; -1.5: angular: 0.0343; radial: 0.03218; -0.5: angular: 0.02932; radial: 0.03035; 0.5: angular: 0.02932; radial: 0.03035; 1.5: angular: 0.0343; radial: 0.03218; 2.5: angular: 0.04483; radial: 0.03781; validation_profile_mean: twist: -0.01082, -0.004637, 0.001546, 0.007728, 0.01082; angular: 0.003435, 0.001237, 0.0001374, 0.0001374, 0.001237, 0.003435, 0.003435, 0.001237, 0.0001374, 0.0001374, 0.001237, 0.003435, 0.003435, 0.001237, 0.0001374, 0.0001374, 0.001237, 0.003435, 0.003435, 0.001237, 0.0001374, 0.0001374, 0.001237, 0.003435, 0.003435, 0.001237, 0.0001374, 0.0001374, 0.001237, 0.003435; radial: 0.006592, 0.002373, 0.0002637, 0.0002637, 0.002373, 0.006592, 0.006592, 0.002373, 0.0002637, 0.0002637, 0.002373, 0.006592, 0.006592, 0.002373, 0.0002637, 0.0002637, 0.002373, 0.006592, 0.006592, 0.002373, 0.0002637, 0.0002637, 0.002373, 0.006592, 0.006592, 0.002373, 0.0002637, 0.0002637, 0.002373, 0.006592.

## Moment limits

- Natural matching uses the pooled raw modal RMS, a second moment, and a band fraction for shape. Neither matches spectra, full radial distributions or innovation-to-state coupling.
- Each interval resamples the 128 blocks as independent units. A window mean describes the block averages, not a single phase or the spread across phases.
- Signed alignment is a first moment of signed offsets. A mean near zero can come from balanced reversals or from no retained offset. Circular separation and the reversal fraction are needed to tell those cases apart.
- Circular separation is unsigned and cannot tell a persisting offset from a reversed one. The principal-angle reversal statistic counts wraps, not continuous crossings.
- Amplitude error uses all samples, including phase observations excluded from eligibility. It is a radial moment and is not conditioned on the phase result.
- Eligibility depends on both radii. Contrasts use joint masks, so a contrast can rest on fewer phase samples than either member's own summary.

## Challenge curves

Curves are archived in full in the summary. The counts show coverage only: points and finite points along the challenge step axis. Window statistics come from the block-level windows, not from these curves.

**Table 10. Challenge curve coverage**

| Circle | Metric | Points | Finite points |
| --- | --- | --- | --- |
| Candidate | alignment | 1025 | 1025 |
| Candidate | circular | 1025 | 1025 |
| Candidate | reversals | 1025 | 1025 |
| Candidate | eligibility | 1025 | 1025 |
| Candidate | amplitude | 1025 | 1025 |
| Original circle | alignment | 1025 | 1025 |
| Original circle | circular | 1025 | 1025 |
| Original circle | reversals | 1025 | 1025 |
| Original circle | eligibility | 1025 | 1025 |
| Original circle | amplitude | 1025 | 1025 |
| Matched circle | alignment | 1025 | 1025 |
| Matched circle | circular | 1025 | 1025 |
| Matched circle | reversals | 1025 | 1025 |
| Matched circle | eligibility | 1025 | 1025 |
| Matched circle | amplitude | 1025 | 1025 |

## Limits

- The design fixes one noise level (sigma 0.05), kicks of plus or minus 0.2 rad and a finite window per decision. Results concern this control family and these conditions only.
- The protocol has no fourth arm. The twist effect is not separately identified from the input-response effect, so the matched circle does not attribute a difference to either one alone.
- A valid meaningful difference after matching shows the three matched local responses did not suffice under this design. It does not identify the feedback loop as the cause.
- Equivalence on signed alignment does not establish identical phase behaviour at every angle, multi-step response or permanent phase memory.
- Steps 65 to 128 form a distinct benchmark decision window. Its result is reported beside the primary window and does not replace it.
- The 1H result, a late candidate-minus-circle contrast of -0.335 (adjusted interval [-0.408, -0.261]) and a one-step angular-response mismatch of 23.9%, is historical context. It does not enter 1I inference.
- A matched-fit failure does not invalidate the original contrast when that contrast's own gates pass. Failed or unavailable gates are reported as such.

## Artifacts and replay

- `config.json`: configuration used for this run; present.
- `protocol.md`: frozen protocol copy; present.
- `summary.json`: summary rendered in this report; present.
- `manifest.json`: config and protocol hashes, source and dependency versions, stream scheme; not present when this report was written.
- Archives with replay arrays: `block-scores.npz`, `challenge-inputs.npz`, `natural-validation.npz`, `response-probes.npz`.
- Logo copy `j4rvis-logo.svg`.
- Configured SHA-256 values, which the runner verifies before use: 1H summary `4567c6c33b9a99190f2dea29b75722c80557da31ed5e44b459adefe3b8ce1d9d`; `config.json` `e1814635d1c4faf1261e37a47128612e1d7d4489133b080fa73e5f50263d6420`; `candidate.npz` `f9d7fb34b2bc2080b6908b731a41f1e8b9f56ca01370ce413892608b40799ed7`.
Replay into a new directory: `uv run --locked python -m archetypal_dynamics.noise_response --config experiments/001i-noise-response/config.json --out NEW_DIR`. The runner refuses to overwrite earlier results, and this report refuses to overwrite `report.md`.
Historical context only, not 1I inference: `experiments/001h-oscillator/results/report.md`.
