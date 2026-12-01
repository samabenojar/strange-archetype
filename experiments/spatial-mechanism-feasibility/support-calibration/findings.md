# Support correction and connected recurrence

**Decision: advance to measurement-coverage testing.** The corrected detector passed all frozen labelled shape and connected recurrence gates. The actual mechanisms were not compared.

## Development

A separate set of known intensity fields fitted multiplicative lattice gains of **1.103 axial, 1.068 diagonal, and 1.034 two-dimensional** after subtracting the analytic uniform-lattice profile. The gains stayed within the prespecified bounds. Each profile uses 32 independent records, twice the earlier budget. The paired uncorrected detector uses exactly the same records.

| Detector | Match q95 | Weakest nonmatch q10 | Gap | Frozen threshold |
| --- | ---: | ---: | ---: | ---: |
| Corrected | 0.002335 | 0.003210 | 0.000875 | 0.002773 |
| Uncorrected | 0.002820 | 0.003075 | 0.000255 | 0.002947 |

Both development panels separated. The correction widened the development gap at the same budget. The fresh laws change the amplitudes and nuisance terms. Their analytic quadrature distances are 0.010000, 0.010368, and 0.005772, respectively. The fitted mapping and thresholds were committed as `03bad4d` before either validation panel. [Development data and frozen fit](development.json)

## Fresh shape holdout

Both detectors passed every shape stratum. The correction improved diagonal cross-support acceptance from 30 to 32 at this budget. The other counts were unchanged. Each group has 32 blocks. The minimum for true matches is 29 and the maximum for each phase nonmatch is 3.

| Stratum | Detector | Lattice match | Continuous match | Cross-support match | Quadrature nonmatch accepted | Reversal nonmatch accepted |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Axial | Corrected | 32 | 32 | 31 | 0 | 0 |
| Axial | Uncorrected | 32 | 32 | 31 | 0 | 0 |
| Diagonal | Corrected | 32 | 32 | 32 | 0 | 0 |
| Diagonal | Uncorrected | 32 | 32 | 30 | 0 | 0 |
| Two-dimensional | Corrected | 32 | 30 | 32 | 1 | 0 |
| Two-dimensional | Uncorrected | 32 | 30 | 32 | 1 | 0 |

The common larger budget was sufficient for the uncorrected detector to pass this holdout too. The paired result supports a limited benefit from the correction in this panel. It does not establish that the gain is necessary or valid for active lattice sites. The phase changes were on the continuous side of the cross-support nonmatch, as in the original panel. [Fresh holdout distances](holdout.json)

## Recurrence with connected trajectories

The unchanged A–B–A–B rule passed. A score requires four nonzero epochs, agreement of both repeated regimes within the frozen threshold, and separation of all four between-regime pairs above 0.004. The records carried positions and identity histories through the density switches.

| Label | Lattice passes | Continuous passes |
| --- | ---: | ---: |
| A–B–A–B positive | 32/32 | 31/32 |
| Stationary patterned shape | 0/32 | 0/32 |
| One-off departure | 0/32 | 0/32 |
| Fixed cloud | 0/32 | 0/32 |
| Rigidly drifting fixed cloud | 0/32 | 0/32 |

The one continuous miss cleared the magnitude and between-regime gates. Its repeat distance was 0.00281, above the frozen 0.002773 limit. Under the planted alternation, the continuous targeted coordinate averaged +0.00559, −0.00573, +0.00576, and −0.00569 in the first half of the four measured epochs. The second-half means were +0.00582, −0.00582, +0.00599, and −0.00583. The gate detects scheduled, externally forced phase changes after a 256-time-unit wash-in. It leaves spontaneous, irregular or unsynchronized recurrence unresolved. [Connected trajectory scores](recurrence.json)

## Scope of advancement

The next gate is coverage on independent actual-mechanism runs. The 92-point count rule and dependence must be checked across the full schedule of four 768-time-unit epochs. The sibling branch's longest reported count and dependence pilot covered 2,048 late time units and found higher mover lag-one dependence than the earlier labelled local-motion benchmark. Its separate disappearance assay failed endpoint identity. The two assays use different recurrence definitions. Neither establishes that a correction learned on product-weight lattice occupancy carries over to native active sites. Any full comparison requires a separate freeze and a definition of timing and recurrence appropriate to the mechanisms. [Sibling spacing pilot](../../../../strange-archetypes-independent-excitable-lattice/experiments/independent-excitable-lattice/recurrence-validation-results.md)

## Validation and reproduction

All 237 repository tests passed. Independent calculations reproduced the fitted gains, development thresholds, shape acceptances, and recurrence decisions. A seeded check also reproduced unchanged stationary trajectories for both supports from the preceding version. The [protocol](protocol.md) and [configuration](config.json) were committed as `7cc7153`. Both validation files identify the frozen development artifact by SHA-256.

Run from the research worktree root. Use a fresh output directory. The recorded run used Python 3.12.13, NumPy 2.5.5 and one OpenBLAS thread.

```sh
uv sync --locked
study=experiments/spatial-mechanism-feasibility/support-calibration
trial=$(mktemp -d /tmp/spatial-support-calibration.XXXXXXXX)
OPENBLAS_NUM_THREADS=1 uv run --locked python -m archetypal_dynamics.spatial_support_calibration \
  --stage development --config "$study/config.json" --out "$trial/development.json"
for stage in holdout recurrence; do
  OPENBLAS_NUM_THREADS=1 uv run --locked python -m archetypal_dynamics.spatial_support_calibration \
    --stage "$stage" --config "$study/config.json" --freeze "$trial/development.json" \
    --out "$trial/$stage.json"
done
OPENBLAS_NUM_THREADS=1 uv run --locked python -m unittest discover -s tests
```
