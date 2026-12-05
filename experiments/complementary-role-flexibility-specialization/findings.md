# Complementary-role flexibility and specialization

**Frequent changes in training did not make this learner faster to adapt
when the final training regime was held equal.** Fast-trained learners
averaged 2.50 more failures than slow-trained learners in the first 25 rounds
after a reversal (95% CI 2.32 to 2.68). They averaged 0.41 fewer failures when
demand stayed unchanged (0.34 to 0.49 fewer). This ruled out the prespecified
benefit of one fewer reversal failure and met the maximum acceptable cost of
one additional unchanged failure.

At natural training endpoints the comparison reversed. Fast-trained learners
averaged 4.65 fewer reversal failures (4.43 to 4.88 fewer) and 0.62 more
unchanged failures (0.54 to 0.71 more). Which history appeared more flexible
depended on where in training the agent was tested. These comparisons use the
same payoff, learner, partner identity, and future draws within each block.

## Development

The six candidates were tested on the same 128 development blocks. Values
under each production column give the minimum across the relevant slow and
fast histories and, for late production, both challenges. Value differences
are fast minus slow.

| Slow / fast / matched final rounds | Slow reversal failures | Late production | Final-eight training production | Signed value gap difference | Mean value difference | Passed all gates |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 100 / 10 / 12 | 5.09 | 89.6% | 31.5% | +0.67 | +0.27 | No |
| 100 / 5 / 12 | 5.09 | 89.7% | 31.5% | +0.69 | +0.22 | No |
| 100 / 20 / 12 | 5.09 | 89.7% | 31.5% | +0.38 | +0.16 | No |
| 200 / 10 / 12 | 4.80 | 89.6% | 27.2% | +0.74 | +0.34 | No |
| 100 / 10 / 8 | 3.41 | 89.7% | 13.2% | +0.73 | +0.10 | No |
| 100 / 10 / 16 | 7.34 | 89.7% | 60.1% | +0.43 | +0.23 | Yes |

Commit `ae7d2c7` froze the selected 100- and 10-round nominal lengths,
16-round shared final regime, challenges, seeds, 768-block budget, and
decision margins before confirmation. The absolute value gap was added as
a descriptive readout after development and before that freeze. Replaying
development after the addition reproduced every block record and every
gate. The original pair learner, with its partner actions forced to match
the script, also reproduced all 768 training trajectories for the selected
development candidate. Confirmation used all 768 blocks, 384 per final
favored action. The development proficiency cutoff was a screen for choosing
a design. The confirmation slow history produced in 53.3% of the final eight
matched training rounds, below the development cutoff of 55%. Every
confirmation block entered the prespecified comparison. [Protocol](protocol.md)
· [Development](development.json) · [Confirmation freeze](freeze.json)

## Production and first choice

| Endpoint | Training | Training production | Last eight training rounds | Reversal failures, rounds 1–25 | Unchanged failures, rounds 1–25 | First choice agrees with reversal | First-round reversal production |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Matched | Slow | 81.29% | 53.30% | 6.97 | 3.10 | 16.67% | 23.57% |
| Matched | Fast | 50.31% | 78.99% | 9.46 | 2.69 | 4.43% | 14.45% |
| Matched | Shuffled | 50.30% | 82.60% | 10.29 | 2.63 | 2.73% | 13.54% |
| Natural | Slow | 81.26% | 89.63% | 11.93 | 2.55 | 0.26% | 11.33% |
| Natural | Fast | 49.98% | 55.29% | 7.28 | 3.17 | 17.84% | 25.78% |
| Natural | Shuffled | 49.79% | 50.15% | 5.37 | 4.70 | 45.05% | 45.96% |

The first choice preceded any evidence from the challenge. Even after
excluding it, fast-trained agents at matched endpoints incurred 2.41 more
reversal failures in rounds 2–25 (95% CI 2.23 to 2.58 more). At natural
endpoints the corresponding difference was 4.51 fewer (4.29 to 4.73 fewer).
These later differences still include the influence of the starting values.

![Per-round joint production in reversal and unchanged challenges at matched and natural endpoints](results/production.png)

