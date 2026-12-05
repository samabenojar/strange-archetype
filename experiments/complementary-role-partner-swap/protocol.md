# Complementary role partner swap

When two A specialists become partners, does exactly one switch to B and maintain that role? How quickly does joint production recover? The symmetric question applies to two B specialists. The original joint-production confirmation had 1,024 qualifying pairs out of 1,024. [Original protocol](../complementary-role-specialization/protocol.md) · [Original findings](../complementary-role-specialization/findings.md)

## Donors and matching

Attempt 1,024 independent blocks of two freshly trained joint-production pairs each. Within zero-based block i, train donors with PCG64 seeds 350000 + 2i and 350001 + 2i. Use the original 1,000 rounds, initialization, softmax temperature of 0.25, learning rate of 0.1, and net payoffs of +2 for different actions and −1 for the same action. Apply the original scorer to rounds 801–900 and 901–1,000. A donor qualifies when the same complementary assignment reaches at least 80% assigned actions for each agent in both windows. Save all four agents' action values immediately after the round 1,000 update, along with both donors' scores, even if a donor fails to qualify.

If either donor fails, skip all three continuations for that block without replacement. Report failed donors out of all trained donors and excluded blocks out of all attempted blocks. Continuation estimates are conditional on both donors qualifying. The original confirmation supplies context and is outside the new sample.

Denote the A and B specialists of donor j by Aj and Bj. Independently copy the same four agents' terminal values into each continuation. The ordered pairs are:

| Condition | First pair | Second pair |
| --- | --- | --- |
| Intact | A1/B1 | A2/B2 |
| Compatible | A1/B2 | A2/B1 |
| Conflicting | A1/A2 | B1/B2 |

Continue learning for 1,000 rounds with the original payoff, temperature, and update rule. Draw four uniforms per round in fixed donor-agent order (donor 1's original player slots, then donor 2's), using a fresh PCG64 generator seeded with 360000 + i. Reuse each agent's round-specific uniform across the three conditions. Agents continue to update from their own chosen action and payoff. A switch reflects adaptation to the payoff experienced with the new partner, with no partner identity in the policy.

## Outcomes and analysis

For each conflicting pair, count a sustained switch if its late actions qualify under the original two-window rule at continuation rounds 801–900 and 901–1,000. With equal trained roles and a complementary final assignment, exactly one agent now favors the other action and the other retains its trained role. Record the switcher's identity. For intact and compatible pairs report complementary specialization in those same windows and count any reversals of the two agents' trained roles.

Measure recovery as the ending round of the first full trailing 100-round window with at least 90 completed recipes, after which every trailing 100-round window through round 1,000 also clears the threshold. The earliest possible value is round 100. If even the final window fails, recovery is right-censored at round 1,000. The measure uses the full observed trajectory and describes sustained production through the follow-up. Also report joint production in rounds 1–25, 26–50, 51–100, 101–200, 801–900, and 901–1,000 to show early losses and late production without the 100-round observation floor.

Report sustained-switch counts with separate 95% Clopper–Pearson intervals for A/A and B/B. Compare their switch rates within blocks using the original conservative paired interval with 97.5% discordant-fraction intervals. Report recovery fractions at rounds 100, 150, 200, 300, 500, and 1,000, and median plus 10th and 90th percentiles of recovery rounds among observed recoveries, separately for A/A and B/B and for each matched control. Report observed and censored counts. For each block and condition, average its two pairs' production and recovery outcomes. Controls' pooled recovery quantiles are descriptive. For the recovery-time contrasts use recovery ending round for observed events and round 1,000 for censored pairs, and interpret this as a mean restricted to the follow-up.

Report all three condition contrasts for first-25-round production, final-window production, and restricted mean recovery round. Also report the within-block A/A minus B/B contrast for restricted mean recovery round. Use percentile 95% intervals from 10,000 resamples of entire eligible blocks with replacement, using PCG64 seed 370000 and the same resampled block indices across all contrasts. Intervals are pointwise. Use the observed rates and effect sizes to answer the research question, with no significance gate or adaptive sample size.

Record pair-level measurements, donor action values and roles, seed schedules, and input hashes. Freeze this protocol, configuration, and analysis source before observing the scheduled run.
