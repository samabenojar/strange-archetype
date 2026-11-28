# 001K frozen circle factorial

This follow-up to [001J](../001j-phase-rematch/confirmation-results/report.md) tests the separate and combined effects of the revised noise response and off-circle twist within the circle family. It uses the archived 001H and 001J parameters and the verified 001J calibration. No parameters are refit.

| Arm | Noise response | Rotation |
|---|---|---|
| Original | Archived additive modal input | Base rotation |
| Noise only | Revised angular and log-radial response | Base rotation |
| Twist only | Archived additive modal input after the unforced update | Revised twist |
| Full revised | Revised angular and log-radial response | Revised twist |

Use 128 independent blocks, 16 evenly spaced phase anchors with the same circle radius as 001J, and 1,024 updates after radius-preserving kicks of ±0.20 radians. Within each phase and block, share the standard normal innovation sequence across all arms, shadows, and kicked branches. Use PCG64 SeedSequence coordinates [712098341, 1, block, phase, 1]. The sole decision window is steps 769–1024 inclusive. Steps 65–128 are descriptive.

Use 001J signed alignment, sin(signed branch–shadow angle)/sin(kick). For each of the four simple effects, subtract the disabled arm from the enabled arm on their joint eligibility mask. For the interaction use (full revised − twist only) − (noise only − original) on the four-arm intersection. An observation requires both branch and shadow radii at least 0.10 times the circle radius in every involved arm. Require at least 90% eligibility in each block for each contrast. Average within blocks first, with equal weight across blocks. Retain all blocks.

Require finite paths and unique, finite independent innovation vectors. Require positive modal radii throughout and verify kick magnitude and radius preservation to 1e-12. Replay the first block with duplicate unperturbed starts and check that both branches reproduce the shadow to 1e-12. Recompute the first block in genuinely wider precision and require branch eligibility agreement and maximum physical state error at most 1e-9. For each arm and block require at least the archived minimum fraction (0.10) of trajectory states within the archived relative radius band [0.75, 1.25], using update-start states across the challenge. Report archived diagnostic feature-range excursions by arm. These are descriptive because the fitted feature maps are smooth outside these ranges. Measure normalized absolute branch–shadow radius errors over all primary-window observations. Each involved arm must have an adjusted amplitude-error upper bound strictly below 0.10.

Use the same 50,000 block bootstrap draws across the five primary contrasts and four amplitude-error means (nine two-sided percentile intervals). Use PCG64 SeedSequence coordinates [712098341, 2, 0, 0, 0] and quantiles at 0.05/18 and 1 − 0.05/18 with linear interpolation. An interval strictly within ±0.10 supports equivalence. An interval wholly above +0.20 or below −0.20 supports a meaningful effect in that direction. Other valid results are unresolved. A failed or unavailable gate makes the affected contrast inconclusive. Archive inputs and block scores.
