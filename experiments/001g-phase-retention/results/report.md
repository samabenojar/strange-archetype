# Milestone 1G: Direct phase retention

**Frozen decision: distinctive finite-window retention.**

Amplitude validity and phase retention are reported separately. Intervals use the frozen eight-endpoint family.

| Primary comparison | Held-out RMS error | Validation band fraction | Amplitude error [interval] | Min block phase eligibility* | Retention or contrast [interval] | Valid phase result |
|---|---:|---:|---:|---:|---:|---|
| candidate | 0.00% | 88.49% | 0.042263 [0.040657, 0.043894] | 0.99805 | 0.98725 [0.9519, 1.0238] | yes |
| stable_gain | 0.46% | 43.05% | 1.6294e-06 [1.4084e-06, 1.8841e-06] | 0.98438 | 0.98693 [0.95162, 1.0235] | yes |
| resonator | 0.40% | 35.42% | 0.0012002 [0.0011859, 0.0012148] | 0.97119 | 0.98708 [0.95161, 1.0237] | yes |
| slow_resonator | 0.66% | 34.58% | 0.045217 [0.044289, 0.046151] | 0.95703 | 0.84139 [0.79691, 0.8857] | yes |

*Candidate-only mask for the absolute candidate score; joint mask for contrasts.

Equivalent controls: none. Per-control advantage: stable_gain, resonator, slow_resonator. 
Candidate minus control is a paired signed-alignment contrast, not a contrast of unconditional circular distances.

## Calibration and numerical checks

| Model | σ matched | Unit-input RMS (linear) | Pole modulus | Precision max state error | Precision passed |
|---|---:|---:|---:|---:|---|
| candidate | 0.05 | n/a | 1.0536 | 2.9835e-15 | True |
| stable_gain | 0.35 | n/a | 0.94736 | 3.6146e-16 | True |
| resonator | 0.16268 | 2.0259 | 0.94736 | 8.7506e-16 | True |
| slow_resonator | 0.075034 | 4.3924 | 0.98923 | 1.7365e-15 | True |

Global gates and kick errors: `{"reference": true, "modal_gap": 0.0012963509799561734, "anchor_mean_radius": 0.32394497242042475, "kicks": true, "kick_radius_error": 1.1102230246251565e-16, "kick_angle_error": 3.3306690738754696e-16, "challenge_unique": true, "zero_kick": true}`. See `summary.json` for the frozen calibration grid and per-model, per-arm time curves and windows.

## Descriptive late-window response by arm

| Arm | Model | Signed alignment | Circular separation | Phase eligibility | Absolute amplitude error | Full-state distance |
|---|---|---:|---:|---:|---:|---:|
| primary | candidate | 0.98725 | 0.036192 | 0.99998 | 0.042263 | 0.090556 |
| primary | stable_gain | -2.9183e-07 | 1.8344e-10 | 0.99356 | 1.6294e-06 | 1.0547e-06 |
| primary | resonator | 0.00030745 | 6.3566e-06 | 0.98922 | 0.0012002 | 0.00079294 |
| primary | slow_resonator | 0.14458 | 0.0056438 | 0.98616 | 0.045217 | 0.033316 |
| equal_drive | candidate | 0.98725 | 0.036192 | 0.99998 | 0.042263 | 0.090556 |
| equal_drive | stable_gain | 0.0013431 | 1.3392e-05 | 0.86118 | 0.00062699 | 0.00041611 |
| equal_drive | resonator | 0.0020536 | 3.308e-05 | 0.89853 | 0.001199 | 0.00079294 |
| equal_drive | slow_resonator | 0.28675 | 0.009232 | 0.97527 | 0.042657 | 0.033316 |
| unforced | candidate | 1.0211 | 0.021709 | 1 | 0.04039 | 0.094042 |
| unforced | stable_gain | n/a | n/a | 0 | 0.00049227 | 0.0006183 |
| unforced | resonator | n/a | n/a | 0 | 0.00060516 | 0.00079294 |
| unforced | slow_resonator | 0.99847 | 0.021355 | 1 | 0.015575 | 0.033316 |
| on_curve | candidate | 0.97007 | 0.035242 | 0.99998 | 0.041495 | 0.088911 |
| on_curve | stable_gain | -2.7535e-07 | 1.5056e-10 | 0.99356 | 1.4958e-06 | 9.6685e-07 |
| on_curve | resonator | 0.00026959 | 6.119e-06 | 0.98923 | 0.0011703 | 0.00076211 |
| on_curve | slow_resonator | 0.14443 | 0.0055147 | 0.98611 | 0.044965 | 0.032973 |

Descriptive arm averages pool eligible observations and are not the block-weighted primary estimators. In the unforced arm a phase near the origin may be unobservable; missing alignment is not zero retention. The slow control was fixed before simulation. Output-RMS matching does not equalize spectra or full amplitude distributions.

Common forcing can synchronize even a self-sustaining oscillator. These are finite-window statements about the specified conditions, not permanent phase memory or proof that feedback is necessary across architectures.

Replay into a new directory: `uv run --locked python -m archetypal_dynamics.phase_retention --config experiments/001g-phase-retention/config.json --out NEW_DIR`.
