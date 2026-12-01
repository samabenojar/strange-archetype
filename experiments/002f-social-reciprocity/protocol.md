# Experiment 002F — Learned reciprocity feasibility pilot

Test whether identical agents develop repeatable helping behavior when their peers can return help. Compare direct returns with a shuffled-return control. The [002E freeze](../002e-social-observation-validation/results/develop/freeze.json) supplies the observation design and cutoff. This pilot measures development outcomes and has no confirmation cohort.

## Learning

In each of 256 populations, assign four of eight actors uniformly to each familiar route. In the second layout reverse familiarity on both routes and retain the learned action tables. Use 64 blocks of 16 rounds in each layout. Choose one route uniformly per block. With probability 4/7 pair the two experience groups by a uniform bijection. Otherwise pair uniformly within each group. Hold pairs fixed during the block.

Each round, all actors choose whether to open for their assigned partner. Opening costs one turn. Use the existing five-turn travel replay with no private shortcuts. Draw one distance uniformly from 2 to 4 and traffic uniformly from 0 to 1 for the round. Draw one detour from 1 to 5 for novice receivers and one from 1 to 3 for experienced receivers. Both arms share the layout, pairing, travel, and action random draws. For direct returns, deliver the assigned partner's opening. For shuffled returns, reassign incoming openings each round by a uniform allowed permutation within each own and partner experience group. Exclude the receiver and its assigned partner as sources.

Every actor starts with zero action values for both actions. Index the values by own route experience, peer route experience, traffic, and whether the actor observed an incoming opening the previous round. Reset the opening flag to false at each block boundary. Opening log odds equal log(0.2/0.8) plus the open value minus the closed value. Make all current choices before updating preceding decisions. Update each preceding value with learning rate 0.1 toward five points for arriving in the current round minus one point if the preceding action opened. The final choice of each block receives no subsequent feedback.

## Probes and analysis

Save policies after each layout. For each actor per layout sample 104 matched contexts uniformly with replacement from the 21 eligible distance, traffic, and detour combinations with zero private shortcut. Eligibility requires opening to make the peer arrive within five turns when closing would miss the horizon, and to cost the actor a turn. Use all four experience cells per context, with uniformly sampled qualifying peers other than the actor. Share probes and action draws across arms. Probe fresh encounters with the prior-opening flag set to false and keep policies fixed.

Before running the learners, use this acquisition and scoring pipeline on 2,500 fresh populations in each of the seven scripted 002E conditions. Require the 95% Wilson lower bound for exact identification to reach 90% in each positive and the upper bound for any label to stay at or below 5% in each negative. Close the pilot if any gate fails.

Label an actor if the smaller of its pooled target-minus-familiar/experienced and target-minus-unfamiliar/novice opening-rate gaps strictly exceeds 0.125 and it helps at least two distinct novice peers in each layout. Report any pooled label and the rate at which the same actor meets the gap and peer criteria in both windows scored separately. Compare arms using 95% percentile intervals from 10,000 paired population bootstrap samples. Also report exact policy probabilities averaged over the scheduled probe contexts for both values of the prior-opening flag. An apparent arm difference is development evidence for this simulation and probe design.

Run from the repository root with a fresh destination.

```sh
uv run python -m archetypal_dynamics.social_reciprocity \
    --config experiments/002f-social-reciprocity/config.json \
    --out /tmp/002f-social-reciprocity
```

The archive contains the configuration, protocol, source hashes, scripted counts, report, policy snapshots, and actor-level pooled and window scores. The compressed arrays use arm order direct then shuffled and cell order unfamiliar/experienced, unfamiliar/novice, familiar/experienced, familiar/novice. Policy tables index arm, population, window, actor, four state inputs in the order described above, then action (closed, opened). Exact probability arrays index arm, prior-opening flag, window, population, actor, and cell.
