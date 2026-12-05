# Experiment 003 coupling by axial displacement

With mean activity matched, the full model had excess co-activation about 1.96 percentage points above the uncoupled control at distance 1, 0.65 at distance 2, and 0.095 at distance 4. This held for both start families. The distance-2 and distance-4 estimates were about 33% and 5% of the distance-1 benchmark, respectively.

| Start | Axial distance | Full excess (pp) | Matched excess (pp) | Full − matched (pp) | Simultaneous interval (pp) | Recognized full | Recognized matched |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bernoulli | 1 | 1.95693 | 0.00035 | 1.95658 | [1.95167, 1.96149] | 32/32 | 0/32 |
| Bernoulli | 2 | 0.64463 | -0.00130 | 0.64594 | [0.64257, 0.64941] | 32/32 | 0/32 |
| Bernoulli | 4 | 0.09454 | -0.00095 | 0.09548 | [0.09223, 0.09878] | 32/32 | 0/32 |
| Fixed count | 1 | 1.95990 | 0.00006 | 1.95984 | [1.95638, 1.96326] | 32/32 | 0/32 |
| Fixed count | 2 | 0.64538 | 0.00037 | 0.64501 | [0.64136, 0.64872] | 32/32 | 0/32 |
| Fixed count | 4 | 0.09362 | -0.00058 | 0.09420 | [0.09120, 0.09726] | 32/32 | 0/32 |

Excess is the difference in joint-active probability from uniform placement at the observed frame counts. The original covariance subtracts squared frame activity instead. The evaluation archive includes both scales, all four window covariances, and each run's original recognition cutoff. Recognition counts describe calls under the original rule. Distance 1 passed the full-model recurrence benchmark of at least 30 of 32 calls in each family.

The six contrast intervals have approximately 95% simultaneous coverage using Bonferroni-adjusted, independent-run percentile bootstraps with 20,000 resamples. All lower bounds clear zero and the frozen small-effect margin of 0.01 percentage points. Distance 4 has the smallest effect, and its intervals resolve it above that margin in both families.

![Excess co-activation by axial distance and model arm, with adjusted full-minus-matched intervals](results/coupling-distance.png)

## Activity matching

The independent calibration used 16 runs per family. Pooled mean activity was 10.25910% and fixed the zero-coupling spontaneous rate at 0.26684883 before evaluation. Each evaluation arm used 32 fresh runs per family. All 128 evaluation runs completed.

| Start | Full activity | Matched activity | Full − matched (pp) | 97.5% interval (pp) | Match |
| --- | ---: | ---: | ---: | ---: | --- |
| Bernoulli | 10.24028% | 10.25390% | -0.01362 | [-0.02984, 0.00297] | Pass |
| Fixed count | 10.24899% | 10.25709% | -0.00810 | [-0.02754, 0.01052] | Pass |

Both point estimates and intervals met the executed intervention's ±0.5 percentage-point activity tolerance.

## Measurement and reproducibility

At each tested offset d, use unordered pairs exactly d sites apart along a row or column with wraparound on the 48 × 48 torus. The two positive axial shifts enumerate 4,608 pairs per frame. Average over the same four 256-frame windows from simulation times 1024 through 2047. The 9 × 9 validation field gave 1, 2, and 2 occupied pairs at offsets 1, 2, and 4. All 64 archived confirmation fields reproduced their original distance-1 window scores, run scores, cutoffs, and calls. The full repository suite passed 309 tests.

The contrasts estimate the contribution of coupling under this intervention at the tested axial offsets and model rates. Activity matching equates mean late activity within tolerance. Spatial co-activation at distances 2 and 4 can arise from interactions propagated through the nearest-neighbor dynamics.

The study was frozen in `f4e7f42863d74bd846ad1269e89995426d65d563` before simulation. Use the frozen commit and a fresh output path. The calibration command verifies the original distance-1 fields and records, then saves the matched drive. The evaluation command checks the source and calibration hashes before running. [Protocol](protocol.md) · [Config](config.json) · [Calibration](results/calibration.json) · [Calibration freeze](results/freeze.json) · [Evaluation and run scores](results/evaluation.json)

```sh
freeze_commit=f4e7f42863d74bd846ad1269e89995426d65d563
out_parent=$(mktemp -d /tmp/003-coupling-distance.XXXXXXXX)
out="$out_parent/run"
reference_fields=/path/to/original/003/confirmation
uv run --locked python -m archetypal_dynamics.lattice_coupling_distance calibrate \
  --out "$out" --freeze-commit "$freeze_commit" --reference-fields "$reference_fields"
uv run --locked python -m archetypal_dynamics.lattice_coupling_distance evaluate \
  --out "$out" --freeze-commit "$freeze_commit"
```
