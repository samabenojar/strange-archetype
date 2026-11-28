# Proposed follow-up: isolate noise response and twist

**Proposal only. Not frozen, implemented, or run.** The [1J confirmation](confirmation-results/report.md) remains unchanged: the late original-circle gap replicated, and the late revised-circle comparison was valid but unresolved. This study would test which changes matter within the circle family, not reopen that decision or fit another oscillator.

## Four arms, no refitting

All arms share the archived circle radius, unforced radial law, and base rotation. Use the exact archived 1H input multiplier and modal input, and the exact 1J coefficients and smooth feature settings.

| Arm | Input response | Off-circle rotation |
|---|---|---|
| Original | Archived additive modal input | Base rotation only |
| Noise response only | 1J angular and log-radial responses | Base rotation only |
| Twist only | Archived additive modal input applied after the twisted unforced update | Base rotation plus 1J twist |
| Full revised | 1J angular and log-radial responses | Base rotation plus 1J twist |

The original and full-revised arms must reproduce their archived updates exactly. In the twist-only arm, evaluate the 1J unforced update at zero innovation, then add the original modal input at the actual innovation. In the noise-only arm, set only the twist coefficient array to zero. Neither ablation learns a new parameter.

## Fresh comparison

Use new independent blocks, sharing one innovation vector per block and phase across all arms and branches. Retain the 1J phase anchors, raw-radius-preserving ±0.20 rad kicks, horizon, and signed-alignment definition. Use steps **769–1024** as the sole decision window and steps **65–128** descriptively. The estimand concerns this finite late window, not permanent phase memory.

Estimate four paired simple effects, always enabled minus disabled: noise response with twist off and on, and twist with the revised noise response off and on. For each effect use the pair's joint eligibility mask. Estimate the interaction directly as `(full revised − twist only) − (noise response only − original)` on a common four-arm eligibility mask. Do not subtract simple effects that were estimated on different masks. Average within blocks before inference; use shared block-bootstrap indices for the adjusted intervals.

## Freeze before drawing data

Specify a fresh seed, fixed block count, bootstrap family (including the five primary contrasts and any interval-based validity gates), and per-contrast eligibility rules before drawing confirmation data. Keep the 1J signed-alignment margins: an adjusted interval strictly within ±0.10 supports equivalence; one wholly above +0.20 or wholly below −0.20 supports a meaningful effect in that direction; otherwise the result is unresolved if valid. A failed or unavailable gate makes the affected contrast inconclusive.

Prespecify finiteness, applicable radius positivity, support, branch–shadow amplitude error, kick, zero-kick replay, and wider-precision checks. Report eligibility and extrapolation by arm. Do not require an ablation to match a response it intentionally omits. Preserve 1J's files and the unresolved decision regardless of this study's outcome. A component effect or interaction within the circle family would not establish that the 1J candidate–revised gap closed.
