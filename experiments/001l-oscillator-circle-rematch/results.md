# 001L results — decisive oscillator versus revised circle rematch

## Confirmatory result

**The candidate and revised circle are practically equivalent on late signed phase alignment under the frozen conditions.** Over steps **769–1024**, the candidate-minus-revised-circle contrast was **+0.03671 [ +0.01742, +0.05588 ]**. The full adjusted interval lies inside (−0.10, +0.10), and the upper bound is far below the +0.20 practical superiority threshold. The interval supports a small positive mean difference within the equivalence bounds.

The holdout comprised 1,024 independent paired blocks, each with both kicks at 16 fixed phases and 1,024 shared-input steps per phase. The 001J paired block SD was 0.24051. Planning used SD 0.30, required 760 blocks for 90% normal-approximation power at |effect|=.06 for equivalence or .24 for superiority, and fixed 1,024 blocks for approximately 96.94% power at those alternatives. The observed paired SD was 0.25644 (SE 0.00801). The realised adjusted interval width was 0.03846.

The three two-sided percentile intervals use 50,000 bootstrap draws of complete blocks, at .05/6 and 1−.05/6. Independent recalculation from the saved scores reproduced all three estimates and endpoints exactly. See the [frozen protocol](protocol.md), [primary results](results/primary.json) and [block-level data](results/block-scores.npz).

## Baseline replay

The implementation and calibration archives were taken from 001K closeout `9c68aa62fdaa9706cb3680a9e8f19f79f1337ed3`. The full frozen 001J three-arm confirmation reproduced the archived report and summary byte for byte and every saved block-score and challenge-input array exactly. The late revised contrast was +0.04981 [−0.0112, +0.1095], unresolved. The early revised contrast was +0.01771, with its adjusted interval within the equivalence bounds. The original control led the candidate by 0.3462 in 001J's late window. The 001J protocol and input configuration still describe the pre-execution freeze state. Its results archive records execution. See the [001J archived report](../001j-phase-rematch/confirmation-results/report.md) and [confirmation archive](../001j-phase-rematch/confirmation-results/summary.json).

001G established finite-window retention against damped controls at steps 65–128. 001H found early equivalence with the original self-sustaining circle and a large late difference in that circle's direction. 001I reproduced the original-circle gap. Its fitted control failed twist calibration (25.91% versus a 15% limit) and exceeded the hard offset clipping limit in 4 of 64 natural runs. 001J replaced that calibration with smooth bounded features and multiplicative radial response. 001K isolated the circle's twist and noise response experimentally. See the [001G report](../001g-phase-retention/results/report.md), [001H findings](../001h-oscillator/findings.md), [001I findings](../001i-noise-response/findings.md), [001J calibration protocol](../001j-phase-rematch/calibration-protocol.md) and [001K findings](../001k-circle-factorial/findings.md).

## Validity

All mandatory gates passed. Both systems passed radius-preserving and signed-angle checks on the ±0.20-radian kicks and exact duplicate-branch replay at zero kick. The reference, original-circle parameters, revised source and frozen coefficient archive passed the pinned hash checks. The autonomous candidate update matched its reference equation. The first-block longdouble audit agreed on eligibility, with maximum physical-state errors of 1.27×10⁻¹³ for the candidate and 1.13×10⁻¹³ for the revised circle against a 10⁻⁹ tolerance.

| Held-out probe | Revised relative error | Candidate RMS | Revised RMS | Error limit |
| --- | ---: | ---: | ---: | ---: |
| Twist, radians | 5.96% | 0.01424 | 0.01422 | 15% |
| Angular input response, radians | 3.98% | 0.12407 | 0.12446 | 15% |
| Radial input response, in units of R̄ | 12.23% | 0.09828 | 0.09493 | 15% |

The minimum raw arrival radius over fit and held-out probe grids was 0.5266 R̄ for the candidate and 0.5737 R̄ for the revised circle, above the 0.10 R̄ floor for phase measurement. The revised circle obeyed the unforced radial law and on-circle angular increment. Radius stayed positive on the extreme deterministic probes and every natural and challenge trajectory. The pinned update uses smooth tanh features and the exponential radial factor, with no hard clip or radius floor. In the challenge, 3.857% of revised update-start radii exceeded the calibrated offset diagnostic range and 0.268% of innovations exceeded its input range. The union averaged 4.115% and peaked at 5.235% in a block. These measure extrapolation.

The independent 64-run natural replay passed. Candidate versus revised pooled RMS was 0.329231 versus 0.329259, a relative difference of 0.0085% against a 5% limit. Band occupancy was 88.70% versus 96.67%, above 10% in both arms. The minimum joint and candidate-marginal challenge phase eligibility was 99.74% over the 1,024 late-window blocks. The adjusted normalised radial-error upper bounds were 0.02331 and 0.01191, below 0.10 in both arms. See the [validation data](results/validation.json) and [numerical checks](results/primary.json).

## Execution and verification

The protocol was committed at `841e500` before holdout outcomes were available. Calibration used a distinct development root, and both roots were distinct from 001G–001K. All 16,384 holdout innovation vectors were finite and unique. Each vector was shared by both systems and all three branches for its block and phase. The sample stopped at exactly 1,024 blocks with one full-sample inference, with the frozen windows, coefficients and thresholds. Before the full run, a reproducibility smoke test checked matching calculations on the first two locked seeds without inspecting their scores. The committed test uses a separate test-only seed. The post-primary replay regenerated the exact innovations and reproduced every primary paired block score. See the [primary manifest](results/manifest.json) and [reproduction instructions](README.md).

