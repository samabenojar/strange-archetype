![J4RVIS logo](j4rvis-logo.svg)

# Milestone 1F: weak-forcing mechanism discrimination

**Decision: unresolved**. Valid data met neither the joint distinctiveness rule nor the equivalence criterion.

- Candidate recovery, inward: 0.462 [0.456, 0.467]. Outward: 0.547 [0.542, 0.551].
- Stable-gain, RMS-matched, K difference: 0.094 [0.092, 0.097]; RMS match valid.
- Resonator, RMS-matched, K difference: 0.122 [0.118, 0.125]; RMS match valid.
- Equivalent controls named by the runner: none.
- Reference valid: yes. Candidate valid: yes.

## Decision and intervals

Runner decision, verbatim: `unresolved`.

| Quantity | Estimate [lower, upper] | Threshold |
| --- | --- | --- |
| Candidate inward recovery, R_- | 0.462 [0.456, 0.467] | see frozen rules |
| Candidate outward recovery, R_+ | 0.547 [0.542, 0.551] | see frozen rules |
| Stable-gain, RMS-matched: R_- difference | -0.429 [-0.441, -0.418] | see frozen rules |
| Stable-gain, RMS-matched: R_+ difference | -0.335 [-0.345, -0.325] | see frozen rules |
| Stable-gain, RMS-matched: K difference | 0.094 [0.092, 0.097] | see frozen rules |
| Resonator, RMS-matched: R_- difference | -0.074 [-0.092, -0.057] | see frozen rules |
| Resonator, RMS-matched: R_+ difference | 0.048 [0.033, 0.062] | see frozen rules |
| Resonator, RMS-matched: K difference | 0.122 [0.118, 0.125] | see frozen rules |

Candidate recovery gate, as reported: yes.

Controls named as equivalent, as reported: none.

## Frozen rules

| Setting | Value |
| --- | --- |
| Seed | 105487331 |
| Update | x' = tanh(g x - b h + e), h' = (1 - alpha) h + alpha x; simultaneous old-state update |
| Parameters | candidate g 1.2; stable-gain control g 0.95; b 0.6; alpha 0.15 |
| Reference | 1D radial graph; 16 anchor phases; maximum modal phase gap 0.03 rad |
| Calibration | 64 realizations; first half fit, second half validate; validation relative RMS error at most 0.05; a in [0.75, 1.25] for at least 0.1 of arrivals |
| Challenge | 128 blocks; 16 anchor phases; radial kick plus or minus 0.15; 128 steps; primary window 4 to 12; secondary windows 1 to 3; 13 to 32; 33 to 64; 65 to 128; shadow a-band at least 0.75 of primary-window samples |
| Inference | 50000 paired block-bootstrap resamples; family of 8 intervals; Bonferroni quantiles 0.003125 and 0.996875 |
| Margins | candidate minimum recovery 0.1; asymmetry advantage 0.1; component non-inferiority 0.1; equivalence 0.05 |
| Secondary | gains 0.95, 1.04, 1.06, 1.07, 1.07059, 1.072, 1.08, 1.1, 1.2; noise 0, 0.05, 0.5; 64 starts per cell; burn 8192; retained 4096; origin radius 0.25 times mean R; phase floor 0.1 times mean R; lags 8, 24, 48, 96 |
| Precision | replicate 0 replayed in wider longdouble; absolute state tolerance 1e-10; absolute score tolerance 1e-08 |

| Criterion | Rule |
| --- | --- |
| 1. Distinctive restoration supported | Both candidate recovery lower bounds exceed 0.1. Against each matched control, the K difference lower bound exceeds 0.1, and both recovery difference lower bounds exceed -0.1. A difference in the opposite direction is reported, not counted. |
| 2. Equivalent to a simpler control | Against at least one valid matched control, all three difference intervals lie strictly within (-0.05, 0.05). The control is named. If the candidate fails its own recovery gate, this describes equivalence of directional response only. |
| 3. Unresolved | Valid data establish neither criterion. Reported as inconclusive due to validity when a required comparison is unavailable or a run-wide quality gate fails and equivalence is not established against a valid control. Failed restoration is not claimed. |

