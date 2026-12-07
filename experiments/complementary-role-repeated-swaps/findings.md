# Held-out transfer after repeated role swaps

Eight same-role swaps led to **0.736 fewer failed joint-production rounds** in the first 25 rounds with a fresh same-role partner, compared with eight compatible swaps. The adjusted interval was **0.545 to 0.931 fewer failures**. The entire interval falls below the frozen minimum worthwhile reduction of one round. The study therefore receives **classification (d)** under the frozen rule. The estimated benefit is positive and small enough to place below the practical threshold. Compatible coordination met the tolerance and late role stability showed no measurable cost at the prespecified resolution.

## Development and freeze

All 128 development blocks qualified. The lower bounds on mean early failures for the compatible-history conflict baseline exceeded 11.8 rounds at all four candidate checkpoints. The early endpoint had room for a one-round improvement despite the near-perfect production seen later in the original single-swap study.

| Development episodes | Held-out conflict benefit (fewer failures) | Compatible cost (extra failures) | Conflict baseline lower bound (failures) |
| ---: | ---: | ---: | ---: |
| 2 | 0.243 | 0.003 | 11.807 |
| 4 | 0.646 | 0.008 | 11.849 |
| 8 | 0.721 | 0.007 | 11.851 |
| 16 | 0.661 | 0.005 | 11.925 |

Eight episodes had the largest pilot benefit. The variance-based primary precision calculation required 127 eligible blocks, so the prespecified minimum of 384 blocks governed. Commit `d988a48` recorded the design before development. Commit `1305cbb` froze the eight-episode design, 384 fresh blocks, thresholds, source hashes, and development artifacts before confirmation. A pre-confirmation reporting fix restricted yield summaries to same-role challenges. Development block records and the selected design reproduced exactly after that fix. [Protocol](protocol.md) · [Config](config.json) · [Confirmation freeze](confirmation-freeze.json) · [Development summary](development/summary.json)

## Training episodes in confirmation

Each history played eight 100-round episodes. The table shows mean failed production rounds in the first 25 rounds of each training episode. Rounds 26–100 averaged 99.75%–99.91% production across the conflict episodes and at least 99.93% in the other histories. These are outcomes with training partners.

| Episode | Repeated conflict | Repeated compatible swaps | Original partner |
| ---: | ---: | ---: | ---: |
| 1 | 11.906 | 0.018 | 0.018 |
| 2 | 11.526 | 0.013 | 0.016 |
| 3 | 11.453 | 0.005 | 0.005 |
| 4 | 11.172 | 0.010 | 0.005 |
| 5 | 11.091 | 0.013 | 0.010 |
| 6 | 11.432 | 0.018 | 0.016 |
| 7 | 11.250 | 0.013 | 0.018 |
| 8 | 11.148 | 0.021 | 0.018 |

## Held-out confirmation

All 384 attempted blocks qualified, with 192 starting A focals and 192 starting B focals. All 8,064 donor pairs qualified with final preferences agreeing with their assigned roles. There were zero ambiguous focal entries during training or transfer. At the transfer snapshot, 183 conflict-trained focals favored A and 201 favored B. The other histories remained balanced at 192 each. Every history faced both challenge types. Each cell below contains 3,072 continuations from 384 independent blocks, with two unfamiliar partners per challenge type and four replays per partner.

| Training history | Same-role failures in rounds 1–25 | Same-role first production round, mean | Compatible failures in rounds 1–25 | Compatible first production round, mean |
| --- | ---: | ---: | ---: | ---: |
| Repeated conflict | 11.2155 | 9.026 | 0.0166 | 1.0010 |
| Repeated compatible swaps | 11.9515 | 9.524 | 0.0101 | 1.0007 |
| Original partner | 11.9499 | 9.521 | 0.0101 | 1.0007 |

| Frozen contrast | Estimate | Simultaneous interval | Decision margin |
| --- | ---: | ---: | ---: |
| Fewer early failures in same-role conflict | 0.7360 rounds | [0.5449, 0.9312] | Benefit of at least 1 round |
| Extra early failures with compatible partners | 0.0065 rounds | [0.0029, 0.0107] | Loss of at most 0.25 rounds |
| Increase in block risk of any late instability | 0.00 pp | [−1.42, +1.42] | Increase of at most 2 pp |

