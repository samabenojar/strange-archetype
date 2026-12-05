# Collective role frustration findings

No prespecified conflict pattern reached the discovery threshold. In the 48 independent 32-agent rings with one reversed edge, 20 had a moving localized disagreement, 14 had diffuse switching, 14 remained unclassified, and zero had a fixed disagreement. At least 32 rings had to share a class for confirmation to open. The 32- and 64-agent confirmation cohorts remain unopened, including the balanced exposure schedule. [Frozen protocol](protocol.md) · [Ring-level records and summaries](results/discovery.json)

Even though a binary assignment cannot satisfy every edge in the one-reversal ring, participating agents produced the rewarded outcome in 93.78% of late encounters. A single preferred-action disagreement occupied 54.48% of snapshots, averaged across rings. The ring had a mean of 12.77 observed adjacent movements of that disagreement across 255 consecutive-sweep comparisons. Each counted movement joined consecutive single-disagreement observations. Movement and diffuse switching are exploratory finite-window behaviors; the study did not establish a generally recurring class.

| Reversed edges | Realized production | Snapshots with zero disagreements | Snapshots with one disagreement | Greedy-action changes per sweep transition |
| --- | ---: | ---: | ---: | ---: |
| 0 | 94.36% | 20.86% | 0% | 0.162 |
| 1 | 93.78% | 0% | 54.48% | 0.177 |
| 2 | 93.34% | 10.42% | 0% | 0.191 |

The one-reversal arm averaged 0.58 percentage points less production than the zero-reversal arm and 0.44 points more than the two-reversal arm in the paired comparison. Both even arms permit full satisfaction, but the learners attained it only intermittently. Local role relabeling makes the zero- and two-reversal dynamics distributionally equivalent; an exact pathwise test verified this mapping with the corresponding flipped random draws. Their observed performance difference illustrates finite-cohort variation. The number of disagreements must have the parity of the reversal count for every strict preference assignment. The records include no tied snapshots in the one-reversal arm.

Across rings, 2.92% of late snapshots placed the sole disagreement on the designated reversal, versus a uniform-location expectation of 1.70% (two-sided randomization p = 0.357). This comparison leaves pinning unresolved. The primary uniform encounter schedule gave 207–305 late exposures per edge, with 256 expected. In an exploratory check for array-index localization the largest pooled visit count was 684 at edge 24. Rotating each ring's complete visit profile independently (9,999 replicates, PCG64 seed 742040) gave a peak at least this large in the randomization test with p = 0.191. Longer observation, altered sampling cadence, and exact exposure balancing could change the regime proportions; transfer to these conditions remains open.

## Reproduction

The protocol, config, simulator and tests were committed at `f83aee5` before discovery. From the worktree root pass a new output path to the following command.

```sh
uv run python -m archetypal_dynamics.collective_role_frustration discovery \
  --config experiments/collective-role-frustration/config.json \
  --out /tmp/collective-role-frustration-discovery.json
```

A second run reproduced the tracked JSON byte for byte (SHA-256 `0311abd13100e58bc16b42af986d22ffc1d80e0baf784ac63a8e97a6136f9532`). The full unittest suite passed all 322 tests in the project environment. Ring records include the designated edges, encounter exposures, failures by edge, time spent at each sole disagreement and packed sweep-level preferred actions. Decode each hex string with NumPy unpackbits in big-endian bit order and reshape by late sweep and site; an empty tie string means zero ties.