The shaded region covers rounds 1–25. The summary retains every round through
200, including choices of the favored action and the constant-policy
diagnostic. Production in rounds 151–200 was 89.74% to 89.79% across histories,
endpoints, and challenges, close to the scripted partner's 90% reliability.
The price at natural endpoints was an early loss under unchanged demand and
substantially lower production during fast training. Late stable production
converged on the same level.

Fast and shuffled learners chose the currently favored action only about
half the time during training. At natural endpoints shuffled training
yielded an even quicker reversal response but cost 2.15 more unchanged
failures than slow training (95% CI 1.98 to 2.33). Its first choice in
either challenge was near a coin flip. At matched endpoints shuffled agents
had 0.82 more reversal failures than fast agents (0.62 to 1.02 more).
The shuffled comparison supplies little evidence of learning to anticipate
unpredictable demand during training. Its natural-endpoint reversal happened
to be a stable challenge, which a weakly aligned policy could sometimes
satisfy immediately. [Per-round data and block-bootstrap intervals](results/summary.json)

## What followed the learned values

| Endpoint | Training | Terminal-favored minus other value | Absolute value gap | Mean value |
| --- | --- | ---: | ---: | ---: |
| Matched | Slow | 0.549 | 0.586 | 0.313 |
| Matched | Fast | 1.059 | 1.064 | 0.549 |
| Matched | Shuffled | 1.234 | 1.237 | 0.587 |
| Natural | Slow | 1.725 | 1.725 | 0.843 |
| Natural | Fast | 0.597 | 0.652 | 0.366 |
| Natural | Shuffled | 0.093 | 0.524 | 0.293 |

With the final regime held at 16 rounds, fast training produced a wider
absolute gap (+0.478, 95% CI +0.455 to +0.502) and a higher average value
(+0.236, +0.212 to +0.260). At natural endpoints both differences were
negative (−1.073 for the absolute gap and −0.477 for the mean). Equal final
regime durations leave preceding regime durations as part of the intervention.
In particular, a slow history ordinarily offered a much longer final regime
than the 16 rounds allowed in the matched comparison.

All 9,216 same-state replays and 6,144 directional whole-vector transplants
exactly reproduced the corresponding source-state choices, rewards, and
value trajectories under the same future draws. The transplanted vector is
the full state available to this learner. Its average level does not affect
the initial softmax choice directly, but it changes the size of the next
reward prediction error. This intervention moves both values together and
cannot assign individual causal credit to their gap or level.

Compared with holding the initial policy fixed, continuing to learn
improved matched-endpoint reversal production in rounds 2–25 by 51.2
percentage points for slow agents and 51.1 points for fast agents. By
rounds 151–200 the gains were 66.6 and 76.5 points. At natural endpoints
the corresponding early gains were 43.8 and 48.5 points. The initial
policy contributes to early successes, and feedback restores high
production. The learner's update rate and choice temperature stayed fixed
throughout. This experiment measures how the starting values affect one
learner facing a stable challenge after training, with no inference about
mutual adaptation.

## Records and reproduction

Two-sided 95% intervals use 10,000 resamples of whole blocks within final
favored action, with equal weights for the two roles. These intervals are
pointwise. The confirmation data contain each block's saved [A, B] value
vectors, role schedules, partner and focal choices, and terminal values.
Actions are encoded as 0 for A and 1 for B. The confirmation runs reproduced
the input manifest, summary, and block file byte for byte. An independent
calculation from the saved choices reproduced both endpoint contrasts and
intervals. The full repository suite passed 322 tests. Development
candidate records are retained under the linked checkout's
`.research/runs/flexibility.HKPT5O2D/development-audited` directory.
[Confirmation blocks](results/blocks.jsonl.gz) · [Input hashes and runtime](results/inputs.json)

Run from the linked checkout with the locked environment.

```sh
run_dir=$(mktemp -d /tmp/complementary-role-flexibility.XXXXXXXX)
uv run python -m archetypal_dynamics.complementary_role_flexibility_run development \
  --out "$run_dir/development"
OPENBLAS_NUM_THREADS=1 uv run python -m archetypal_dynamics.complementary_role_flexibility_run \
  confirmation --out "$run_dir/confirmation"
uv run python -m archetypal_dynamics.complementary_role_flexibility_report \
  "$run_dir/confirmation/confirmation/summary.json" "$run_dir/production.png"
```
