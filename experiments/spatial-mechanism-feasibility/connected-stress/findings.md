# Connected stress benchmark findings

**Decision: return to measurement development.** The selected benchmark covered both archived mover cohorts. Fresh labelled validation failed on axial shape matches and continuous connected recurrence. The fresh mechanism cohort was gated out.

## Archived diagnosis

Each vector lists the axial, diagonal, and two-dimensional bispectrum coordinates. These medians use the 64-frame cadence-8 windows and the schedule-matched continuous reference.

| Diagnostic | Pilot movers | Previous continuous reference | Revised development benchmark |
| --- | --- | --- | --- |
| Within-epoch variance inflation | 5.77, 4.40, 5.57 | 3.99, 2.47, 5.04 | 6.12, 4.89, 6.71 |
| Within-epoch profile SD | 0.02969, 0.01299, 0.02533 | 0.00898, 0.00422, 0.00528 | 0.00528, 0.00366, 0.00329 |
| Range across epoch means | 0.04206, 0.01281, 0.06017 | 0.00574, 0.00183, 0.00585 | 0.00693, 0.00356, 0.00678 |
| Epoch-mean variance divided by within-epoch batch prediction | 3.92, 2.88, 9.49 | 1.29, 1.10, 2.14 | 3.18, 2.06, 5.57 |

Within-epoch dependence explains the failed coverage gate directly: a constant epoch offset cancels in variance inflation. The movers also show slower variation across epochs. Their epoch means vary more than the batch prediction, especially in the two-dimensional coordinate. This excess persists at cadences 16 and 32 and appears in the independent earlier 32-run archive. The ratio cannot separate deterministic drift from stochastic variation slower than the batches. The revised benchmark increased normalized epoch-mean variation, while the absolute swings remained well below those of the movers. [Archived inputs](development-inputs.sha256) · [Full diagnosis and development results](development.json)

## Benchmark selection

The protocol held lattice turnover fixed and added slower continuous motion with connected, trajectory-specific intensity variation. Motion step 0.25 was the fastest setting meeting the archived coverage targets. The three development limits were 8.000, 7.236, and 8.219. They covered 12/12, 11/12, and 12/12 movers in the cadence pilot and 32/32, 31/32, and 30/32 in the earlier cohort. The runner and selection rule were committed as `9dba028`. The selected benchmark was committed as `cf69af6` before the labelled panels started. [Protocol](protocol.md) · [Development metrics](development.json)

## Fresh labelled validation

Each cell has 32 independent blocks. True matches and recurrence positives need at least 29 accepts. Each nonmatch and recurrence control allows at most 3 accepts.

| Shape stratum | Lattice match | Continuous match | Cross-support match | Quadrature nonmatch | Reversal nonmatch |
| --- | ---: | ---: | ---: | ---: | ---: |
| Axial | 32 | 28 | 19 | 0 | 0 |
| Diagonal | 32 | 31 | 30 | 0 | 0 |
| Two-dimensional | 32 | 30 | 31 | 1 | 0 |

Connected A–B–A–B recurrence passed 32/32 lattice positives and 6/32 continuous positives. The continuous magnitude, repeat-distance, and between-regime gates cleared in 6, 23, and 29 blocks, respectively. All eight negative-control groups recorded 0/32 accepts. The design changed motion and intensity together, so the validation cannot identify their individual contributions to the misses. The separate fresh 32-trajectory-per-mechanism coverage cohort was never opened. Its frozen count and 24/32-per-coordinate rules remain the next actual-mechanism gate after a labelled pass. [All validation distances, profiles, and decisions](labelled.json)

## Verification and reproduction

All 244 tests passed. Independent calculations reproduced the development quantiles, all labelled distances and decisions, and bispectrum profiles from sampled coordinates for one trajectory per labelled condition. The runner rejected the reference stage after the labelled failure.

The full local run is `.research/runs/connected-stress.6UtTc9uL/` in the main checkout. It contains all 944 sampled-coordinate NPZ shards, score and seed records, and the independently executed verification script. The SHA-256 of `outputs.sha256` is `5d4724483b1a5f4f30a4dc80e590fd107e1ec004dd7c0321e7e088d972df8061`. Use that manifest to verify the archive before resuming an interrupted run. The runner checks checkpoint metadata and coordinate-file presence on resume.

Reproduce from the research worktree with Python 3.12.13, NumPy 2.5.5, and one OpenBLAS thread.

```sh
uv sync --locked
archives=../strange-archetypes/.research/runs
out=$(mktemp -d "$archives/connected-stress-replay.XXXXXXXX")
OPENBLAS_NUM_THREADS=1 uv run --locked python -m archetypal_dynamics.spatial_stress \
  development --out "$out" --workers 8 \
  --pilot-archive "$archives/next-measurement-phase.up9rq95x/spatial/results" \
  --original-archive "$archives/spatial-mechanism-coverage-19c8b84.tar.gz"
OPENBLAS_NUM_THREADS=1 uv run --locked python -m archetypal_dynamics.spatial_stress \
  labelled --out "$out" --workers 8
OPENBLAS_NUM_THREADS=1 uv run --locked python -m unittest discover -s tests
```
