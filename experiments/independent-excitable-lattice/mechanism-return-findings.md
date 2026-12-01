# Frozen return rule on excitable sites and adaptive movers

The frozen detector called 12 of 12 excitable-lattice records and 0 of 12
adaptive-mover records on the 48 × 48 torus. Each of the four independent
blocks had three lattice calls and zero mover calls across the uniform,
compact, and dispersed starts. The observed difference was 100 percentage
points in every block. The result distinguishes the mechanisms' outputs
on this schedule. Interpretation is limited by what the gap statistic
measures.
[Protocol](mechanism-return-protocol.md) · [Synthetic freeze](gap-absence-results/freeze.json)

| Mechanism | Native points per frame | Both endpoints present | Gap below frozen ceiling | Endpoint shape match | All gates pass |
| --- | ---: | ---: | ---: | ---: | ---: |
| Excitable lattice | 133–344 | 12/12 | 12/12 | 12/12 | 12/12 |
| Adaptive movers | 461 | 12/12 | 0/12 | 5/12 | 0/12 |

All 24 records met the 92-point budget in all 448 frames. The frozen
lagged gap-power ceiling was 0.006504. Lattice gap scores ranged from
−0.000965 to 0.003001, while mover gap scores ranged from 0.03605 to
0.20913. All movers failed the gap gate regardless of their shape decision.

## What the calls mean

Average within-frame gap power exceeded the gap ceiling numerically in
all 12 lattice records, ranging from 0.02099 to 0.04310. It also exceeded
the endpoint-presence floor of 0.02575 in 10 records. The measured lattice
modes therefore retained within-frame power on average while losing
coherence across gap frames. The observations do not establish literal
disappearance and reappearance.

Both the static replays and uniform redraws yielded zero calls on either
support. The uniform redraws failed endpoint presence. On movers, drawing
the observed 92 uniform points directly has the same distribution as
redrawing all 461 and keeping the fixed-priority subset. In the rigid
transport control, the same snapshot was translated throughout the gap and
then shown at its original position. The detector called all 15 controls
whose snapshots cleared endpoint presence (6 lattice and 9 mover).
Translation preserved their within-frame Fourier power. This control
isolates a route to a call through loss of spatial phase coherence while
the pattern remains intact.

In the stationary labelled holdout, the detector missed five of 384
known true returns. Every miss came from endpoint shape identity, even
though both power gates passed. That is a detector sensitivity limitation
under the tested synthetic conditions. Natural trajectories lack those
independent labels, so the five misses cannot be used to adjust these call
rates.

The comparison covers nominal dynamics on the small torus at the fixed
128T cadence. The proposed larger torus, disk, independent-dynamics
ablations, and cross-mechanism equivalence claim remain pending.
[Cell and block summary](mechanism-return-results/summary.json) ·
[Per-population scores and counts](mechanism-return-results/populations.json.gz) ·
[Run manifest](mechanism-return-results/manifest.json)

## Reproduction

Run from the research worktree root. The recorded run used GCC 15.2.0,
Python 3.12.13, NumPy 2.5.5, and one OpenBLAS thread.

```sh
run=$(mktemp -d /tmp/lattice-return-replay.XXXXXXXX)
c++ -std=c++20 -O3 -Wall -Wextra -Wpedantic archetypal_dynamics/lattice_pilot.cpp \
  -o "$run/lattice-pilot"
OPENBLAS_NUM_THREADS=1 uv run --locked python -m archetypal_dynamics.lattice_mechanism_return \
  --simulator "$run/lattice-pilot" --out "$run/scored"
```

The scorer verifies every source hash listed in the synthetic freeze.
The manifest records the protocol, simulator and comparison source hashes.
The archive contains every scheduled native count and each population's
scores for the native path and the three observation controls.
