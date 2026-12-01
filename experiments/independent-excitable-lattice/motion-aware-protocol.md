# Motion-aware disappearance and return detector

This study follows the [failed motion-transfer holdout](motion-transfer-results.md).
It checks whether measuring Fourier power and complex closure before temporal
averaging avoids the two observed cancellation mechanisms. The candidate is
specified here before generating development trajectories. The frozen baseline
is evaluated on the same fresh draws. The earlier benchmark motivates the
choice of estimators. Its holdout supplies no scores for calibration or
selection and contributes no runs to the confirmation panel.

## Observations and estimators

Reuse the [motion-transfer protocol](motion-transfer-protocol.md) and its
23 labelled cases across axial, diagonal and two-dimensional plants,
renewal and partial renderers, and lattice and mover supports. Retain 92
points per observation and the 48 × 48 torus. Use the same windows
`[0,192)`, `[192,256)` and `[256,448)`. Retain the original endpoint
presence floor and the frozen bank of frequencies, square symmetry
permutations and maximum complex distance. The three short-wavelength
cases remain diagnostic because their generating modes lie outside the bank.

The gap statistic averages the original within-frame distinct-point power
over 64 frames. At each frequency it uses `(|S_k|² - n)/(n(n-1))`, where
`S_k` sums point Fourier vectors and `n` is the point count. Thus shifting
a cloud independently at each frame leaves its score invariant. Lattice
conditioning can bias the estimate and dependence affects its precision.

The endpoint statistic computes a **complex** closure product on each
frame before averaging over the 192 frames. In each triad `a, b, a+b`
its numerator is `S_a S_b conjugate(S_(a+b)) - |S_a|² - |S_b|² -
|S_(a+b)|² + 2n`. Divide by `n(n-1)(n-2)`. This is the ordered product
over distinct points. The translation phases cancel per frame. Its
imaginary component retains sensitivity to intrinsic harmonic or mixing
phase differences. Compare the two averaged complex profiles through the
existing endpoint distance. Translation itself and symmetry-related copies
remain equivalent. Genuine shape replacements are still negatives,
including the 90° and 180° relative-phase and geometry controls.

One candidate is eligible for confirmation. The Fourier bank and estimators
stay fixed regardless of development performance. The shorter prefixes
are precision diagnostics. They supply no alternative window lengths.

## Development and eligibility

Draw 24 trajectories per case × geometry × renderer × support cell
(6,624 total) using root seed `2026120201`. Use the inherited order of
cells and SeedSequence children for each cell and trajectory, then separate
children for plant and observation. Use both methods on the same draws.
Record component scores and compare the methods by cell. There are no
exclusions or substitutions.

For each support and metric, place a ceiling at the midpoint between
the largest within-cell 95th percentile in the low-score class and the
smallest within-cell 10th percentile in the high-score class. Use linear
sample quantiles. For gap power the low class is genuine gaps and the high
class is persistence. For endpoint distance the low class is same-template
returns and the high class is replacements. Use primary cells only. Report
the limiting cells and the signed separation margins. Also compute those
margins from the first 16 and 32 gap frames and from the first 48 and 96
frames of each endpoint for a descriptive precision comparison across the
same runs. These prefixes supply no extra independent observations.

Advance only if both full-window margins are strictly positive on each
support and at least 22/24 calls are correct in every required primary cell
for the same components and combined rule as the inherited benchmark.
Presence is shared by both detectors. Keep the development results if
eligibility fails and leave the candidate unvalidated.

## Independent confirmation

Commit the qualifying thresholds, development score digest, protocol and
code hashes before generating any confirmation trajectory. Use a fresh
root seed `2026120202` with 32 independent draws in each cell, for 8,832
trajectories. Compare the baseline and candidate on the same points.
Apply the inherited pass, fail and inconclusive rules to each method. For
a finite-panel pass require at least 29/32 correct in each required primary
cell × metric. For failure require a complete panel and at least one
violation at the prespecified exact lower-tail Bonferroni level
0.05/624. Inconclusive covers complete panels with empirical misses and
no confirmed violation, or incomplete runs. Score absence, identity and
combined return separately and report run-level pointwise 95% Wilson
intervals. Direction and paired disagreement counts are descriptive.
The confirmation covers new random trajectories from the specified
synthetic distributions and same support model. It supplies no mechanism
comparison, unknown-gap-timing result, or shorter-budget qualification.

## Execution

Run from the repository root with the locked environment. Use a fresh output
path for each stage.

```sh
study=experiments/independent-excitable-lattice
run=$(mktemp -d /tmp/lattice-motion-aware.XXXXXXXX)
export OPENBLAS_NUM_THREADS=1
uv run --locked python -m archetypal_dynamics.lattice_motion_aware_study develop \
  --out "$run/development"
uv run --locked python -m archetypal_dynamics.lattice_motion_aware_study freeze \
  --development "$run/development" --out "$run/freeze.json"
uv run --locked python -m archetypal_dynamics.lattice_motion_aware_study confirm \
  --development "$run/development" --freeze "$study/motion-aware-freeze.json" \
  --out "$run/confirmation"
```

For direct confirmation replay, use the archived development directory with
the committed freeze.