## Post-primary phase diagnostics

The early window (steps 65–128) is diagnostic. The other windows, all geometry measurements, and the circle manipulations below are exploratory. Nominal 95% intervals in this section are pointwise.

| Window | Candidate signed | Revised signed | Paired difference | Candidate unsigned | Revised unsigned |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1–64 | 1.0102 | 0.9923 | +0.0180 | 0.0255 | 0.0238 |
| 65–128, early diagnostic | 0.9804 | 0.9730 | +0.0074 | 0.0346 | 0.0337 |
| 129–256 | 0.9019 | 0.9029 | −0.0010 | 0.0461 | 0.0470 |
| 257–512 | 0.7409 | 0.7268 | +0.0141 | 0.0604 | 0.0621 |
| 513–768 | 0.5381 | 0.5134 | +0.0247 | 0.0636 | 0.0637 |
| 769–1024, primary window | 0.3926 | 0.3559 | +0.0367 | 0.0571 | 0.0543 |

Early signed alignment was close, +0.00737 [+0.00032, +0.01441], consistent with the historical early comparison. Late unsigned separation was also close, with paired difference +0.00279 [−0.00122, +0.00679]. It rose from the early window as signed alignment fell, then decreased in both systems from its 513–768 window average. This pattern shows broadening angular offsets followed by partial contraction in separation. It does not imply that all branches synchronised.

Late reversal occupancy was 2.47% for the candidate and 2.20% for the circle. The paired difference was +0.27 percentage points [+0.03, +0.51]. Branch-cut crossings were rarer, 0.053% and 0.047% of eligible adjacent observations. The candidate had slightly more reversed observations despite higher signed alignment. Occupancy alone cannot explain the circle's lower signed alignment. The offset dispersion (mean block circular variance) was 0.0530 versus 0.0509 late, up from 0.0146 versus 0.0139 early. Mean normalised radial error declined from 0.0416 versus 0.0194 early to 0.0226 versus 0.0114 late. Signed-alignment loss thus co-occurred with radial relaxation and a wider angular offset distribution.

![Signed alignment, unsigned separation and reversal occupancy over time](diagnostics/phase-diagnostics.png)

The light bands highlight the early diagnostic window and the primary late window.

Late shadow rotation averaged 0.26021 and 0.26752 radians per step. Within each system, the signed kick-minus-shadow frequency offsets, measured separately by kick direction, had means within 6.1×10⁻⁶ radians per step of zero. A cross-model frequency mismatch is present, while the small within-system means give little indication of uniform accumulated relative drift. Positive and negative individual drifts can still cancel. Opposite-sign observations persisted far more often than new zero crossings occurred. Excluding wraps, zero-crossing rates were at most 0.0029% per eligible adjacent update for each kick direction.

The zero-forcing replay gave late signed alignment of 1.0213 and 1.0000, unsigned separation of 0.0217 and 0.0199, and no reversals in either model. Compared with the forced traces, it points to shared forcing as a driver of alignment loss and angular dispersion under these starts. The measurements allow both decorrelation and contraction of offsets over the forced run, with scope for branch-level heterogeneity. See the [geometry summaries](diagnostics/diagnostics.json).

## Exploratory circle noise-response replay

The candidate and all four 001K circle arms used the same innovations on 001L's holdout. The exact full-revised replay reproduced every saved primary contrast score. All four circles completed with finite positive radii and passed the first-block precision audit. Each contrast used its joint eligibility mask and kept all 1,024 blocks.

| Late contrast | Mean | Nominal 95% interval |
| --- | ---: | ---: |
| Revised versus original noise response, twist off | −0.2572 | [−0.2700, −0.2446] |
| Revised versus original noise response, twist on | −0.1922 | [−0.2050, −0.1796] |
| Noise-by-twist interaction | +0.0651 | [+0.0496, +0.0805] |
| Candidate minus original circle | −0.3499 | [−0.3687, −0.3309] |
| Candidate minus noise-only circle | −0.0927 | [−0.1099, −0.0755] |
| Candidate minus twist-only circle | −0.1555 | [−0.1732, −0.1377] |

The twist-off noise effect is in the same direction and compatible in magnitude with 001K's −0.278 [−0.332, −0.227]. Changing the circle's noise response substantially reduced its lead against the fixed candidate. The noise-only circle still averaged higher signed alignment than the candidate, and the fully revised circle had the small positive candidate-minus-circle contrast in the primary analysis. Twist and its interaction with noise response are relevant to how the full control behaves. This manipulation identifies a change within the circle family. Attribution within the candidate would require a separate intervention and prediction. See the [sensitivity results and geometry](diagnostics/diagnostics.json), [paired replay data](diagnostics/noise-sensitivity-blocks.npz) and [001K results](../001k-circle-factorial/findings.md).

Record equivalence for this benchmark. If a follow-up is needed, prespecify a shared-noise dose comparison of these frozen systems with a prediction for how unsigned separation and signed alignment should change together.
