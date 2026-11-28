# Experiment 001-memory: protocol (frozen before any trajectory is generated)

## Question

Do independently forced trajectories under one fixed update show more sustained
cross-run recurrence than four specified controls?

## Observable

A close first step that continues through a four-sample window. Two retained
series A and B are mapped to empirical midrank quantiles. A start pair (i, j) is
"close" when |qA[i] - qB[j]| <= epsilon. D counts close starts. K counts starts
close at every offset 0..length-1. S = K / D. Ordinary serial dependence can
produce a high S; this observable does not isolate anything beyond it.

## Imposed governing rules versus generated trajectories

Imposed (not discovered): the update below, its feedback sign (b >= 0 subtracts
memory), memory timescale (alpha), gain g, and forcing scale sigma.

Generated: the trajectories x, h produced by forcing the update with independent
Gaussian innovations.

    u[t]   = g*x[t] - b*h[t] + sigma*z[t]
    x[t+1] = tanh(u[t])                  (linear control: u[t])
    h[t+1] = (1-alpha)*h[t] + alpha*x[t]

Both right-hand sides read the old state. h[t] = (1-alpha)^t h[0] +
alpha times the sum of (1-alpha)^(t-1-j) x[j] for j = 0 .. t-1.
The imposed alpha sets the decay of the contribution from prior x. tanh
saturates and bounds x on [-1, 1]; h stays in [-1, 1] in the nonlinear model
because its update is a convex combination of bounded states. The equations
do not adapt their own architecture.

## Design

- 32 pairs, two members each, independently seeded
  (PCG64 of SeedSequence([seed, pair, member, stream]); stream 0 = x0,h0 uniform
  on [-1,1]; 1 = innovations z; 2 = shuffle of retained x; 3 = IAAFT start).
- burn = 128 transitions discarded, 256 arriving states analysed
  (indices burn+1 .. burn+samples). Burn-in is not a stationarity proof.
- x0, h0, z are reused across parameter cells and mechanisms within a member,
  never across members or pairs.
- Baseline cell: g = 0.95, sigma = 0.5. Sensitivity grid g in {0.75,0.95,1.05}
  by sigma in {0.15,0.5,0.9}, descriptive only.
- Require linear spectral radius < 1 at every configured gain. Stability does
  not preclude oscillatory autocorrelation. Report the median paired full-minus-
  linear difference per cell; any invalid pair makes that cell missing. No
  cellwise tests or substitution for baseline.

## Controls (per baseline pair, each compared to the full model)

1. Linear: identity response (no tanh), memory kept, same forcing.
2. Ablated: tanh with b = 0 (h computed, not fed back).
3. Shuffle: each retained full-model x independently shuffled.
4. IAAFT: iterative amplitude-adjusted Fourier surrogate of each retained x.

No h is invented for the stochastic controls.

## Decision rule

Per pair and control: delta = S_full - S_control; success iff delta >
effect_margin (0.02), strictly, evaluated in exact integer arithmetic. For each
control, k = number of successful pairs of 32. One-sided exact binomial tail
at p = 1/2: sum_{j>=k}^{32} C(32,j) / 2^32. This tests whether a majority of
pairs exceed the margin, not whether the mean effect is positive.

Report each success proportion with a two-sided 95% Wilson score interval
(z = 1.959963984540054). These intervals are descriptive, not simultaneous
and not part of the decision. With 32 pairs at least 22 successes are needed
per contrast. A failed test can be uninformative about modest effects.

Quality gate: any invalid baseline analysis, any missing or nonfinite IAAFT
spectrum error, or any error above iaaft_max_error (0.05) among the 64
baseline surrogates gives `inconclusive`.

Otherwise `supported` requires all four tails <= 0.05 and K > exact for every
full-model baseline pair; else `not supported`. Components carry no independent
positive claims. An invalid contrast leaves its aggregate null; the denominator
is never shrunk.

The K > exact clause is a safeguard against counting only identical windows,
not substantive evidence of nonperiodicity or novelty: exact equality is
already unlikely under continuous independent forcing.

## Separate conceptual milestone

Test whether recurring sequences form reproducible higher-order structures
on held-out runs, against controls that preserve local persistence. Four-step
matches alone do not establish meaningful organisation, and support here would
not justify calling the next stage an archetype model.

## Interpretation limits

- A win over shuffle alone is compatible with ordinary serial dependence.
- A tie with linear or IAAFT is no detected added value against that control on
  this metric.
- Low IAAFT error is an approximate circular-spectrum match, not proof of a
  general linear null.
- Failing the joint prediction does not falsify emergence or establish
  equivalence.
- No inference about chaos, strange attractors, basins, metastability, scale
  invariance or order parameters. Divergence under different forcing is not
  deterministic sensitivity.
- Positive results concern trajectory organisation under imposed rules, not
  spontaneous discovery of the rules, archetypal emergence, or human populations.
- Campbell's narrative categories, predictive processing, embodiment and human
  inheritance versus transmission are not measured; the detector sees no story.
  Testing human claims needs external held-out data and competing genre, contact
  and ancestry explanations.

## References (context, not validation of these thresholds)

- Cross-recurrence: https://arxiv.org/abs/physics/0201061
- Surrogate methods: https://arxiv.org/abs/chao-dyn/9909041
- Empirical developmental constraints (distinct from analogy):
  https://www.sciencedirect.com/science/article/pii/S0163638384800077
- Jung, CW 9i paras 153-155 (form versus representation, not empirical proof):
  https://jungiancenter.org/wp-content/uploads/2023/09/vol-9-part-1-four-archetypes-the-collected-works-of-c-g-jung.pdf

No post hoc cell selection, calibration, or redrawing.
