# Complementary-role flexibility and specialization

Does training under frequent changes in demand reduce the failures a focal
learner incurs at the next reversal? How much production does it give up if
demand stays stable? Use the original [specialization task](../complementary-role-specialization/protocol.md)
and learner with one scripted partner. The [partner-swap study](../complementary-role-partner-swap/findings.md)
studied mutual adaptation after a change of partner. In the unmerged
`research/role-history-and-switching` findings at `8de22cf`, switching partly
followed transplanted values. Swapping the full vectors changed the late
switch outcome in 30.75% of matched continuations. This motivates testing
whether a single learner's response to demand follows its terminal values.

## Training histories

The focal makes A or B simultaneously with the same scripted partner in every
round. Net reward is +2 for different actions and −1 for identical actions.
Initialize both values to zero, sample from a two-action softmax at temperature
0.25, and update only the chosen value with step size 0.1 from its own reward.
The learner receives no cues about the partner, the regime, or the schedule.
The script takes the component opposite the favored focal role with
probability 0.9 independently each round.

Every training history has 800 rounds, 400 favoring A and 400 favoring B.
Even-indexed blocks end favoring A and odd-indexed blocks end favoring B. The
alternating schedules start by favoring the opposite role. This mirrors the
roles and action labels across equal numbers of independent blocks. Within
each block train fresh copies from the same initial state with shared focal
uniforms and reliability draws. Every alternating history divides its two
400-round budgets into `400 / m` regimes per role, where `m` is the nominal
length. For matched endpoints reserve the last favored regime at length
`L`, spreading the remaining budget over the other regimes for that role.
For natural endpoints spread the full 400 rounds across each role's regimes.
The budget base lengths differ by at most one round before jitter. Randomly
permute signed offsets in pairs `(+x, -x)`, drawing each integer `x` uniformly
from zero through one third of `m` rounded down, and add a zero for an odd
number of variable regimes. Base lengths are also randomly permuted. This
preserves exact exposure while randomizing the transition times. The final
matched regime follows an opposite regime, so its uninterrupted duration is
exactly `L`. Both endpoint versions have 800 rounds and share the random
quantiles for the learner and partner.

The shuffled diagnostic is a uniform round-level permutation of the 800
favored-role labels conditional on the natural endpoint, or of the prefix
before the fixed final run conditional on its preceding round being
opposite. The balance and final-role constraints introduce some dependence,
and the held-out continuation remains stable by construction. Frequent
changes in the shuffled prefix offer no sustained cue to the next role.
The diagnostic tests the interpretation of low commitment and feedback
recovery, without treating this cue-free learner as able to predict a
randomly shuffled round from earlier rounds.

Each PCG64 stream uses SeedSequence([stage seed, block index, purpose]).
Purpose 0 generates training choice draws, 1 training reliability, 2 challenge
choice, 3 challenge reliability, and 10/11/12 the schedules for slow, fast,
and shuffled. For each schedule stream generate matched first, then natural.
The same development blocks are reused across candidate settings. Development
and confirmation use disjoint stage seeds. No trained state is excluded.

## Held-out challenges and state interventions

At each endpoint save both action values in A/B order. Copy each state into
two 200-round challenges. The script stays in its terminal training regime
or immediately favors the opposite focal role, consistently for all 200
rounds. Hold partner actions and focal choice uniforms identical across
histories within each challenge. Across unchanged and reversal challenges
use the same reliability and choice uniforms. One draw stream per donor block
is sufficient because the two challenges and all copies remain paired.

The primary outcome is the slow-minus-fast difference in reversal failures in
rounds 1–25 at matched endpoints. The companion outcome is the fast-minus-slow
difference in failures in rounds 1–25 without a reversal. Report natural
endpoints and shuffled contrasts separately. Report the first choice's
agreement with the newly favored role and first production separately from
failures in rounds 2–25. Report each round's production and means for
rounds 151–200, training-wide production and proficiency in the last eight
training rounds. Report the training-wide match to the favored action and
per-round challenge choice of the favored action.

For each history report the terminal favored value minus the other value, the
absolute gap between the two values, and their average level. Report paired
contrasts. The absolute gap, added as a descriptive readout after development,
measures separation regardless of which action the learner favors. The
development gate uses the signed gap as originally specified.
Swap the whole vectors between slow and fast resident copies and replay with
their identical partner actions and choice draws. Require identical choices,
rewards, and post-update value trajectories to the matching source-state
trial, including an exact same-state replay. There is no further history
state in the model. The transplant tests implementation-level state
sufficiency and does not distinguish which value carries the effect.
For diagnosis only, also compute a fixed-policy replay from each start
vector using the same draws without updating values. Compare production in
rounds 2–25 and 151–200 to the ordinary learner. This separates continuing to
sample both actions from feedback-driven recovery after the first choice.

## Development and confirmation

Run the candidates in config order in development, using the same 128 matched
blocks throughout. Select the first candidate whose matched slow reversal
averages 5–22 failures, whose slow and fast late production in both
challenges is at least 0.82, and whose slow and fast final-eight-round
training production is at least 0.55. Require an absolute paired mean gap
difference of at least 0.15 or absolute paired mean level difference of at
least 0.10 at matched endpoints between fast and slow. Assess all candidates
and report their checks. No selection depends on the observed direction or
size of the reversal benefit or unchanged cost. If no candidate passes,
report the development stop and keep confirmation unopened.

Freeze the selected schedule, challenge definitions, development hashes,
source hashes, and config in Git before confirmation. Use 768 fresh blocks.
Within each terminal-role stratum resample whole blocks with replacement
10,000 times, keeping all histories, challenges, endpoints, and replays
together and weighting both strata equally. Use seed 392000. Report two-sided
pointwise 95% percentile intervals for the paired effects, with no claim of
simultaneous coverage. A practically useful benefit requires the lower
bound above one fewer failure out of 25. An acceptable unchanged cost
requires the upper bound below one extra failure out of 25. State separately
when each interval crosses its margin or lies entirely on the other side.
Treat remaining comparisons as descriptive. Report exact replay agreement
and any failed runs, with no substitutions or budget changes.
