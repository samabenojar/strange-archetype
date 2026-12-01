# Reproduce 001L

Run from the repository root using Python 3.12 and the locked environment. A platform where NumPy's longdouble has more significand bits than float64 is required for the frozen precision gate. Use fresh output paths.

```sh
uv sync --locked
study=experiments/001l-oscillator-circle-rematch
export OPENBLAS_NUM_THREADS=1

uv run --locked python -m archetypal_dynamics.phase_rematch_confirmation \
  --config experiments/001j-phase-rematch/confirmation.json \
  --out /tmp/001j-replay
cmp experiments/001j-phase-rematch/confirmation-results/summary.json /tmp/001j-replay/summary.json
cmp experiments/001j-phase-rematch/confirmation-results/report.md /tmp/001j-replay/report.md

uv run --locked python -m archetypal_dynamics.decisive_rematch primary \
  --protocol "$study/protocol.md" --out /tmp/001l-primary
uv run --locked python -m archetypal_dynamics.decisive_rematch verify --out /tmp/001l-primary

uv run --locked python -m archetypal_dynamics.decisive_rematch_diagnostics \
  --protocol "$study/protocol.md" --primary /tmp/001l-primary --out /tmp/001l-diagnostics

uv run --locked python -m archetypal_dynamics.decisive_rematch verify --out "$study/results"
uv run --locked python -m unittest discover -s tests
```

The [protocol](protocol.md) fixes the seed, sample size, windows, margins and validity checks. The primary command validates the archived 001J calibration and generates the fresh natural calibration before starting the holdout. It saves the full-sample decision once. The diagnostic command verifies that decision and regenerates the same innovations before replaying the circle arms. To verify computational reproduction, compare the replay's primary JSON and NPZ arrays with the committed files. The 001J locally archived block scores and challenge inputs may be absent from a fresh checkout. The 001J command regenerates them using the pinned inputs.

## Data files

- [Primary summary](results/primary.json) records the decision, adjusted intervals, exact seed, innovation SHA-256 and numerical checks.
- [Block scores](results/block-scores.npz) contains one value per independent block for every saved window and metric. Keys use inclusive window bounds, the model or pairing, and the metric. The primary contrast is `769_1024_paired_alignment`. `block` contains the zero-based SeedSequence block coordinates.
- [Curves](results/curves.npz) contains step 0 through 1024 and the eligible-sample averages used in the diagnostic plot. [Challenge starts](results/challenge-starts.npz) contains candidate physical starts, revised modal starts and the common modal basis. The holdout innovations can be reconstructed exactly from the SeedSequence coordinates. The SHA-256 is over the generated float64 array's C-order bytes, with shape (1024, 16, 1024).
- [Validation summary](results/validation.json), [response probes](results/probe-responses.npz) and [natural runs](results/natural-validation.npz) contain calibration checks, probe grids and realised responses, and fresh natural-run inputs and scores.
- [Primary manifest](results/manifest.json) and [diagnostic manifest](diagnostics/manifest.json) record hashes. [Exploratory summary](diagnostics/diagnostics.json) and [paired sensitivity data](diagnostics/noise-sensitivity-blocks.npz) contain the post-primary replay. Exploratory intervals are nominal 95% intervals.
