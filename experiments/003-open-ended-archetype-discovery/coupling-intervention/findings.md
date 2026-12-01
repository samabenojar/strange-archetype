# Coupling intervention findings

Removing local coupling eliminated recognition of the confirmed nearest-neighbor clustering signature in this experiment, including when mean activity was matched. This supports a contribution of coupling under the specified intervention. It does not establish recurrence of a particular shape or identify a minimal mechanism.

The independent calibration cohort gave pooled mean activity 0.102579 and fixed the uncoupled matched drive at 0.266767 before evaluation. All 192 evaluation runs completed. Recognition used the unchanged Experiment 003 conditional null and candidate.

| Start family | Full recognition | Original-drive uncoupled | Activity-matched uncoupled | Full mean activity | Matched mean activity | Full minus matched activity, 97.5% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bernoulli | 32/32 | 0/32 | 0/32 | 0.102472 | 0.102522 | −0.000050 [−0.000203, 0.000096] |
| Fixed count | 32/32 | 0/32 | 0/32 | 0.102307 | 0.102585 | −0.000277 [−0.000462, −0.000086] |

Both intervals fit inside the prespecified ±0.005 tolerance. Intervals use a 20,000-resample independent-run percentile bootstrap and a Bonferroni adjustment across the two families; their coverage is approximate. The conservative simultaneous exact lower bound on the recognition-rate advantage over the matched control is 0.722 in each family, exceeding the 0.10 requirement. The original-drive controls averaged 0.01786 and 0.01785 active in the two families, so their contrast alone would not isolate activity differences. Recognition is a run-level conditional-null call, and the result concerns this observable, the fixed rates and the 48 × 48 torus.

The [frozen protocol](protocol.md), [calibration](results/calibration.json), [freeze](results/freeze.json), and [evaluation](results/evaluation.json) contain seeds, run-level scores, activity and hashes of packed fields. The raw fields were generated for scoring but are not archived; rerunning with the recorded seeds reconstructs them with a matching simulator environment. The calibration freeze records source and binary hashes and binds the calibration before evaluation.

To reproduce from the repository root, use a fresh output path and run the stages in order:

```sh
UV_CACHE_DIR=/tmp/uv-cache uv run --locked python -m archetypal_dynamics.lattice_coupling_intervention calibrate --out /tmp/003-coupling-replay --workers 4
UV_CACHE_DIR=/tmp/uv-cache uv run --locked python -m archetypal_dynamics.lattice_coupling_intervention evaluate --out /tmp/003-coupling-replay --workers 4
```

The previous motion-transfer and motion-aware work remains unresolved. Reopening it requires an independently labelled assay that separates weak moving structure from a true uniform gap and separately distinguishes returning shapes from replacements. A test of recurrence of a specific lattice shape requires its own measurements and validation; nearest-neighbor clustering does not identify one.