Intervals are approximate for the fixed-phase, finite-window design. The family denominator stays 8 when a contrast is invalid, and the 128 blocks are the independent observations.

## Models and controls

Original-drive controls share the candidate's input scale. They answer the same-input question and are descriptive. RMS-matched controls match the candidate's pooled modal RMS within tolerance on the validation split. They are confirmatory only when their calibration record is valid. A failed match keeps its scores, and its comparison is unavailable for confirmatory decisions.

| Model | Role | Sigma | Model valid | Precision valid | Shadow a-band fraction | Primary K |
| --- | --- | --- | --- | --- | --- | --- |
| Candidate | Subject of the test | 0.05 | yes | yes | 0.990 | 0.085 |
| Stable-gain, original drive | Descriptive: candidate input scale | 0.05 | yes | yes | 0.195 | 0.038 |
| Resonator, original drive | Descriptive: candidate input scale | 0.05 | yes | yes | 0.428 | -0.008 |
| Stable-gain, RMS-matched | Confirmatory: RMS-matched; RMS match valid | 0.35 | yes | yes | 0.457 | -0.009 |
| Resonator, RMS-matched | Confirmatory: RMS-matched; RMS match valid | 0.1627 | yes | yes | 0.434 | -0.036 |

The candidate shadow band check requires at least 0.75 of primary-window samples in the a-band. The reported fraction is shown beside that threshold; the runner's gate decides.

## Perturbation windows

Point estimates as archived by the runner, averaged over blocks and phases. Only the primary window enters the decision. Secondary windows are descriptive and show how the response changes after the kick.

| Model | Window | Inward R_- | Outward R_+ | K |
| --- | --- | --- | --- | --- |
| Candidate | primary, steps 4 to 12 | 0.462 | 0.547 | 0.085 |
| Candidate | secondary, steps 1 to 3 | 0.143 | 0.187 | 0.044 |
| Candidate | secondary, steps 13 to 32 | 0.840 | 0.889 | 0.049 |
| Candidate | secondary, steps 33 to 64 | 0.978 | 0.986 | 0.008 |
| Candidate | secondary, steps 65 to 128 | 1.001 | 1.001 | -0.001 |
| Stable-gain, original drive | primary, steps 4 to 12 | 0.555 | 0.593 | 0.038 |
| Stable-gain, original drive | secondary, steps 1 to 3 | 0.174 | 0.193 | 0.019 |
| Stable-gain, original drive | secondary, steps 13 to 32 | 0.888 | 0.900 | 0.012 |
| Stable-gain, original drive | secondary, steps 33 to 64 | 0.993 | 0.994 | 0.000 |
| Stable-gain, original drive | secondary, steps 65 to 128 | 1.000 | 1.000 | 0.000 |
| Resonator, original drive | primary, steps 4 to 12 | 0.345 | 0.337 | -0.008 |
| Resonator, original drive | secondary, steps 1 to 3 | 0.085 | 0.083 | -0.002 |
| Resonator, original drive | secondary, steps 13 to 32 | 0.766 | 0.750 | -0.016 |
| Resonator, original drive | secondary, steps 33 to 64 | 0.977 | 0.974 | -0.004 |
| Resonator, original drive | secondary, steps 65 to 128 | 1.000 | 0.999 | -0.000 |
| Stable-gain, RMS-matched | primary, steps 4 to 12 | 0.891 | 0.882 | -0.009 |
| Stable-gain, RMS-matched | secondary, steps 1 to 3 | 0.391 | 0.367 | -0.024 |
| Stable-gain, RMS-matched | secondary, steps 13 to 32 | 0.998 | 0.998 | -0.000 |
| Stable-gain, RMS-matched | secondary, steps 33 to 64 | 1.000 | 1.000 | 0.000 |
| Stable-gain, RMS-matched | secondary, steps 65 to 128 | 1.000 | 1.000 | 0.000 |
| Resonator, RMS-matched | primary, steps 4 to 12 | 0.535 | 0.499 | -0.036 |
| Resonator, RMS-matched | secondary, steps 1 to 3 | 0.144 | 0.127 | -0.017 |
| Resonator, RMS-matched | secondary, steps 13 to 32 | 0.903 | 0.888 | -0.014 |
| Resonator, RMS-matched | secondary, steps 33 to 64 | 0.993 | 0.992 | -0.001 |
| Resonator, RMS-matched | secondary, steps 65 to 128 | 1.000 | 1.000 | -0.000 |