The early contrasts use an independent-donor-block bootstrap. The stability interval uses exact discordant-block bounds. Bonferroni adjustment gives approximately 95% simultaneous coverage for the three intervals. The small compatible cost amounts to a decrease of 0.026 percentage points in early production, within the allowed one-point loss. Late assignments qualified in every continuation. In same-role conflict, the control histories had nearly identical failures. The intact-minus-conflict-history benefit was 0.734 rounds with a pointwise 95% interval of 0.577 to 0.894.

Selected rounds below show the timing of held-out conflict production. The summary records all 25 rounds for both challenges. By the older 100-round metric, mean recovery rounds were 101.86 after conflict training and 102.34 after either control history. Every compatible challenge hit that measure's round-100 floor.

| Held-out conflict round | Repeated conflict | Repeated compatible swaps | Original partner |
| ---: | ---: | ---: | ---: |
| 1 | 0.03% | 0.03% | 0.03% |
| 5 | 4.36% | 2.96% | 2.96% |
| 10 | 41.21% | 34.51% | 34.54% |
| 15 | 78.52% | 73.14% | 73.18% |
| 20 | 93.07% | 91.50% | 91.47% |
| 25 | 97.59% | 97.27% | 97.27% |

## What traveled with the focal agent

| Training history | Focal yields at first conflict production | Focal holds opposite role late | Mean focal switches in first 25, conflict | Mean focal switches in first 25, compatible | Mean entry value gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| Repeated conflict | 1,750/3,072 (57.0%) | 1,799/3,072 (58.6%) | 3.363 | 0.0225 | 2.035 |
| Repeated compatible swaps | 1,473/3,072 (48.0%) | 1,455/3,072 (47.4%) | 3.214 | 0.0104 | 2.147 |
| Original partner | 1,474/3,072 (48.0%) | 1,456/3,072 (47.4%) | 3.215 | 0.0104 | 2.146 |

The partner supplied the complementary action in the remaining first successes. Conflict-trained focals had smaller action-value gaps, switched slightly more often in both challenge types, and yielded more often to same-role partners. Their partners switched less often in conflict (2.879 vs. 3.314 times in the first 25 rounds), so the pair coordinated sooner with fewer total action switches on average (6.242 vs. 6.528). The result is consistent with weaker commitment and more ready yielding by the focal. Strong initial preferences and the preserved late assignments constrain the cost of that flexibility in this partner population.

At the first partner and draw of each challenge type in every block, the two-way whole-vector transplant exactly reproduced the source history's action trajectory and terminal values under the recipient's matched partner and future draws. The swap histories differed in their first-25 production paths on 232 of 384 selected conflict replays and 3 of 384 selected compatible replays. Identical-state and A/B mirror checks passed on every selected challenge for all three histories. These interventions locate the transfer in the two carried action values under this learner. They move both values together, so they cannot distinguish their individual contributions. The learning rate and choice temperature stayed fixed throughout.

## Reproduction

The study branch uses the learner and prior configs already on local `main`. The role-history branch informed the design and is unnecessary for running it. An independent calculation from the block records reproduced both early contrasts, the adjusted intervals, and the seed and role matching checks. All result files for both stages reproduced byte for byte in a fresh directory. All **317 repository tests passed**. [Confirmation summary](confirmation/summary.json) · [Block records](confirmation/blocks.jsonl.gz) · [Input hashes](confirmation/inputs.json)

Run from the study worktree root with the locked environment.

```sh
run_dir=$(mktemp -d /tmp/repeated-swaps.XXXXXXXX)
uv run --locked python -m archetypal_dynamics.complementary_role_repeated_swaps_run development --out "$run_dir/development"
uv run --locked python -m archetypal_dynamics.complementary_role_repeated_swaps_run confirmation --out "$run_dir/confirmation"
```
