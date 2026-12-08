# A short handoff carried some memory with four spread founders

With four founders spread around the ring for a 32-sweep handoff, final assignments favored the original convention over independent rediscovery by **16.38 percentage points**. The simultaneous 95% interval was **[4.67, 28.08] points**. This resolves a positive effect and leaves the prespecified +10-point transmission criterion unresolved. Neither founder count met that criterion. The study did not establish a sufficient number of founders at that effect size.

Of 768 fresh donors, 200 qualified under the original stability rule. The two opposite starting conventions contributed one paired block per eligible donor. Each row below contains 400 mirror copies. The score equals half the difference between original and opposite assignment rates, so the unclassified copies remain in the denominator.

| Schedule | Original / opposite / unclassified | Memory score, percentage points | Simultaneous interval | Late production |
| --- | ---: | ---: | ---: | ---: |
| Early full reset | 33 / 33 / 334 | 0.00 | | 93.93% |
| Late full reset | 24 / 24 / 352 | 0.00 | | 93.72% |
| Sequential replacement | 400 / 0 / 0 | 50.00 | | 99.96% |
| Two clustered founders | 54 / 15 / 331 | 4.88 | [−6.83, 16.58] | 94.11% |
| Two spread founders | 71 / 9 / 320 | 7.75 | [−3.96, 19.46] | 94.07% |
| Four clustered founders | 52 / 10 / 338 | 5.25 | [−6.46, 16.96] | 93.97% |
| Four spread founders | 135 / 4 / 261 | 16.38 | [4.67, 28.08] | 95.37% |

The four-founder spread-minus-cluster contrast was **+11.13 points [−12.29, +34.54]**. The corresponding two-founder contrast was **+2.88 [−20.54, +26.29]**. Geography's effect remains unresolved. All eligible donor copies were still in their original orientation immediately before the first batch replacement. Both full resets erased donor-label dependence exactly under shared draws. One-at-a-time replacement remained effective through the same follow-up, while most groups in the tested two-batch schedules remained unclassified.

The 192-donor development cohort yielded 40 eligible donors. Scores for one founder, two clustered, two spread, four clustered, four spread, eight clustered, eight spread, sixteen clustered, and sixteen spread were **3.75, 5.63, 10.00, 6.88, 22.50, 8.13, 41.88, 5.63, and 50.00 points**. The first count with a score strictly above 10 was four. Only two and four were tested in confirmation, so the larger-count effects are exploratory. The fresh results apply to the 32-site ring, the qualifying donor population and the fixed 32-sweep handoff.

## Verification and reproduction

The study froze its implementation and analysis at `4fa1d02` and selected four founders at `38131b2` before confirmation. An independent calculation from the record verified provenance hashes, orientation counts and primary interval limits. The full suite passed 345 tests, and both stage records reproduced byte for byte. [Protocol](protocol.md) · [Development](results/development.json) · [Confirmation](results/confirmation.json)

From the worktree root with the locked environment, use fresh output paths.

```sh
run_dir=$(mktemp -d /tmp/turnover-overlap.XXXXXXXX)
uv run python -m archetypal_dynamics.collective_role_turnover_overlap development --out "$run_dir/development.json"
uv run python -m archetypal_dynamics.collective_role_turnover_overlap confirmation --development "$run_dir/development.json" --out "$run_dir/confirmation.json"
```