## Phase separation

Circular separation, 1 - cos(arg z_branch - arg z_shadow), uses only times where both radii are at least 0.1 times the mean reference radius. Excluded times are gaps, not zeros. Validity columns give the fraction of samples retained in the primary window; min is the lowest retained value in that window. Separation means give equal weight to each time point after averaging its eligible phase comparisons.

| Model | Inward separation (mean) | Outward separation (mean) | Inward valid fraction | Outward valid fraction |
| --- | --- | --- | --- | --- |
| Candidate | 0.001 | 0.001 | 1.000 (min 1.000) | 1.000 (min 1.000) |
| Stable-gain, original drive | 0.001 | 0.001 | 0.998 (min 0.992) | 0.999 (min 0.997) |
| Resonator, original drive | 0.002 | 0.001 | 0.997 (min 0.991) | 0.999 (min 0.995) |
| Stable-gain, RMS-matched | 0.004 | 0.004 | 0.991 (min 0.988) | 0.991 (min 0.990) |
| Resonator, RMS-matched | 0.006 | 0.005 | 0.988 (min 0.980) | 0.991 (min 0.983) |

## Calibration

Calibration uses 64 independent realizations. The first 32 fit the scale and the rest validate without refitting. A matched control is valid when its validation relative RMS error is at most 0.05, and the candidate and each matched control have at least 0.1 of validation arrivals with a in [0.75, 1.25]. A failed match keeps all scores but is unavailable for confirmatory decisions. No alternate match or expanded grid is tried.

| Model | Sigma | Fit RMS | Validation RMS | Validation relative error | Validation band fraction | Valid |
| --- | --- | --- | --- | --- | --- | --- |
| Candidate | 0.05 | 0.32961 | 0.32928 | 0.0000 | 0.966 | yes |
| Stable-gain, RMS-matched | 0.35 | 0.32969 | 0.33050 | 0.0037 | 0.453 | yes |
| Resonator, RMS-matched | 0.1627 | 0.32961 | 0.33410 | 0.0146 | 0.355 | yes |

Stable-gain sigma grid on the fit split, as evaluated:

| sigma | fit_rms | relative_error | fit_band_fraction |
| --- | --- | --- | --- |
| 0.05 | 0.084029 | 0.74506 | 3.0518e-05 |
| 0.1 | 0.14999 | 0.54493 | 0.046844 |
| 0.15 | 0.20098 | 0.39024 | 0.21039 |
| 0.2 | 0.24192 | 0.26604 | 0.35216 |
| 0.25 | 0.27588 | 0.16299 | 0.42802 |
| 0.3 | 0.30474 | 0.075444 | 0.45459 |
| 0.35 | 0.32969 | 0.00024682 | 0.4521 |
| 0.4 | 0.35154 | 0.066558 | 0.43732 |
| 0.45 | 0.3709 | 0.12527 | 0.41668 |
| 0.5 | 0.38819 | 0.17773 | 0.39434 |
| 0.6 | 0.41785 | 0.26772 | 0.35152 |
| 0.7 | 0.44246 | 0.3424 | 0.31727 |
| 0.8 | 0.46329 | 0.4056 | 0.28677 |
| 0.9 | 0.48119 | 0.4599 | 0.26199 |
| 1 | 0.49676 | 0.50713 | 0.24258 |

Other calibration entries: drives_valid: yes; resonator_unit_rms: 2.026; fit_count: 32; validation_count: 32.

## Reference

The 1D reference supplies the radial coordinate for every model: 16 anchor phases and a maximum modal phase gap of 0.03 rad.

| Field | Value |
| --- | --- |
| valid | yes |
| modal_gap | 0.0012964 |
| mean_radius | 0.32394 |

Archived 1D inputs, SHA-256 from the configuration:

