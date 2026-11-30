# Experiment 002G — Feedback and credit in learned reciprocity

002F produced no repeat qualifiers in either arm. Start with the original learner and paired direct and shuffled returns. Keep the 002E fresh-encounter design, 104 eligible contexts per actor per window, strict 0.125 cutoff, and distinct-peer requirement. In each transition with a next round, audit one rotating actor per population. Fix the next round's context and return assignment. Intervene on the actor's preceding opening. Compute exact next-round return-opening probabilities under opening and closing, accounting for the return source's history flag and any update affected by the preceding arrival. The next-round arrival probability difference equals this return difference when arrival requires help and zero otherwise. Report both effects and their net credit value after charging the one-turn cost. Compare the net reward contrast with the original learner's open-minus-close value at the audited state before the action. Report all transitions, the familiar actor/novice peer subset, and that subset restricted to occasions when the outgoing opening would change the actual recipient’s arrival.

## Development gate

Test one change only if, among direct-arm familiar-actor/novice-peer transitions, subtracting the arrival payoff available with the gate closed reduces within-state and action reward variance by at least 25% and the absolute mean discrepancy between stored and causal credit is at least 0.10 payoff points. Define within-state and action variance by pooling transitions within the preceding traffic, history flag, and observed action cells, then weighting cell variances by their counts. This tests for noisy or poorly tracked credit. The single candidate subtracts the five-point closed-gate arrival payoff from each learner update. The incentive contrast for the focal opening at a fixed transition stays the same because its closed-gate arrival is fixed. This targets feedback noise and cannot make a negative expected contrast profitable by itself.

Use 256 fresh paired development populations for the candidate comparison and rerun the original learner on those exact exogenous draws. Probe both arms and both learners using common matched encounters and action uniforms. Report sampled pooled labels, sampled repeat qualifiers, and maximum across actors of the smaller exact fresh-policy contrast across both windows, using the scheduled contexts. The exact contrast excludes sampled peer help counts and is descriptive. Count a repeat when the same actor qualifies in both separately scored windows.

## Advancement

The minimum worthwhile improvement is five percentage points in repeat-qualifier prevalence for candidate direct returns over each of candidate shuffled returns and original direct returns. Open confirmation only if both development point differences reach five points, both conservative lower bounds exceed zero, and the candidate direct arm improves the mean exact maximum repeat contrast over both comparators. Form each lower bound from the Wilson lower limit on direct-only pairs minus the upper limit on comparator-only pairs. Use one-sided tail probability 0.0125 per limit for nominal joint coverage of the four limits. Before opening either confirmation stream, archive the selected candidate, protocol and source hashes, sample size of 1,024 paired populations, minimum effect, and decision rule in the development freeze. Confirmation passes only if both frozen lower bounds strictly exceed five points. Stop on any failed gate and report which cohorts were opened.

Run the development stage first. Run confirmation using the same output parent only after a development pass.

```sh
uv run python -m archetypal_dynamics.social_feedback develop \
    --config experiments/002g-social-feedback/config.json --out /tmp/002g-social-feedback
uv run python -m archetypal_dynamics.social_feedback confirm \
    --config experiments/002g-social-feedback/config.json --out /tmp/002g-social-feedback
```

The diagnostic transition array is ordered by return arm, transition within the run, population, and field. Fields are target-cell membership, prior traffic, prior incoming flag, prior opening, forced-close and forced-open return probabilities, arrival gain, stored action-value gap, observed reward, centered observed reward, and effective outgoing help opportunity. Snapshots and probe arrays follow the 002F conventions. The exact-gap summary takes the smaller of the two target-versus-control gaps per window, the smaller window value per actor, then the largest actor value per population.
