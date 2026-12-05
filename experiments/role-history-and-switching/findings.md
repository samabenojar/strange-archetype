# Learned values predict who switches

When two agents trained for the same role met, the agent that had learned a higher value for its alternative action was more likely to switch. The frozen rule achieved **65.71% accuracy** on fresh donors and partners. Its advantage over symmetric chance was **15.71 percentage points** (95% block-bootstrap interval 14.76 to 16.66), clearing the prespecified 5-point margin. This measures the late assignment after 1,000 continuation rounds.

All 384 independent confirmation blocks qualified, 192 per trained role. Each focal agent faced eight previously unfamiliar partners, with four continuations per matchup. All 12,288 natural continuations ended with identifiable complementary roles. Each of 469 tied predictions among 3,072 matchups received half credit in every replay. Prediction accuracy was 65.56% in A/A conflicts and 65.87% in B/B conflicts. Uncertainty was calculated across donor blocks, preserving all replays and partners.

| Paired intervention or measurement | Estimate | Pointwise 95% interval |
|---|---:|---:|
| Accuracy following the relocated values after swapping both agents’ complete value vectors | 65.02% | 64.09% to 65.95% |
| Switch outcome changed under the transplant, with identical future draws | 30.75% | 29.39% to 32.15% |
| Original predictor accuracy after equalizing both value vectors | 50.71% | 49.90% to 51.51% |
| Between-focal variance in switch probability, estimated with independent half-panels | 0.0180 | 0.0142 to 0.0217 |
| Between-partner variance within focals, corrected for four finite replays | 0.0216 | 0.0176 to 0.0258 |
| Mean within-match variance across fresh random continuations | 0.2114 | 0.2066 to 0.2162 |

Training produced a repeatable difference in switching propensity across the sampled partners. The whole-vector transplant and equalization show that learned state contributes to the outcome under controlled future draws. Both values moved together, so this intervention cannot attribute the causal effect uniquely to the alternative-action value. Variation across fresh draws within a fixed pair was larger than either estimated component of between-agent variation. Generalization to other incentives, training lengths, and partner populations remains open.

The design and scorer were committed at `4746a45`. Development selected the larger alternative-action value from three predictors using 96 blocks. The predictor and development hashes were committed at `6d28aee` before confirmation. An independent calculation from the confirmation records reproduced the primary accuracy, and a fresh run produced byte-identical confirmation records and summary. [Protocol](protocol.md) · [Development freeze](development/freeze.json) · [Confirmation summary](confirmation/summary.json) · [Confirmation block records](confirmation/blocks.jsonl.gz)

To reproduce both stages from this worktree with the locked project environment:

```sh
run_dir=$(mktemp -d /tmp/role-history-replay.XXXXXXXX)
python -m archetypal_dynamics.role_history_switching development --out "$run_dir/development"
python -m archetypal_dynamics.role_history_switching confirmation --freeze "$run_dir/development/freeze.json" --out "$run_dir/confirmation"
```