- `config.json`: `e1814635d1c4faf1261e37a47128612e1d7d4489133b080fa73e5f50263d6420`
- `candidate.npz`: `f9d7fb34b2bc2080b6908b731a41f1e8b9f56ca01370ce413892608b40799ed7`

## Quality gates and precision

Reference or candidate failure invalidates the confirmatory comparisons. Secondary and sweep failures are reported separately and neither rescue nor invalidate the primary test. Precision checks the numerical implementation against an absolute state tolerance of 1e-10 and an absolute score tolerance of 1e-08; the wider-longdouble replay is required: yes.

| Gate | Reported |
| --- | --- |
| reference | yes |
| calibration_unique_drives | yes |
| candidate_calibration | yes |
| primary_unique_drives | yes |
| zero_kick | yes |
| candidate_shadow_band | yes |
| candidate_precision | yes |
| candidate_trajectory | yes |

| Model | Precision valid | State max | Score max | Reason |
| --- | --- | --- | --- | --- |
| Candidate | yes | 1.7e-15 | 1.25e-14 | none recorded |
| Stable-gain, original drive | yes | 2.82e-16 | 5.91e-15 | none recorded |
| Resonator, original drive | yes | 1.93e-16 | 6.09e-15 | none recorded |
| Stable-gain, RMS-matched | yes | 3.2e-16 | 6.2e-15 | none recorded |
| Resonator, RMS-matched | yes | 5.21e-16 | 9.78e-15 | none recorded |

## Secondary sweep

The sweep covers nine gains by three noise levels, with 64 starts per cell, burn 8192 and 4096 retained arrivals. Gains include g*. At zero and nominal noise, anchor results are descriptive, not separate confirmations. The natural a-band fraction labels anchors outside a gain's typical amplitude. First-half and second-half RMS expose slow transients near g*, and a fixed burn-in is not a stationarity proof. Phase dispersion uses only intervals whose endpoint radii both exceed 0.1 times mean R. Empty estimates are undefined and shown as missing.

- Cells not reported: 0 of 27.
- No reported sweep cell is marked invalid.

Amplitude and origin-eigenvalue summaries:

