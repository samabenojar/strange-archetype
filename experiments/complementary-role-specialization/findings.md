# Complementary role specialization results

**Confirmed under the proposed protocol.** All 1,024 confirmation pairs specialized under joint production, and none qualified under the constant-payoff control. The paired difference was **100 percentage points** with a conservative 95% confidence interval of **99.15 to 100 percentage points**. Both the 10-point minimum observed difference and the positive lower-bound criterion passed.

## Scripted measurement checks

Both scripted stages passed all six gates, using 2,500 independent pairs per condition in each stage. Positive counts are exact identifications of the planted orientation. Negative counts are false labels.

| Script | Development count | Holdout count | Holdout 95% Wilson interval |
| --- | ---: | ---: | ---: |
| Fixed A/B | 2,500 | 2,500 | 99.85%–100% |
| Fixed B/A | 2,500 | 2,500 | 99.85%–100% |
| Noisy A/B | 2,487 | 2,489 | 99.21%–99.75% |
| Noisy B/A | 2,488 | 2,492 | 99.37%–99.84% |
| Alternating | 0 | 0 | 0%–0.15% |
| Independent fair | 0 | 0 | 0%–0.15% |

Every alternating pair completed the recipe in every round and scored 0.50 on persistence. The measure distinguished persistent roles from successful round-by-round switching.

## Learner comparison

Each seed supplied the same action draws to both arms. A/B and B/A denote the respective assignments of agents 1 and 2. Joint production in the control denotes the frequency with which its choices would have completed the recipe.

| Stage | Arm | Specialist pairs | A/B | B/A | Joint production, window 1 | Joint production, window 2 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Development | Joint production | 256 / 256 | 129 | 127 | 99.94% | 99.96% |
| Development | Control | 0 / 256 | 0 | 0 | 50.30% | 49.74% |
| Confirmation | Joint production | 1,024 / 1,024 | 527 | 497 | 99.96% | 99.95% |
| Confirmation | Control | 0 / 1,024 | 0 | 0 | 49.92% | 49.84% |

The development difference was 100 percentage points with a conservative paired 95% interval of 96.61 to 100 points. Each stage met its original gate. The result shows that persistent complementary assignments can emerge with this payoff structure and learner. Persistence here covers two late windows with the same partner. The fixed-payoff comparison changes both action contingency and reward variance, so their contributions are not separately estimated.

## Reproduction and records

The [protocol](protocol.md) and [config](config.json) specify the gates and cohorts. The local record is in `.research/runs/complementary-role-specialization.2aGiKNW8` at the worktree root. The [checksums](results-sha256.txt) cover the reports, pair records, and freezes. Each stage directory holds a report, pair-level observations, input hashes, and the preceding results' hashes. The two development stage directories include the freezes used to open the holdouts. The full test suite passed 277 tests before the study run. The recorded runtime was Python 3.12.13 and NumPy 2.5.5.

To reproduce the recorded phase in a fresh directory, run from the worktree root with the locked environment installed.

~~~sh
mkdir -p .research/runs
run_dir=$(mktemp -d .research/runs/complementary-role-specialization.XXXXXXXX)
for stage in scripted-develop scripted-holdout learner-develop learner-confirm
do
    uv run python -m archetypal_dynamics.complementary_roles_run "$stage" \
        --config experiments/complementary-role-specialization/config.json \
        --out "$run_dir" || break
done
~~~

A replay uses the recorded seeds and should be treated as a reproduction of this run.
