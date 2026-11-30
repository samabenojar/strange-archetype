# Endpoint window development findings

**Decision.** Neither endpoint window qualified for a fresh holdout. The
192-frame endpoint rule passed all development cells. Its combined
disappearance and return rule failed the renewal-diagonal mover cell.

| Endpoint frames | Endpoint-only gate | Combined gate | Mover development separation gap | Endpoint replacement accepts |
| --- | --- | --- | ---: | ---: |
| 96 | Fail | Fail | 0.000153 | 4/768 |
| 192 | Pass | Fail | 0.001012 | 0/768 |

The lattice development gap increased from 0.000682 to 0.001172. Both
windows met the combined false-acceptance limit in every negative cell.
All combined true-return misses occurred on mover support.

| Pattern and renderer | 96 frames | 192 frames | Required |
| --- | ---: | ---: | ---: |
| Axial renewal | 28/32 | 29/32 | 29/32 |
| Diagonal renewal | 27/32 | 26/32 | 29/32 |
| Diagonal partial | 26/32 | 30/32 | 29/32 |

At 192 frames, three diagonal renewal trials missed endpoint identity
and three different trials missed gap absence. Every trial passed the
early and late power-presence checks. This identifies gap absence as the
power-side bottleneck for the next development study. The two gate
estimates were computed on the same trials.

These are development results from stationary planted fields. A longer
gap would change the physical event the assay measures. Any future gap
study should specify its allowable duration and retain the weak-signal and
continuous-persistence controls.

## Reproduction

Read the [protocol](endpoint-window-protocol.md). The recorded run used
Python 3.12.13 with NumPy 2.5.5 and one OpenBLAS thread. Run from the
research checkout using a fresh output directory path.

```sh
run=$(mktemp -d /tmp/endpoint-window-replay.XXXXXXXX)
OPENBLAS_NUM_THREADS=1 uv run --locked python -m archetypal_dynamics.lattice_endpoint_windows \
  --out "$run/results" --workers 5
```

See [recorded decision](endpoint-window-decision.json) for development
limits and cell counts. The local phase archive contains the per-block
scores and paired diagnostics. Its development JSON SHA-256 is
`0756eb37753f87690f88526adb243e939152d5e1409da613bab21de01c6e1c06`.