| Gain | Noise | Valid | Origin eigenvalues | Pole modulus | Modal RMS | First-half RMS | Second-half RMS | Fraction at origin | Natural a-band fraction |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.95 | 0 | yes | 0.9000 +0.2958i | 0.9474 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 |
| 0.95 | 0.05 | yes | 0.9000 +0.2958i | 0.9474 | 0.085 | 0.084 | 0.085 | 0.600 | 0.000 |
| 0.95 | 0.5 | yes | 0.9000 +0.2958i | 0.9474 | 0.389 | 0.389 | 0.389 | 0.027 | 0.392 |
| 1.04 | 0 | yes | 0.9450 +0.2846i | 0.9869 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 |
| 1.04 | 0.05 | yes | 0.9450 +0.2846i | 0.9869 | 0.128 | 0.128 | 0.128 | 0.286 | 0.005 |
| 1.04 | 0.5 | yes | 0.9450 +0.2846i | 0.9869 | 0.409 | 0.409 | 0.410 | 0.021 | 0.369 |
| 1.06 | 0 | yes | 0.9550 +0.2810i | 0.9955 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 |
| 1.06 | 0.05 | yes | 0.9550 +0.2810i | 0.9955 | 0.145 | 0.146 | 0.145 | 0.208 | 0.018 |
| 1.06 | 0.5 | yes | 0.9550 +0.2810i | 0.9955 | 0.414 | 0.414 | 0.414 | 0.020 | 0.363 |
| 1.07 | 0 | yes | 0.9600 +0.2791i | 0.9997 | 0.002 | 0.002 | 0.001 | 1.000 | 0.000 |
| 1.07 | 0.05 | yes | 0.9600 +0.2791i | 0.9997 | 0.155 | 0.156 | 0.155 | 0.170 | 0.031 |
| 1.07 | 0.5 | yes | 0.9600 +0.2791i | 0.9997 | 0.417 | 0.416 | 0.417 | 0.020 | 0.360 |
| 1.071 | 0 | yes | 0.9603 +0.2790i | 1.0000 | 0.011 | 0.011 | 0.010 | 1.000 | 0.000 |
| 1.071 | 0.05 | yes | 0.9603 +0.2790i | 1.0000 | 0.156 | 0.157 | 0.155 | 0.168 | 0.032 |
| 1.071 | 0.5 | yes | 0.9603 +0.2790i | 1.0000 | 0.417 | 0.416 | 0.417 | 0.020 | 0.360 |
| 1.072 | 0 | yes | 0.9610 +0.2787i | 1.0006 | 0.038 | 0.038 | 0.038 | 1.000 | 0.000 |
| 1.072 | 0.05 | yes | 0.9610 +0.2787i | 1.0006 | 0.158 | 0.158 | 0.157 | 0.163 | 0.035 |
| 1.072 | 0.5 | yes | 0.9610 +0.2787i | 1.0006 | 0.417 | 0.417 | 0.417 | 0.020 | 0.359 |
| 1.08 | 0 | yes | 0.9650 +0.2771i | 1.0040 | 0.097 | 0.097 | 0.097 | 0.000 | 0.000 |
| 1.08 | 0.05 | yes | 0.9650 +0.2771i | 1.0040 | 0.167 | 0.167 | 0.166 | 0.133 | 0.053 |
| 1.08 | 0.5 | yes | 0.9650 +0.2771i | 1.0040 | 0.419 | 0.419 | 0.419 | 0.019 | 0.357 |
| 1.1 | 0 | yes | 0.9750 +0.2727i | 1.0124 | 0.169 | 0.169 | 0.169 | 0.000 | 0.000 |
| 1.1 | 0.05 | yes | 0.9750 +0.2727i | 1.0124 | 0.193 | 0.193 | 0.192 | 0.072 | 0.140 |
| 1.1 | 0.5 | yes | 0.9750 +0.2727i | 1.0124 | 0.424 | 0.424 | 0.424 | 0.018 | 0.350 |
| 1.2 | 0 | yes | 1.0250 +0.2437i | 1.0536 | 0.330 | 0.330 | 0.330 | 0.000 | 1.000 |
| 1.2 | 0.05 | yes | 1.0250 +0.2437i | 1.0536 | 0.330 | 0.329 | 0.330 | 0.000 | 0.969 |
| 1.2 | 0.5 | yes | 1.0250 +0.2437i | 1.0536 | 0.451 | 0.451 | 0.451 | 0.013 | 0.307 |

Anchor challenge at each cell:

| Gain | Noise | Anchor R_- | Anchor R_+ | Anchor K | Anchor a-band fraction |
| --- | --- | --- | --- | --- | --- |
| 0.95 | 0 | 0.535 | 0.579 | 0.045 | 0.153 |
| 0.95 | 0.05 | 0.557 | 0.595 | 0.038 | 0.197 |
| 0.95 | 0.5 | 0.929 | 0.923 | -0.006 | 0.391 |
| 1.04 | 0 | 0.478 | 0.543 | 0.065 | 0.333 |
| 1.04 | 0.05 | 0.497 | 0.555 | 0.058 | 0.449 |
| 1.04 | 0.5 | 0.921 | 0.915 | -0.005 | 0.374 |
| 1.06 | 0 | 0.470 | 0.539 | 0.069 | 0.431 |
| 1.06 | 0.05 | 0.487 | 0.549 | 0.062 | 0.551 |
| 1.06 | 0.5 | 0.919 | 0.914 | -0.005 | 0.369 |
| 1.07 | 0 | 0.466 | 0.537 | 0.071 | 0.514 |
| 1.07 | 0.05 | 0.483 | 0.547 | 0.065 | 0.608 |
| 1.07 | 0.5 | 0.918 | 0.913 | -0.005 | 0.366 |
| 1.071 | 0 | 0.466 | 0.537 | 0.071 | 0.514 |
| 1.071 | 0.05 | 0.482 | 0.547 | 0.065 | 0.612 |
| 1.071 | 0.5 | 0.918 | 0.913 | -0.005 | 0.366 |
| 1.072 | 0 | 0.465 | 0.537 | 0.072 | 0.528 |
| 1.072 | 0.05 | 0.482 | 0.547 | 0.065 | 0.619 |
| 1.072 | 0.5 | 0.918 | 0.913 | -0.005 | 0.365 |
| 1.08 | 0 | 0.463 | 0.536 | 0.073 | 0.611 |
| 1.08 | 0.05 | 0.479 | 0.545 | 0.067 | 0.663 |
| 1.08 | 0.5 | 0.917 | 0.912 | -0.005 | 0.362 |
| 1.1 | 0 | 0.457 | 0.534 | 0.077 | 1.000 |
| 1.1 | 0.05 | 0.472 | 0.543 | 0.071 | 0.765 |
| 1.1 | 0.5 | 0.916 | 0.910 | -0.006 | 0.357 |
| 1.2 | 0 | 0.456 | 0.545 | 0.089 | 1.000 |
| 1.2 | 0.05 | 0.465 | 0.549 | 0.084 | 0.987 |
| 1.2 | 0.5 | 0.906 | 0.900 | -0.007 | 0.309 |

