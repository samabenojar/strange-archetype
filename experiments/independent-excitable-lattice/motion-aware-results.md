# Motion-aware detector development results

**The candidate did not qualify for independent confirmation.** Development
removed the observed false absences from fast persistence, but endpoint
identity still missed four required mover cells. The confirmation seed
remains unopened.

The [earlier motion-transfer benchmark](motion-transfer-results.md) found
two forms of cancellation in the frozen detector. Motion suppressed
cross-frame Fourier power during persistent structure, and temporal
averaging before closure erased endpoint identity contrasts. The
motion-aware candidate computes distinct-point power and complex closure
within each frame, then averages the resulting quantities. It retains the
48 × 48 torus, 92 points per sample, 64-frame gap, 192-frame endpoints,
frequency bank and original endpoint-presence floor.

The [protocol](motion-aware-protocol.md) was committed at `3975a55` before
development. The development and confirmation roots are distinct from one
another and from all prior holdouts. The comparison is paired within the
new panels because both methods score the same observed points. The earlier
holdout identified the failure mechanism and supplied no calibration rows.

## Paired development results

All 6,624 development trajectories completed. The motion-aware gap statistic
called all 3,456 primary genuine gaps absent and all 2,304 primary persistent
trajectories present. The joint rule accepted 1,429/1,440 primary genuine
returns, compared with 1,423/1,440 for the frozen baseline on the same
draws. Both methods passed endpoint presence throughout the primary panel.

Values below are affirmative calls out of 288 per case, with pointwise
95% Wilson intervals in percent. Both methods detected all genuine gaps
in the replacement cases. Observed false absence and false identity calls
on these selected controls also passed the combined return rule. The
candidate thresholds are fitted on this panel, so the rates describe
development performance. [All cases, cells, and paired call differences](motion-aware-results/comparison.json)

| Control | False call | Frozen baseline | Motion-aware candidate |
| --- | --- | ---: | ---: |
| Fast translating persistence | Absence | 106 [31.4–42.5] | 0 [0.0–1.3] |
| Fast phase-drifting persistence | Absence | 260 [86.3–93.2] | 0 [0.0–1.3] |
| Stationary 90° replacement | Identity | 0 [0.0–1.3] | 9 [1.7–5.8] |
| Moderate translating 90° replacement | Identity | 166 [51.9–63.2] | 3 [0.4–3.0] |
| Fast translating 90° replacement | Identity | 213 [68.6–78.7] | 4 [0.5–3.5] |
| Moderate translating geometry replacement | Identity | 116 [34.8–46.0] | 0 [0.0–1.3] |

The candidate missed 8 of 624 required cell × metric checks, compared with
112 for the baseline. The eight misses arose in four cells, each missing
both identity and combined return. All four were two-dimensional 90°
replacements on mover support. Stationary renewal had 19/24 correct
rejections. Stationary partial, slow renewal and fast renewal each had
21/24. The prespecified minimum was 22/24. Identity rejected 285/288
stationary 180° replacements and all 288 stationary geometry replacements.

## Precision and calibration

![Development separation versus frames per window](motion-aware-results/development-precision.png)

The minimum within-cell high-score 10th percentile minus the maximum
within-cell low-score 95th percentile is shown below. Shorter prefixes use
the same trajectories. Values are in units of 10⁻³.

| Statistic and support | Short prefix | Middle prefix | Full window | Full-window midpoint |
| --- | ---: | ---: | ---: | ---: |
| Gap power, lattice (16, 32, 64) | +20.412 | +33.988 | +42.131 | 25.653 |
| Gap power, movers (16, 32, 64) | +14.780 | +27.960 | +33.936 | 27.653 |
| Closure distance, lattice (48, 96, 192) | −1.889 | −0.033 | +0.550 | 1.953 |
| Closure distance, movers (48, 96, 192) | −3.530 | −1.031 | −0.129 | 2.440 |

At 192 frames the 95th-percentile distance for stationary diagonal matches
in the limiting renewal mover cell was 0.002505. The 10th-percentile
distance for stationary two-dimensional 90° replacements was 0.002376 in
the limiting renewal mover cell. No common mover ceiling can separate
these two development quantiles. Within-frame closure retains phase
contrast under motion, but finite point sampling and
renderer dependence leave too little separation across geometries at
this observation budget. The shorter windows did not resolve that
overlap. The diagnostic margins characterize precision under the tested
renderers. They give no validation at shorter budgets.

The three short-wavelength diagnostics remain outside the detector's
frequency bank. Both methods called all 288 shorter-wave persistent
patterns absent and rejected all shorter-wavelength replacements in the
combined rule because their late endpoints failed presence. A separate
analytical sensitivity check also shows a limitation inside the bank.
Halving all amplitudes reduces ideal within-frame gap power to
0.01488–0.01883, below both development gap cutoffs. This is a population
calculation. No new weak-signal trajectories were evaluated, and the gap
result applies to full-amplitude persistence under the specified plant
and renderer distributions. Nonrigid drift was tested on persistent
controls. The test supplies no result on true gaps with uncertain timing.

## Decision and next experiment

The candidate failed both eligibility checks for endpoint identity on
mover support. The freeze command rejected the development record and
produced no candidate freeze. The candidate remains unvalidated and
the independent confirmation was not run. The paired development
results support retaining within-frame gap power for further study, with
a weaker-persistence control when calibrating its ceiling. The next
development experiment should evaluate a more precise
translation-invariant closure estimate, for example by combining points
over short windows after phase registration. It should retain the
192-frame physical endpoint windows and the stationary and moving
two-dimensional replacements on mover support. Freeze any qualifying
assay before drawing an independent holdout. A mechanism comparison
remains premature.

## Reproduction and checks

Run the development command from the [protocol](motion-aware-protocol.md).
To regenerate the comparison and figure from the archived development,
run the following from the repository root with the locked environment.

```sh
study=experiments/independent-excitable-lattice
run=$(mktemp -d /tmp/lattice-motion-aware-report.XXXXXXXX)
uv run --locked python -m archetypal_dynamics.lattice_motion_aware_report \
  --development "$study/motion-aware-results/development" \
  --comparison "$run/comparison.json" --plot "$run/development-precision.png"
uv run --locked python -m unittest discover -s tests
```

Run with Python 3.12.13, NumPy 2.5.5 and one OpenBLAS thread to reproduce
the recorded scores. The full suite passed 247 tests. The original gate
function reproduced all 6,624 saved baseline calls. One replay from each
of the 276 cells reproduced its original scores exactly. The complete
development summary regenerated from the archived runs. The frozen
detector, prior benchmark and old holdout files match the parent branch.
The [raw score archive](motion-aware-results/development/runs.jsonl.gz)
has SHA-256
`22bea8345e3ffadf877b61d016f208c50aa777f22b0eac6a0e27252a19c58d11`.
Its [metadata](motion-aware-results/development/metadata.json) and
[calibration summary](motion-aware-results/development/summary.json)
identify the code, seeds, limiting cells and missed checks.

### Standards review

The review found no repository standards violations. It identified repeated
window configuration, a batch-size divisibility assumption, unclear
low-score class naming, and the behavior on interruption. The fixed
allocation satisfies the batch-size assumption. Interrupted runs preserve
completed gzip batches and can lack a final summary.

### Spec review

The review verified the full observation windows, distinct-point complex
closure, inherited baseline, quantile calibration and seed separation.
It identified the missing explicit summary when a run is interrupted
and the need to compare regenerated and committed freezes on a qualifying
replay. The complete development run produced a final summary and failed
eligibility, so there is no freeze to replay here.
