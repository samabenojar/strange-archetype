![J4RVIS logo](j4rvis-logo.svg)

# 1J calibration report

Eligible for confirmation: **True**. This reports calibration and validation only. No phase-kick trajectory was generated and nothing here is a phase-retention result.

## Held-out response errors (limit 15.00%)

| Target | Revised (held-out) | Revised (fit) | Original (held-out, diagnostic) |
|---|---|---|---|
| twist | 5.96% | 5.98% | 100.00% |
| angular | 3.98% | 4.72% | 25.48% |
| radial | 12.23% | 12.48% | 18.83% |

Response gates: fit_full_rank=True, fit_finite=True, candidate_targets_finite=True, candidate_arrival=True, revised_arrival=True, revised_twist=True, revised_angular=True, revised_radial=True

## Natural validation

Unique drives: True. Valid: True.

| Model | RMS | RMS error vs candidate | Band occupancy | Valid |
|---|---|---|---|---|
| candidate | 0.32905 | 0.00% | 88.43% | True |
| original | 0.33042 | 0.42% | 96.89% | True |
| revised | 0.32960 | 0.17% | 96.86% | True |

### Extrapolation (descriptive, not clamp rates)

| Model | Offset >.24 max | Input >3 max | Union max | Union mean |
|---|---|---|---|---|
| candidate | 15.92% | 0.49% | 16.11% | 13.26% |
| original | 6.10% | 0.49% | 6.30% | 4.04% |
| revised | 5.98% | 0.49% | 6.20% | 4.10% |