Circular phase dispersion and valid interval fractions:

| Gain | Noise | Dispersion lag 8 | Dispersion lag 24 | Dispersion lag 48 | Dispersion lag 96 | Valid fraction lag 8 | Valid fraction lag 24 | Valid fraction lag 48 | Valid fraction lag 96 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.95 | 0 | missing | missing | missing | missing | 0.000 | 0.000 | 0.000 | 0.000 |
| 0.95 | 0.05 | 0.361 | 0.762 | 0.937 | 0.986 | 0.756 | 0.748 | 0.747 | 0.747 |
| 0.95 | 0.5 | 0.786 | 0.991 | 0.998 | 0.993 | 0.991 | 0.991 | 0.991 | 0.991 |
| 1.04 | 0 | missing | missing | missing | missing | 0.000 | 0.000 | 0.000 | 0.000 |
| 1.04 | 0.05 | 0.202 | 0.487 | 0.718 | 0.915 | 0.908 | 0.904 | 0.902 | 0.902 |
| 1.04 | 0.5 | 0.728 | 0.982 | 0.997 | 0.992 | 0.993 | 0.993 | 0.993 | 0.993 |
| 1.06 | 0 | missing | missing | missing | missing | 0.000 | 0.000 | 0.000 | 0.000 |
| 1.06 | 0.05 | 0.164 | 0.403 | 0.626 | 0.853 | 0.935 | 0.932 | 0.931 | 0.931 |
| 1.06 | 0.5 | 0.715 | 0.979 | 0.997 | 0.992 | 0.994 | 0.994 | 0.994 | 0.994 |
| 1.07 | 0 | missing | missing | missing | missing | 0.000 | 0.000 | 0.000 | 0.000 |
| 1.07 | 0.05 | 0.146 | 0.361 | 0.574 | 0.810 | 0.950 | 0.947 | 0.947 | 0.947 |
| 1.07 | 0.5 | 0.708 | 0.978 | 0.996 | 0.991 | 0.994 | 0.994 | 0.994 | 0.994 |
| 1.071 | 0 | missing | missing | missing | missing | 0.000 | 0.000 | 0.000 | 0.000 |
| 1.071 | 0.05 | 0.145 | 0.358 | 0.571 | 0.807 | 0.951 | 0.948 | 0.948 | 0.948 |
| 1.071 | 0.5 | 0.707 | 0.978 | 0.996 | 0.991 | 0.994 | 0.994 | 0.994 | 0.994 |
| 1.072 | 0 | 0.012 | 0.003 | 0.015 | 0.018 | 0.822 | 0.822 | 0.822 | 0.822 |
| 1.072 | 0.05 | 0.143 | 0.352 | 0.563 | 0.800 | 0.952 | 0.950 | 0.950 | 0.950 |
| 1.072 | 0.5 | 0.706 | 0.977 | 0.996 | 0.991 | 0.994 | 0.994 | 0.994 | 0.994 |
| 1.08 | 0 | 0.011 | 0.004 | 0.012 | 0.017 | 1.000 | 1.000 | 1.000 | 1.000 |
| 1.08 | 0.05 | 0.127 | 0.316 | 0.517 | 0.758 | 0.963 | 0.961 | 0.961 | 0.961 |
| 1.08 | 0.5 | 0.701 | 0.976 | 0.996 | 0.991 | 0.994 | 0.994 | 0.994 | 0.994 |
| 1.1 | 0 | 0.010 | 0.002 | 0.008 | 0.016 | 1.000 | 1.000 | 1.000 | 1.000 |
| 1.1 | 0.05 | 0.091 | 0.228 | 0.394 | 0.626 | 0.980 | 0.979 | 0.979 | 0.979 |
| 1.1 | 0.5 | 0.686 | 0.972 | 0.996 | 0.991 | 0.995 | 0.995 | 0.995 | 0.995 |
| 1.2 | 0 | 0.008 | 0.000 | 0.000 | 0.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| 1.2 | 0.05 | 0.023 | 0.051 | 0.098 | 0.185 | 1.000 | 1.000 | 1.000 | 1.000 |
| 1.2 | 0.5 | 0.613 | 0.946 | 0.993 | 0.990 | 0.996 | 0.996 | 0.996 | 0.996 |

