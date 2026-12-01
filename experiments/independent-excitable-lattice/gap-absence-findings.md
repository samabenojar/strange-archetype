# 64-frame gap absence with 192-frame endpoints

The lagged cross-frame power rule passed the fresh synthetic holdout in every
pattern, renderer, and support cell. It accepted 29–32 of 32 true returns per
cell and zero of 2,304 negative path evaluations across the same blocks.
This validates the frozen rule for the stationary planted fields and leaves
the proposed mechanism comparison pending.
[Protocol](gap-absence-protocol.md) · [Freeze](gap-absence-results/freeze.json)

## Paired development and holdout

The development replay matched 10,752 measurements from the isolated
192-frame pilot to within 10⁻¹⁴. The alternative uses the same 64-observation
gap and the same absence ceiling. It removed all seven development gap
misses, including the three in the diagonal renewal mover cell. This was
the only design to clear development. Its definition and thresholds were
frozen before drawing the holdout.

All true-return blocks in both stages passed endpoint presence. No A0A block
failed both shape and power. Counts below sum across the 12 cells, with
32 trials per cell. The joint misses column counts failures of the combined
rule.

| Panel and rule | Shape only | Power only | Both | Joint misses | Worst true-return cell | Most false accepts in a cell |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Development, within-frame | 6 | 7 | 0 | 13 | 26/32 | 2/32 |
| Development, cross-frame | 6 | 0 | 0 | 6 | 29/32 | 0/32 |
| Holdout, within-frame | 5 | 8 | 0 | 13 | 28/32 | 4/32 |
| Holdout, cross-frame | 5 | 0 | 0 | 5 | 29/32 | 0/32 |

In the fresh diagonal renewal mover cell, the baseline missed shape once
and gap absence on three other trials, accepting 28/32. The frozen rule
recovered the three power misses and accepted 31/32. It also rejected all
32 half-amplitude controls in the partial diagonal lattice cell, where the
baseline accepted 4/32. The frozen rule's lowest true-return count was
29/32 in the partial axial mover cell, where all three misses were shape
misses. The endpoint assay alone rejected all phase replacements in
development and met its false-accept limit in every holdout cell.

The lagged estimate measures coherent power across the scheduled gap.
Structure moving or changing phase within the gap could cancel in this
estimate. The plant uses fixed origins within each trace. Application to
mechanism trajectories requires evidence that the physical timing and
pattern motion fit these measurement assumptions.
[All path and cell counts](gap-absence-results/decision.json) · [Raw development scores](gap-absence-results/development.json.gz) · [Raw holdout scores](gap-absence-results/holdout.json.gz)

## Reproduction

Run from the research worktree root with the locked environment and a fresh
output directory. The recorded runs used Python 3.12.13, NumPy 2.5.5, and one
OpenBLAS thread.

```sh
run=$(mktemp -d /tmp/lattice-gap-replay.XXXXXXXX)
export OPENBLAS_NUM_THREADS=1
uv run --locked python -m archetypal_dynamics.lattice_gap_absence development \
  --out "$run/development.json"
uv run --locked python -m archetypal_dynamics.lattice_gap_absence freeze \
  --development "$run/development.json" --out "$run/freeze.json"
uv run --locked python -m archetypal_dynamics.lattice_gap_absence holdout \
  --development "$run/development.json" --freeze "$run/freeze.json" \
  --out "$run/holdout.json"
```

For a direct holdout replay, decompress the archived development JSON and
supply it with the archived freeze to the holdout command.
