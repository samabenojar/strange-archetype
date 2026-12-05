# Complementary role partner swap results

Exactly one agent switched to the complementary role in **all 1,024 A/A pairs and all 1,024 B/B pairs**. The new assignment met the original 80% cutoff for both agents in both late windows, continuation rounds 801–900 and 901–1,000. The exact 95% interval for each switch rate was 99.64%–100%. The paired A/A minus B/B difference was 0 percentage points (95% CI −0.43 to +0.43 points).

All 2,048 donor pairs qualified after 1,000 training rounds, matching the original confirmation's 1,024 of 1,024. The scheduled run excluded 0 of 1,024 donor blocks and used all blocks for the matched comparisons. Every intact and compatible pair retained both trained roles in the late windows. [Original confirmation](../complementary-role-specialization/findings.md) · [Prespecified protocol](protocol.md)

## Production and recovery

Joint production is the percentage of rounds with different actions, averaged across donor blocks. The A/A and B/B rows each contain one pair per block. Each control row averages its two pairs per block.

| Condition | Rounds 1–25 | Rounds 26–50 | Rounds 51–100 | Rounds 101–200 | Rounds 801–900 | Rounds 901–1,000 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Intact | 99.96% | 99.96% | 99.96% | 99.95% | 99.95% | 99.94% |
| Compatible swap | 99.96% | 99.96% | 99.96% | 99.95% | 99.95% | 99.94% |
| Conflicting swap, A/A | 51.94% | 99.69% | 99.94% | 99.94% | 99.94% | 99.94% |
| Conflicting swap, B/B | 52.49% | 99.58% | 99.93% | 99.94% | 99.94% | 99.94% |

Early joint production averaged 52.22% across conflicting pairs, 47.74 percentage points below each matched control (95% CI −48.22 to −47.27 points). By rounds 26–50 it averaged 99.64%. In the final window, the conflicting-minus-compatible difference was −0.003 percentage points (95% CI −0.015 to +0.009 points). The conflicting-minus-intact contrast was the same for both windows.

Recovery round is the end of the first trailing 100-round window with at least 90 completed recipes, provided every later trailing window through round 1,000 also clears that threshold. Round 100 is the earliest measurable recovery, so the interval from the swap to the recorded recovery round includes the observation window. All pairs recovered within follow-up.

| Condition | Recovered by round 100 | Recovered by round 150 | Recovery round, 10th / median / 90th percentile |
| --- | ---: | ---: | ---: |
| Intact | 2,048 / 2,048 (100%) | 100% | 100 / 100 / 100 |
| Compatible swap | 2,048 / 2,048 (100%) | 100% | 100 / 100 / 100 |
| Conflicting swap, A/A | 326 / 1,024 (31.84%) | 100% | 100 / 102 / 106 |
| Conflicting swap, B/B | 340 / 1,024 (33.20%) | 100% | 100 / 101 / 106 |

The conflicting pairs' mean recovery round was 102.34, 2.34 rounds later than either control (paired 95% CI 2.21 to 2.46 rounds). The A/A minus B/B difference was 0.07 rounds (95% CI −0.18 to +0.31). Each prespecified deadline after round 150 also had 100% observed recovery.

The compatible swap isolates the effect of introducing a new partner while preserving complementary roles. Its production and recovery closely matched those of intact pairs. The early production loss appeared when partners entered with the same trained role. The policy receives no partner identity, so the switch is adaptation to the payoff experienced with the new partner. Role persistence was measured in the two late windows under continuing learning.

## Records and reproduction

The protocol, configuration, and analysis code were committed at `79ecd4e` before the scheduled run. The compressed JSON Lines file contains one record per attempted block. It stores each donor's original player order, role score, and terminal values in [A, B] action order. Continuation agent slots are zero-based in donor order. Each continuation pair has its two slots, original roles, late score, observed switcher slots, recovery round, and production measurements in config window order. A missing late orientation indicates that the pair could not be assigned persistent roles. The input manifest records the source hashes, Python 3.12.13, and NumPy 2.5.5. [Config](config.json) · [Summary](results/summary.json) · [Block records](results/blocks.jsonl.gz) · [Input manifest](results/inputs.json)

From the worktree root with the locked environment installed, choose a fresh output path.

~~~sh
run_dir=$(mktemp -d /tmp/complementary-role-partner-swap.XXXXXXXX)
uv run python -m archetypal_dynamics.complementary_role_partner_swap_run --out "$run_dir/results"
~~~

A repeat run reproduced the three result files byte for byte. A scalar reference replay verified the stored donor values and continuation outcomes for three audited blocks. The original learner entry point reproduced all recorded confirmation scores from both arms of the original study. The repository suite passed all 309 tests.
