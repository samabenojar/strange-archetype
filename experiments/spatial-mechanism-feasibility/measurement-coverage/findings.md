# Measurement coverage findings

**Decision: Return to measurement development.** All 32 trajectories per mechanism completed the four-epoch schedule. The count gate required 92 points at every sampled time. The dependence gate required at least 24 of 32 trajectories in each coordinate to meet the same-support limit. The [frozen protocol](protocol.md) defines the screen and the [reference](reference.json) records the six limits.

## Count eligibility

| Mechanism | Scheduled native count range | Eligible frames | Complete epochs |
| --- | ---: | ---: | ---: |
| Excitable lattice | 140–338 | 8,192/8,192 | 128/128 |
| Adaptive movers | 461–461 | 8,192/8,192 | 128/128 |

Across all integer times, the lattice count ranged from 104 to 1128. Movers provided 461 points throughout.

## Dependence coverage

The table reports medians across trajectories for maximum inflation and across trajectory epochs for lag-one correlation and effective frames. Each inflation limit is the pooled labelled 90th percentile from 192 independent trajectories on the corresponding support.

| Mechanism | Coordinate | Labelled limit | Trajectories covered | Median maximum inflation | Median lag-one correlation | Median effective frames per epoch |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Excitable lattice | Axial | 2.690 | 31/32 | 1.281 | -0.024 | 64.0 |
| Excitable lattice | Diagonal | 2.670 | 32/32 | 1.372 | -0.036 | 64.0 |
| Excitable lattice | Two-dimensional | 2.697 | 32/32 | 1.576 | -0.001 | 61.9 |
| Adaptive movers | Axial | 6.438 | 7/32 | 7.006 | 0.737 | 11.3 |
| Adaptive movers | Diagonal | 5.181 | 9/32 | 5.761 | 0.632 | 14.7 |
| Adaptive movers | Two-dimensional | 7.344 | 17/32 | 7.303 | 0.761 | 10.8 |

The excitable lattice passed all three coordinates. The movers failed all three, with coverage of 7/32, 9/32, and 17/32 against the 24/32 requirement. All dependence values were defined. The mover epochs contained a median of about 11–15 effective frames per 64 scheduled observations. The current labelled dependence benchmark gives insufficient coverage for the movers at cadence 8.

The [diagnostics](diagnostics.json) include all six lag summaries, coordinate means by epoch, and the within-trajectory range of epoch means. The result addresses variance inflation under the frozen observation schedule. Support correction on native active sites, spontaneous recurrence, and mechanism equivalence remain open. [Recorded gate decisions](mechanisms.json)

## Verification and reproduction

All 241 repository tests passed. Independent recalculation reproduced the count decisions, labelled quantiles, and dependence decisions from the trajectory files. Exact replays of the first run per mechanism reproduced every recorded value. The design was committed as `19c8b84`. The reference file was written before mechanism generation and its SHA-256 is recorded in the mechanism result.

Run from the research worktree with Python 3.12.13, NumPy 2.5.5, and one OpenBLAS thread. Reuse the same run directory and inputs to resume an interrupted stage.

```sh
uv sync --locked
study=experiments/spatial-mechanism-feasibility/measurement-coverage
trial=$(mktemp -d /tmp/spatial-coverage.XXXXXXXX)
for stage in reference mechanisms; do
  OPENBLAS_NUM_THREADS=1 uv run --locked python -m archetypal_dynamics.spatial_coverage \
    "$stage" --config "$study/config.json" --out "$trial" --workers 8
done
OPENBLAS_NUM_THREADS=1 uv run --locked python -m unittest discover -s tests
```

The local raw archive is `.research/runs/spatial-mechanism-coverage-19c8b84.tar.gz` in the main checkout. It includes reference and mechanism trajectories, replays, and the independent verification script. Its SHA-256 is `ec3ff6690b02f8341a48ef3033ba4028d6be8957900031a13e5973365a167df8`.