## Figures

![Amplitude recovery](amplitude.png)

Figure 1. Inward recovery, outward recovery, directional contrast and the candidate radial curves against time after the kick. The shaded band is the primary window. A panel without a curve says so.

![Phase separation](phase.png)

Figure 2. Circular phase separation from the shadow branch, and the fraction of samples retained after the both-radii exclusion. Gaps are excluded times.

![Sweep](sweep.png)

Figure 3. Descriptive sweep over gain and noise. Rows are noise levels, columns are gains with g* marked. Grey cells are missing or not reported, and invalid cells are labelled.

## Limits and interpretation

- The recovery scores use fixed anchor phases, fixed starting states and a finite window. The intervals are approximate for that design. They do not describe the attractor or its basin.
- Every model is scored in the candidate's radial coordinate, R(arg z). That removes radius variation with angle but is not an equilibrium coordinate for the controls.
- Anchors are not equilibria, and they are not typical conditioning events under every model. A score at an anchor outside a model's typical amplitude says where the model was started, not how often that happens.
- Original-drive controls share the candidate's input scale and are descriptive. RMS-matched controls match pooled modal RMS within tolerance on the validation split only. They do not match spectra, full distributions or innovation-to-state coupling.
- Equivalence is restricted to these scores, conditions and margins. It is not proof of identical mechanisms or path laws, and a nonsignificant difference is not equivalence.
- Phase separation is a circular branch-timing diagnostic. It is not synchronisation evidence and not the primary test. Excluded times are those where either radius is below the phase floor, and they appear as gaps.
- Sweep and other-window results are secondary. They do not substitute for the weak-forcing test, and the zero and nominal noise cells are descriptive.
- A fixed burn-in is not proof of stationarity. Slow transients near g* can look like first-half and second-half differences, and noise can smooth the crossing.
- A radial density peak away from zero does not show an origin hole. Angular dispersion is a phase-diffusion diagnostic, not a diffusion coefficient.
- Divergence after a small kick under identical input is a finite-time response. It is not a Lyapunov estimate and not deterministic sensitivity.
- Nothing here supports a claim of chaos, a stochastic invariant curve, a noise-robust limit cycle, necessary feedback across architectures, basins or archetypal emergence.

## Artifacts and replay

- `config.json`: configuration used for this run
- `protocol.md`: frozen protocol copy, hashed in the manifest
- `summary.json`: summary rendered in this report
- `manifest.json`: SHA-256 of config and protocol, source and dependency versions, stream scheme
- eight compressed archives with replay arrays: calibration.npz, primary-candidate.npz, primary-inputs.npz, primary-resonator_matched.npz, primary-resonator_original.npz, primary-stable_gain_matched.npz, primary-stable_gain_original.npz, sweep.npz
- Figures: amplitude.png, phase.png, sweep.png, and the logo copy `j4rvis-logo.svg`.
Replay into a new directory with the same lock and interpreter: `uv run --locked python -m archetypal_dynamics.discrimination --config experiments/001f-discrimination/config.json --out NEW_DIR`. The runner refuses to overwrite earlier results.
