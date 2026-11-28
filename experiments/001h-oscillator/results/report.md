# Milestone 1H: Self-sustaining oscillator comparison

The [archived 1G benchmark](../../001g-phase-retention/results/report.md) remains unchanged. Its candidate alignment was 0.98725 at steps 65–128; 1H uses fresh seeds and one self-sustaining control.

| Window | Decision | Candidate signed alignment | Candidate − circle | Candidate amplitude error | Circle amplitude error | Minimum candidate / joint phase eligibility |
|---|---|---:|---:|---:|---:|---:|
| benchmark | equivalence | 0.94231 [0.90329, 0.98116] | -0.02858 [-0.05815, 0.00205] | 0.03974 [0.03817, 0.04131] | 0.01779 [0.01724, 0.01834] | 1.0000 / 1.0000 |
| primary | unresolved | 0.39853 [0.35064, 0.45012] | -0.33466 [-0.40766, -0.26141] | 0.02232 [0.01978, 0.02496] | 0.01568 [0.01425, 0.01720] | 0.9990 / 0.9990 |

## Calibration and measurement checks

Held-out relative errors (radius, rotation, radial recovery): 0.00%, 0.00%, 0.01%; deterministic match passed. Held-out noisy RMS mismatch: 0.18%; noisy match passed. Amplitude-band coverage: candidate 88.56%, circle 96.95%.

One-step phase-response RMS (rad per standardized innovation): candidate 0.06143, circle 0.04703; relative profile mismatch 23.90% (substantial). Even one-step agreement would not match phase response at every radius or after multiple steps. Do not attribute any retention difference to the original feedback loop.

Kick check: True; unique challenge innovations: True; complete challenge: True. Extended-precision audits: `{"candidate": {"valid": true, "max_error": 5.959188492058592e-14, "eligible_equal": true}, "circle": {"valid": true, "max_error": 2.2165023993731686e-13, "eligible_equal": true}}`.

## Descriptive response across the 1,024-step horizon

| Steps | Model | Signed alignment | Circular separation | Radius error / reference radius | Phase eligibility |
|---|---|---:|---:|---:|---:|
| 1–64 | candidate | 0.99062 | 0.02386 | 0.04305 | 1.00000 |
| 1–64 | circle | 0.98777 | 0.02106 | 0.01692 | 1.00000 |
| 65–128 | candidate | 0.94231 | 0.02940 | 0.03974 | 1.00000 |
| 65–128 | circle | 0.97090 | 0.02372 | 0.01779 | 1.00000 |
| 129–256 | candidate | 0.87657 | 0.04116 | 0.03809 | 0.99999 |
| 129–256 | circle | 0.95722 | 0.02889 | 0.01763 | 1.00000 |
| 257–512 | candidate | 0.71804 | 0.05254 | 0.03275 | 1.00000 |
| 257–512 | circle | 0.91188 | 0.03962 | 0.01736 | 1.00000 |
| 513–768 | candidate | 0.53262 | 0.05701 | 0.02651 | 0.99999 |
| 513–768 | circle | 0.81458 | 0.04766 | 0.01621 | 1.00000 |
| 769–1024 | candidate | 0.39852 | 0.05476 | 0.02232 | 0.99999 |
| 769–1024 | circle | 0.73321 | 0.05722 | 0.01568 | 1.00000 |

Signed alignment and circular separation are different observables. Similar scores can mean comparable retention or comparable loss. The circles are imposed by the control; equivalence concerns phase retention, not emergence of its geometry or permanent phase memory. Full time curves and calibration profiles are in `summary.json`.

Replay: `uv run --locked python -m archetypal_dynamics.oscillator_comparison --config experiments/001h-oscillator/config.json --out NEW_DIR`.
