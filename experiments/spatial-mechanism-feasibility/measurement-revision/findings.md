# Spacing, finite windows, and recurring spatial organization

**Decision: revise measurement before comparing the mechanisms.** The development match and nonmatch tails overlapped. The threshold was frozen for diagnostic holdout, as specified. Only labelled synthetic trajectories were generated in this study.

## Observation spacing and finite windows

The phase-sensitive coordinate for the two-dimensional field had a continuous oracle value of 0.005616. The independent stationary reference was 0.005665 on continuous support (Monte Carlo SE 0.000175) and 0.004165 with lattice product-weight sampling (SE 0.000153). This is a support-dependent difference for the same intensity law, even without serial dependence. The reference for each bias estimate below is the corresponding support's own stationary reference.

For continuous local motion, the same-law distance is zero at population level. The sample distance is the maximum absolute difference between three noisy coordinate estimates. The table reports the 95th percentile of distances between independent record pairs. Perturbed-start bias is the mean signed departure of the targeted coordinate after starting under the reversed law.

| Observation spacing | Same-law q95, 32 frames | Same-law q95, 256 time units | Perturbed-start bias, 32 frames | Perturbed-start bias, 256 time units |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0.02950 | 0.02181 | −0.01027 | −0.00324 |
| 4 | 0.02275 | 0.02171 | −0.00636 | −0.00333 |
| 8 | 0.02161 | 0.02161 | −0.00344 | −0.00344 |
| 16 | 0.01427 | 0.02149 | −0.00164 | −0.00358 |

Spreading a fixed 32-frame budget over more time reduced same-law distance and gave the perturbed field more time to relax. Thinning observations within the same 256-time-unit interval produced little change. The short-window bias after a perturbed start is distinct from the positive distance between noisy stationary profiles.

Local movement and turnover had different effects on dependence. For the stationary field, the table gives the mean fraction of locations changed per unit time, median lag-one correlation of the targeted coordinate, and same-law q95 at unit spacing over 256 time units.

| Support | Update | Fraction moved | Lag-one correlation | Same-law q95 |
| --- | --- | ---: | ---: | ---: |
| Lattice | Local hopping | 0.923 | 0.961 | 0.00741 |
| Lattice | Global turnover | 0.149 | 0.798 | 0.00536 |
| Lattice | Combined | 0.935 | 0.769 | 0.00444 |
| Continuous | Local motion | 0.980 | 0.969 | 0.02181 |
| Continuous | Global turnover | 0.156 | 0.811 | 0.00659 |
| Continuous | Combined | 0.983 | 0.785 | 0.00660 |

Most points moved under local motion, yet the profile remained highly correlated. Much less frequent long-range turnover changed the profile faster. The full diagnostics include both initializations, all budgets and standard errors. The labelled generators represent local hopping, local diffusion and global replacement. Their transition rules omit the candidate mechanisms' interactions and directional memory. [Diagnostic results](diagnostics.json)

## Development threshold

The revised detector averages 16 independently started 64-frame records at spacing 8. The development match q95 was 0.003405. The smallest nonmatch q10 was 0.002272, from the two-dimensional quadrature group. Their overlap failed the prespecified development gate. The match q95 was committed as the diagnostic threshold before generating fresh shape and recurrence labels. [Development distances and threshold](development.json)

## Fresh labelled holdout

The revised detector improved true-match acceptance in every pairing. It passed only the diagonal stratum. Each entry is an acceptance count out of 32. The prespecified gate requires at least 29 in each match column and at most 3 in each nonmatch column.

| Stratum | Detector | Lattice match | Continuous match | Cross-support match | Quadrature nonmatch accepted | Reversal nonmatch accepted |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Axial | Original | 23 | 4 | 9 | 1 | 0 |
| Axial | Revised | 32 | 28 | 27 | 0 | 0 |
| Diagonal | Original | 18 | 8 | 6 | 6 | 0 |
| Diagonal | Revised | 32 | 31 | 32 | 0 | 0 |
| Two-dimensional | Original | 17 | 3 | 10 | 8 | 0 |
| Two-dimensional | Revised | 32 | 30 | 30 | 7 | 0 |

The revised estimate combines wider sampling, a longer elapsed window, and independent records. The original-versus-revised comparison measures their combined effect. The spacing diagnostics above isolate the fixed-frame and fixed-duration trade-off. The two-dimensional quadrature result shows that increased sampling alone in this design did not resolve the weakest phase contrast across supports. [Full holdout distances](holdout.json)

## Recurrence versus ordinary persistence

The frozen rule requires four ordered epochs in an A–B–A–B sequence. Every epoch must have maximum coordinate magnitude ≥0.003. Both same-regime repetitions must agree within the frozen threshold, 0.003405, and all four between-regime distances must exceed 0.004. This is a finite claim about scheduled alternation at the three calibrated Fourier coordinates. It does not cover other temporal patterns.

| Label | Lattice passes | Continuous passes |
| --- | ---: | ---: |
| A–B–A–B positives | 32/32 | 28/32 |
| Stationary patterned shape with stochastic updates | 0/32 | 0/32 |
| One-off departure | 0/32 | 0/32 |
| Fixed cloud | 0/32 | 0/32 |
| Rigidly drifting fixed cloud | 0/32 | 0/32 |

The rule rejected all negative examples. Continuous positives fell one short of the 29/32 requirement. In all four missed positives, the repeated profiles were farther apart than allowed. The magnitude and between-regime separation checks passed in those four cases. The labelled epochs were initialized independently under their assigned laws. Their detection cannot establish sensitivity to naturally transitioning or unsynchronized regimes. [Full recurrence scores](recurrence.json)

## Decision and reproduction

Keep the current detector and recurrence rule at development status. Measure and address support-dependent attenuation on new development data and test the resulting assay against fresh labels before any candidate comparison. A successful future recurrence assay also needs challenges with transitions within trajectories and a prespecified treatment of timing differences between independent runs. The actual-world comparison remains unrun.

The [protocol](protocol.md) and [configuration](config.json) were committed as `0c474d8` before development. The diagnostic threshold was committed as `81b86a0` before either fresh validation panel. All four artifacts contain the configuration digest, and both validation artifacts contain the development artifact's digest. Recalculation reproduced the development threshold, every holdout acceptance count, and every recurrence decision. All 235 repository tests passed, including the four focused checks for this study.

Run from the research worktree root with the locked Python 3.12 environment. The recorded runs used Python 3.12.13 and NumPy 2.5.5 with one OpenBLAS thread.

```sh
uv sync --locked
study=experiments/spatial-mechanism-feasibility/measurement-revision
trial=$(mktemp -d /tmp/spatial-measurement-revision.XXXXXXXX)
for stage in diagnostics development; do
  OPENBLAS_NUM_THREADS=1 uv run --locked python -m archetypal_dynamics.spatial_measurement_revision \
    --stage "$stage" --config "$study/config.json" --out "$trial/$stage.json"
done
for stage in holdout recurrence; do
  OPENBLAS_NUM_THREADS=1 uv run --locked python -m archetypal_dynamics.spatial_measurement_revision \
    --stage "$stage" --config "$study/config.json" --freeze "$trial/development.json" \
    --out "$trial/$stage.json"
done
OPENBLAS_NUM_THREADS=1 uv run --locked python -m unittest discover -s tests
```
