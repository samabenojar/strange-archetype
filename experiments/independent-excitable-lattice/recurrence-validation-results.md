# Spacing, pattern return, and matched reliability

The [new frozen candidate](recurrence-validation-frozen.json) failed the fresh holdout.
Wider spacing improved information per recorded mover frame. It did not yield a
reliable shape or return assay across supports at the tested budget. The study followed
the [new protocol](recurrence-validation-protocol.md).

## Observation spacing

The extended primary pilot replayed 12 runs per mechanism from all three start
families. It analysed unit-time frames from 128 through 2175. All analysed lattice
frames had at least 136 active sites. Movers contributed 461 native points per frame.
The analysis used 92 points selected by identity priority.

| Observation spacing (T) | Movers, effective frames per 16 observations | Movers, effective frames in the same 2048T interval | Lattice, effective frames per 16 observations |
| ---: | ---: | ---: | ---: |
| 1 | 1.18 | 18.18 | 13.13 |
| 4 | 1.49 | 18.18 | 15.79 |
| 16 | 2.83 | 17.86 | 15.81 |
| 32 | 4.73 | 17.30 | 16.00 |
| 64 | 8.12 | 15.83 | 16.00 |
| 128 | 12.29 | 12.29 | 16.00 |

Estimates are medians over runs and bispectrum coordinates. The extended pilot revisits
the same trajectories as the short one. The longer record revealed more serial dependence
than the original 640T run. At unit spacing the measured mover lag-one correlation
was 0.978 and at 128T it was 0.137, with a 90th percentile of 0.353. Spacing
improved information per saved frame by spanning more physical time. Subsampling a fixed
interval reduced estimated total information at the widest spacings. The selected
256 observations at 128T span 32,640T from first to last. The actual-mechanism pilot
covered a much shorter time. [Extended pilot data](recurrence-validation-results/pilot-spacing-long.json.gz)

## Fresh holdout

The number of missed development cells fell from 46 to 36, 27 and 21 at 16T,
32T, 64T and 128T, respectively. No cadence met the development decision rule.
The smallest number of missed cells selected 128T for the diagnostic holdout.
The three spatial-distance thresholds, and the return and departure limits for each
support, were frozen before the fresh holdout. Across the six pattern × renderer cells,
accepted comparisons ranged as follows. Each entry is out of 32. The required minimum
for true matches was 29. The allowed maximum for nonmatches was 3.

| Shape comparison | True matches accepted | 90° nonmatches accepted | 180° nonmatches accepted |
| --- | ---: | ---: | ---: |
| Lattice–lattice | 31–32 | 0–2 | 0 |
| Movers–movers | 30–32 | 0–5 | 0 |
| Lattice–movers | 25–31 | 0–12 | 0 |

For cross-support nonmatches, a block counts as accepted if the detector accepts
the phase change on either support. With partial turnover and motion, the
cross-support detector accepted 25/32 true axial matches and 27/32 true diagonal
matches. It accepted 12/32 two-dimensional 90° nonmatches. The partial-motion
mover surrogate had median lag-one correlation 0.142, compared with
0.331 for the renewal surrogate. The partial-motion lattice and mover marginal
renderers differ. These results do not identify which aspect of support,
sampling law or persistence caused the match-distance inflation.
[Development selection](recurrence-validation-results/selection.json)

| Planted path | Lattice returns accepted | Mover returns accepted |
| --- | ---: | ---: |
| Shape changes then returns (ABA) | 20–30 | 8–27 |
| Shape disappears then returns (A0A) | 18–30 | 11–27 |
| Shape persists (AAA) | 1–4 | 1–9 |
| One-way change (ABB) | 0 | 0–3 |
| Changes without returning (ABC) | 0 | 0 |
| Uniform throughout (000) | 0 | 0 |

The departure-and-return rule rejected one-way changes, replacement by a distinct
shape, and uniform fields at the required rates. It sometimes confused persistence
with return and frequently missed planted returns. This is a labelled test of
sampled morphology on the small torus, with physical motion and turnover modelled
by surrogates. It supplies no valid configuration for a full mechanism comparison.
[Holdout counts by cell](recurrence-validation-results/holdout-summary.json)
[Raw holdout scores](recurrence-validation-results/holdout.json.gz)

## Reproduction

From the repository root, use the locked Python environment and a C++20 compiler.
The original run used GCC 15.2.0, Python 3.12.13 and NumPy 2.5.5. Use fresh output
paths for each command.

```sh
c++ -std=c++20 -O3 -Wall -Wextra -Wpedantic archetypal_dynamics/lattice_pilot.cpp -o /tmp/lattice-pilot-spacing
uv run python -m archetypal_dynamics.lattice_spacing \
  --pilot experiments/independent-excitable-lattice/feasibility-results/pilot.json \
  --simulator /tmp/lattice-pilot-spacing --out /tmp/lattice-spacing-long.json
uv run python -m archetypal_dynamics.lattice_recurrence development \
  --pilot /tmp/lattice-spacing-long.json --out /tmp/lattice-spacing-development
uv run python -m archetypal_dynamics.lattice_recurrence holdout \
  --pilot /tmp/lattice-spacing-long.json \
  --freeze experiments/independent-excitable-lattice/recurrence-validation-frozen.json \
  --out /tmp/lattice-spacing-holdout.json
```

Repeat the first Python command with `--stop 640` and a fresh output path for
the short-pilot diagnostic.
