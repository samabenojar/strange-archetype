# Lattice write–read memory findings

**No delay qualified for confirmation.** In development, the largest response outside the written disk occurred one time unit after the write. At the three delays eligible for a longer-lived trace, the data did not resolve a response beyond the prespecified 0.005 activation events per site threshold in either direction. The confirmation seeds remain unopened. [Frozen protocol](protocol.md) · [Development summary](results/summary.json) · [Block records](results/records.csv)

## What the read pulse revealed

The write activated every site of one radius-five disk, including refractory sites. A later, one-time-unit increase in spontaneous drive stimulated both the written disk and an equivalent unwritten disk. The table measures the extra Q→A events caused by the read in the **unstimulated ring** around the written disk, subtracting the corresponding response at the other disk and a matched sham-write contrast. Negative values mean that a prior write suppressed the ring's later response. The uncoupled ring response was exactly zero at every fork; only local coupling provided a path from the read disks to the surrounding rings.

| Delay (time units) | Coupled minus uncoupled ring response, events/site | Pointwise 95% interval | Analytical independent-site response inside written disk | Eligible for selection |
| ---: | ---: | ---: | ---: | --- |
| 1 | −0.05951 | [−0.06687, −0.05247] | −0.18466 | No |
| 5 | −0.00774 | [−0.01386, −0.00184] | −0.02588 | No |
| 10 | +0.00774 | [+0.00123, +0.01448] | −0.00146 | Yes |
| 20 | −0.00268 | [−0.00942, +0.00406] | −0.0000038 | Yes |
| 40 | +0.00161 | [−0.00613, +0.00927] | approximately zero | Yes |

Delay 10 had a positive estimate, but its lower bound fell below +0.005. The descriptive Bernoulli and fixed-count means there were +0.00015 and +0.01532. A family-specific effect or reversal from early suppression is a hypothesis for separate data. Delays 20 and 40 were imprecise relative to the meaningful-effect band. The intervals are pointwise, stratified bootstrap intervals over 192 independent blocks (96 per start family); the search examined multiple delays on these same development records.

## What redistributing refractory states changed

At delay 1, the coupled ring response was −0.05951 with the intact state and −0.02566 after shuffling refractory labels among the inactive sites. The paired intact-minus-shuffled difference was −0.03385 [−0.04473, −0.02328]. At delay 10 it was +0.01026 [+0.00054, +0.01999]. These exploratory contrasts show sensitivity to the spatial arrangement of hidden states. Relabelling preserves the active mask and total refractory count, but also disrupts the ordinary spatial relationships of the simulated lattice. Both the imposed write and a saturating pulse's aftermath can produce short-lived refractory effects. The result gives no estimate for memory of a naturally formed patch or for storage beyond the complete lattice state.

## Benchmarks and verification

- Before the write, coupled and uncoupled active fractions averaged 10.298% and 10.286%. The paired difference interval [−0.195, +0.224] percentage points lay within the frozen ±0.5-point margin. The mean fractions recruited by the clamp were 89.57% and 89.88%, difference interval [−1.24, +0.63] percentage points, within ±4 points.
- The measured independent-site disk response at delay 1 was −0.17509 [−0.18191, −0.16814], compared with the stationary analytical expectation of −0.18466. The analytical value lies outside this individual pointwise interval. All five observed discrepancies were within the frozen absolute 0.025 tolerance, including 0.00153 at delay 10. The analytical model starts its sham disk at stationarity, while simulations use the finite 80-unit burn and finite sampling.
- The signed sham-write and independently relabelled controls met their frozen diagnostic at every delay; their pointwise intervals intersected the negligible band. This diagnostic does not establish equivalence. The uncoupled read changed zero activation counts in every ring. The archive contains all 7,680 fork records.
- The protocol, implementation, configuration, and synthetic tests were committed at `ee1b9bf` before development. The synthetic checks cover both signs of a planted ring effect, a null effect, sham contamination, spatial geometry, erasure invariants, and site transition rates. All 320 branch tests passed. A fresh development replay with three workers reproduced both result files byte for byte.

To reproduce from the worktree root with a C++20 compiler and the project environment, use an output path that does not already exist.

```sh
uv run python -m archetypal_dynamics.lattice_write_read development --out /tmp/lattice-write-read-reproduction
```

The records have SHA-256 `d6bd248a8321e8107530d7041b49c06aec300d7375faf85d29267c1245c281d4`. The summary also records the hashes of the generating inputs.
