# Complementary role specialization

**Status: proposed.** Can two initially interchangeable agents learn persistent, complementary roles when both benefit from producing different components of the same good? The primary outcome is the fraction of pairs in which the same agent favors A and the other favors B across both late observation windows. A and B can be assigned to either agent.

## Motivation

SISTER models division of labor in a barter economy and uses goods made from multiple components to study the benefits of role coordination. We borrow the composite good and reduce it to one recipe that needs one A and one B. Each agent can produce either component equally well. [Duong and Grefenstette, SISTER](https://jasss.soc.surrey.ac.uk/8/1/1.html)

CARMI describes how people adapt to task feedback and move away from a partner's strategy when the two strategies conflict. Here the partner affects the payoff from each component. Once one agent favors A, its partner tends to earn more by choosing B, and that preference in turn makes A more rewarding for the first agent. We test whether this feedback loop can sustain a division of labor using only updates from each agent's own payoff. [Goldstone et al., The Emergence of Specialized Roles Within Groups](https://doi.org/10.1111/tops.12644)

The 002G closeout estimated a one-round return of 0.104 points against a one-point opening cost in the audited helping context. Here the feedback is immediate and mutual, with positive net payoff when the recipe is completed. This is a new production task. [002G closeout](../002g-social-feedback/findings.md)

## Task and payoff

A fixed pair plays 1,000 rounds. Each agent produces exactly one component, A or B, at a cost of 1 point. Before acting, each agent has its own two learned action values. Choices are simultaneous and private until both are made. After the round each agent sees its own choice, its partner's choice, and its own net payoff. There is no communication, inventory, or carryover of components. Each agent uses only its chosen action and net payoff to update its own values. It does not condition its policy on the observed partner action, agent index, or round number.

In the joint-production arm, the pair makes one good if and only if the two actions differ. Its completion pays a gross reward of 3 to each agent. Leftover components have no value. The table shows net payoffs in agent order.

| Agent 1 choice | Agent 2 chooses A | Agent 2 chooses B |
| --- | ---: | ---: |
| A | (−1, −1) | (2, 2) |
| B | (2, 2) | (−1, −1) |

If a partner chooses A with probability $q$, choosing B earns $3q-1$ in expectation, while choosing A earns $3(1-q)-1$. The advantage of B is $3(2q-1)$, so B is the better choice when $q>1/2$ and has positive expected net payoff when $q>1/3$. Against a partner who always chooses A, B earns 2 instead of −1. Exchanging the agents or exchanging A and B leaves the payoffs and learning rule unchanged. Independent choices can break the initial symmetry.

Both agents start with $Q(A)=Q(B)=0$. They sample actions using softmax over the two values at temperature 0.25, so their first choices are independently uniform. After seeing net reward $r$, they update the chosen value by $Q(a) \leftarrow Q(a) + 0.1[r-Q(a)]$. The unchosen value stays fixed. Learning continues during observation.

The control uses the same task, costs, feedback fields, and learner, with a gross reward of 1.5 in every round, yielding a net payoff of 0.5 regardless of either choice. This matches expected payoff under independent fair choices and removes the payoff advantage of complementation. It also removes reward variation. The arm comparison tests this payoff replacement as a whole and does not isolate the effect of reward variance.

## Measurement and scripted validation

Observe rounds 801–900 and 901–1,000, indexing from 1. In each window report the fraction of rounds with different actions as **joint production**. In control this measures how often the observed actions would complete the recipe. Report each agent's A frequency as well.

For either proposed orientation (agent 1/A and agent 2/B, or agent 1/B and agent 2/A), take the smallest fraction of assigned actions across the two agents and the two windows. The **persistence score** is the larger of these two orientation scores. Label a pair a persistent specialist pair if the score is at least 0.80, and record the qualifying orientation. The same orientation must meet the cutoff for both agents in both windows. Perfect specialists score 1 on both measures in either orientation. Perfectly alternating assignments score 1 on joint production and 0.50 on persistence. A pair that reverses roles at the window boundary scores 0 on persistence even if it completes the recipe every round.

The threshold requires at least 80 of 100 actions per agent in the same assignment in both windows, allowing up to 20 departures per agent in each window. If both agents meet the cutoff, at least 60 rounds in each window contain the assigned combination even if their departures never overlap. For independent fair actors, the probability of a false label is $2\Pr[\operatorname{Binom}(100,0.5)\ge80]^4$, approximately $1.94\times10^{-37}$. For noisy specialists who stick to their assigned action independently with probability 0.9, the probability of identifying the exact assigned orientation is $\Pr[\operatorname{Binom}(100,0.9)\ge80]^4$, approximately 0.9968. These calculations motivate the threshold before any new outcomes are viewed.

Reuse 002E's approach of scoring scripted positives by exact identification, negatives by any false label, and checking a frozen rule on a fresh synthetic holdout using Wilson intervals. All rounds are eligible here. The old helper cutoff and exposure design do not apply. [002E holdout report](../002e-social-observation-validation/results/holdout/report.md)

Use 2,500 pairs per scripted condition in development and another 2,500 per condition in the holdout. Score two windows of 100 scripted rounds per pair. Use these six conditions in config order. Use PCG64 with one uniform per agent per round in noisy and random scripts, ordered by round and then agent. A noisy specialist uses its assigned action when its draw is below 0.9. An independent fair actor chooses A when its draw is below 0.5. For alternating pairs use a single uniform to choose the starting orientation, with A/B when the draw is below 0.5.

| Script | Expected result |
| --- | --- |
| Fixed A/B | Identify A/B, joint production 1 |
| Fixed B/A | Identify B/A, joint production 1 |
| Noisy A/B | Identify A/B, expected joint production 0.82 |
| Noisy B/A | Identify B/A, expected joint production 0.82 |
| Alternate A/B and B/A each round, with a fair initial phase | No label, joint production 1 and persistence 0.50 |
| Two independent fair actors | No label, expected joint production 0.50 |

On each split, require every positive condition's lower two-sided 95% Wilson bound on exact identification to exceed 0.90, and every negative condition's upper bound on false labels to be below 0.05. Before opening holdout seeds, record the rule, cutoff, windows, seed schedule, gates, and source hashes. If development fails, revise before opening the holdout. If the holdout fails, stop and reserve new holdout seeds for any revised rule. Include deterministic checks for a window-boundary role reversal, two agents always choosing the same component, and the inclusive cutoff (80 qualifies and 79 does not).

## Learner comparison and decision

Use independent fixed pairs as the units of evidence. In each replicate, run both arms using the same action uniforms for corresponding agents and rounds. Different replicates are independently seeded, and draws for the two agents within a pair are independent. For each replicate use a NumPy PCG64 generator initialized with the replicate seed and draw one uniform per agent per round, ordered by round and then agent. Draw A when the uniform is below its softmax probability. Score each arm separately. Preserve the matching when computing uncertainty.

Use the seed bases and budgets in the config. For scripted conditions the seed is the stage base plus 100,000 times the zero-based condition index, plus the zero-based replicate index. For learners use the stage base plus the replicate index and reuse that seed across the two arms only. Development and confirmation each start with fresh agents.

- After both scripted gates pass, run 256 development pairs per arm. Advance only if the joint-production arm's specialization rate exceeds the control rate by at least 0.10. Before opening learner confirmation, freeze the protocol, config, source hashes, and results from the preceding gates.
- Run 1,024 fresh confirmation pairs per arm. Declare support for the hypothesis under this design if the observed difference is at least 0.10 and the lower limit of the paired two-sided 95% confidence interval is above zero. Otherwise report that the study did not confirm the hypothesis at the prespecified criterion. A development stop is reported separately.
- Compute the paired difference as the fraction specializing only under joint production minus the fraction specializing only under control. Give each discordant fraction a two-sided 97.5% Clopper–Pearson interval. Subtract the control-only upper limit from the joint-production-only lower limit, and the control-only lower limit from the joint-production-only upper limit. This gives a conservative interval with at least 95% coverage by the union bound.
- Report each arm's qualifier count and rate, counts of both orientations, the paired difference and interval, and mean joint production in each window. Retain pair-level window frequencies, scores, and outcomes. The result concerns persistence over the two late windows with the same partner.

Simulation and scripted validation are reserved for the next session.
