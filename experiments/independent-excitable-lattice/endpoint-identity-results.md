# Endpoint identity holdout results

The complex Fourier assay passed the development gate on both supports. On
the fresh holdout it rejected 767 of 768 replacements. It missed the
same-shape return target in one mover cell. The combined disappearance and
return rule missed the target in three mover cells. Both holdout gates failed,
and the proposed mechanism comparison remains pending.
[Protocol](endpoint-identity-protocol.md) · [Freeze](endpoint-identity-frozen.json)

## Development

| Support | Pooled same-shape q95 | Smallest replacement q10 | Gap | Frozen ceiling |
| --- | ---: | ---: | ---: | ---: |
| Lattice | 0.001528 | 0.002286 | 0.000758 | 0.001907 |
| Movers | 0.002036 | 0.002279 | 0.000243 | 0.002158 |

[Per-block development scores](endpoint-identity-results/development.json.gz)

## Holdout

The table shows the three cells that missed the combined A0A target. Counts
are out of 32. The combined column counts trials that passed both gates on
the same block.

| Renderer and pattern on mover support | Endpoint | Power | Combined | Historical combined |
| --- | ---: | ---: | ---: | ---: |
| Renewal, axial | 28 | 32 | 28 | 30 |
| Renewal, diagonal | 30 | 29 | 27 | 26 |
| Partial, axial | 29 | 30 | 27 | 28 |

The other nine cells met both A0A criteria, and every negative path cleared
the combined rule's limit of three accepts per cell. The new endpoint rule
accepted one 90° replacement in the partial two-dimensional mover cell. The
historical endpoint rule accepted 9 of 32 there and 11 of 32 in the
corresponding renewal cell on the same draws. Across all cells the historical
endpoint rule accepted 25 of 384 90° replacements. Both endpoint rules rejected
all 384 180° replacements. The frozen power rule again rejected all 384
continuous-persistence controls.

The result applies to the specified stationary planted fields and observation
budget. It leaves endpoint sensitivity unresolved at the frozen threshold.
[Cell counts and paired baseline](endpoint-identity-results/holdout-summary.json) · [Per-block holdout scores](endpoint-identity-results/holdout.json.gz)

## Reproduction

Run from the research worktree root using the locked environment. The recorded
run used Python 3.12.13 and NumPy 2.5.5. Use a fresh output directory.

```sh
run=$(mktemp -d /tmp/lattice-endpoint-replay.XXXXXXXX)
uv run python -m archetypal_dynamics.lattice_endpoint_identity development \
  --out "$run/development.json"
uv run python -m archetypal_dynamics.lattice_endpoint_identity freeze \
  --development "$run/development.json" --out "$run/freeze.json"
uv run python -m archetypal_dynamics.lattice_endpoint_identity holdout \
  --development "$run/development.json" --freeze "$run/freeze.json" \
  --out "$run/holdout.json"
```

To replay the recorded holdout directly, decompress the archived development
JSON to a fresh path and pass the archived freeze to the holdout command.

```sh
run=$(mktemp -d /tmp/lattice-endpoint-replay.XXXXXXXX)
study=experiments/independent-excitable-lattice
gzip -dc "$study/endpoint-identity-results/development.json.gz" > "$run/development.json"
uv run python -m archetypal_dynamics.lattice_endpoint_identity holdout \
  --development "$run/development.json" \
  --freeze "$study/endpoint-identity-frozen.json" --out "$run/holdout.json"
```
