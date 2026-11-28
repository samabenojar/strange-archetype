![J4RVIS](j4rvis-logo.svg)

# Experiment 001-memory: excess sustained cross-run recurrence

**Joint decision: not supported.** Quality gate: passed. K > exact holds for 32 of 32 full-model baseline pairs.

The frozen joint prediction fails. At least one contrast has a tail above the test level, or K does not exceed the exact count for every full-model baseline pair. Failing the joint prediction does not falsify emergence and does not establish equivalence with any control.

Valid full-model pairs without a nonidentical match (K equals exact): none. This safeguard is not evidence of nonperiodicity or novelty; raw equality is already unlikely under continuous independent forcing.

## Headline contrasts

Frozen rule: a pair succeeds when S_full minus S_control exceeds the effect margin 0.0200 (strict). A contrast supports the joint claim when its one-sided exact tail at p = 1/2 is at or below the test level 0.050. Wilson intervals are descriptive, not simultaneous, and not part of the decision.

| Control | Median paired difference | Successful pairs | One-sided tail | Success proportion | 95% Wilson interval | Missing pairs |
|---|---|---|---|---|---|---|
| Linear | -0.0119 | 0 of 32 | 1 | 0.000 | [0.000, 0.107] | none |
| Ablated (b = 0) | -0.0009 | 0 of 32 | 1 | 0.000 | [0.000, 0.107] | none |
| Shuffle | +0.0024 | 0 of 32 | 1 | 0.000 | [0.000, 0.107] | none |
| IAAFT | -0.0005 | 0 of 32 | 1 | 0.000 | [0.000, 0.107] | none |

Aggregates are null where the set of valid pairs is incomplete. The denominator is always the configured pair count.

## Quality gate: IAAFT surrogates

- Gate passed: yes. Threshold: 0.050.
- Invalid baseline analyses: none.
- Finite errors: 64 of 64; 0 missing or nonfinite.
- Median of 64 finite errors: 0.01551. Maximum of 64 finite errors: 0.02190.
- Errors above threshold: 0.
A low error is an approximate circular-spectrum match, not proof of a general linear null. The stopping rule is a fixed point or the iteration cap, not spectral success.

| Pair | Member | IAAFT error | Iterations | Reason |
|---|---|---|---|---|
| 0 | 0 | 0.01561 | 20 | none |
| 0 | 1 | 0.01553 | 27 | none |
| 1 | 0 | 0.01615 | 23 | none |
| 1 | 1 | 0.01611 | 18 | none |
| 2 | 0 | 0.01627 | 36 | none |
| 2 | 1 | 0.01254 | 32 | none |
| 3 | 0 | 0.01265 | 19 | none |
| 3 | 1 | 0.01874 | 25 | none |
| 4 | 0 | 0.01530 | 14 | none |
| 4 | 1 | 0.01558 | 18 | none |
| 5 | 0 | 0.01726 | 18 | none |
| 5 | 1 | 0.01302 | 21 | none |
| 6 | 0 | 0.01266 | 20 | none |
| 6 | 1 | 0.02021 | 32 | none |
| 7 | 0 | 0.01507 | 23 | none |
| 7 | 1 | 0.01662 | 22 | none |
| 8 | 0 | 0.01450 | 19 | none |
| 8 | 1 | 0.01711 | 36 | none |
| 9 | 0 | 0.01424 | 24 | none |
| 9 | 1 | 0.01676 | 21 | none |
| 10 | 0 | 0.01395 | 28 | none |
| 10 | 1 | 0.01582 | 24 | none |
| 11 | 0 | 0.01510 | 27 | none |
| 11 | 1 | 0.01347 | 23 | none |
| 12 | 0 | 0.01587 | 25 | none |
| 12 | 1 | 0.01551 | 23 | none |
| 13 | 0 | 0.01544 | 23 | none |
| 13 | 1 | 0.01255 | 17 | none |
| 14 | 0 | 0.01578 | 24 | none |
| 14 | 1 | 0.01913 | 28 | none |
| 15 | 0 | 0.01480 | 22 | none |
| 15 | 1 | 0.01305 | 22 | none |
| 16 | 0 | 0.01531 | 16 | none |
| 16 | 1 | 0.01312 | 21 | none |
| 17 | 0 | 0.01836 | 22 | none |
| 17 | 1 | 0.01366 | 19 | none |
| 18 | 0 | 0.01663 | 31 | none |
| 18 | 1 | 0.01334 | 18 | none |
| 19 | 0 | 0.01298 | 24 | none |
| 19 | 1 | 0.01352 | 22 | none |
| 20 | 0 | 0.01705 | 22 | none |
| 20 | 1 | 0.01690 | 25 | none |
| 21 | 0 | 0.01768 | 19 | none |
| 21 | 1 | 0.01802 | 32 | none |
| 22 | 0 | 0.01469 | 38 | none |
| 22 | 1 | 0.01320 | 21 | none |
| 23 | 0 | 0.02021 | 28 | none |
| 23 | 1 | 0.01604 | 44 | none |
| 24 | 0 | 0.02190 | 25 | none |
| 24 | 1 | 0.01374 | 15 | none |
| 25 | 0 | 0.01322 | 22 | none |
| 25 | 1 | 0.01672 | 27 | none |
| 26 | 0 | 0.01552 | 17 | none |
| 26 | 1 | 0.01563 | 23 | none |
| 27 | 0 | 0.01332 | 25 | none |
| 27 | 1 | 0.02004 | 16 | none |
| 28 | 0 | 0.01780 | 33 | none |
| 28 | 1 | 0.01551 | 23 | none |
| 29 | 0 | 0.01462 | 20 | none |
| 29 | 1 | 0.01433 | 27 | none |
| 30 | 0 | 0.01486 | 20 | none |
| 30 | 1 | 0.02148 | 23 | none |
| 31 | 0 | 0.01731 | 19 | none |
| 31 | 1 | 0.01448 | 25 | none |

## Pair-level results (baseline)

| Pair | S full | S linear | S ablated | S shuffle | S IAAFT | K > exact (full) |
|---|---|---|---|---|---|---|
| 0 | 0.0039 | 0.0133 | 0.0031 | 0.0015 | 0.0028 | yes |
| 1 | 0.0026 | 0.0141 | 0.0016 | 0.0003 | 0.0031 | yes |
| 2 | 0.0033 | 0.0195 | 0.0038 | 0.0005 | 0.0049 | yes |
| 3 | 0.0029 | 0.0182 | 0.0044 | 0.0015 | 0.0033 | yes |
| 4 | 0.0034 | 0.0212 | 0.0039 | 0.0015 | 0.0023 | yes |
| 5 | 0.0043 | 0.0188 | 0.0041 | 0.0010 | 0.0046 | yes |
| 6 | 0.0047 | 0.0110 | 0.0036 | 0.0005 | 0.0048 | yes |
| 7 | 0.0038 | 0.0164 | 0.0054 | 0.0010 | 0.0057 | yes |
| 8 | 0.0028 | 0.0118 | 0.0038 | 0.0005 | 0.0044 | yes |
| 9 | 0.0038 | 0.0215 | 0.0026 | 0.0008 | 0.0049 | yes |
| 10 | 0.0026 | 0.0173 | 0.0047 | 0.0011 | 0.0043 | yes |
| 11 | 0.0039 | 0.0136 | 0.0036 | 0.0018 | 0.0048 | yes |
| 12 | 0.0039 | 0.0164 | 0.0038 | 0.0008 | 0.0041 | yes |
| 13 | 0.0023 | 0.0144 | 0.0033 | 0.0002 | 0.0015 | yes |
| 14 | 0.0025 | 0.0098 | 0.0041 | 0.0003 | 0.0043 | yes |
| 15 | 0.0043 | 0.0185 | 0.0053 | 0.0015 | 0.0039 | yes |
| 16 | 0.0026 | 0.0110 | 0.0034 | 0.0003 | 0.0034 | yes |
| 17 | 0.0033 | 0.0139 | 0.0043 | 0.0003 | 0.0031 | yes |
| 18 | 0.0033 | 0.0205 | 0.0049 | 0.0013 | 0.0028 | yes |
| 19 | 0.0028 | 0.0144 | 0.0028 | 0.0011 | 0.0033 | yes |
| 20 | 0.0041 | 0.0139 | 0.0033 | 0.0015 | 0.0025 | yes |
| 21 | 0.0036 | 0.0220 | 0.0038 | 0.0007 | 0.0030 | yes |
| 22 | 0.0031 | 0.0121 | 0.0041 | 0.0007 | 0.0051 | yes |
| 23 | 0.0015 | 0.0100 | 0.0028 | 0.0010 | 0.0028 | yes |
| 24 | 0.0043 | 0.0256 | 0.0031 | 0.0003 | 0.0046 | yes |
| 25 | 0.0038 | 0.0146 | 0.0036 | 0.0007 | 0.0018 | yes |
| 26 | 0.0041 | 0.0222 | 0.0039 | 0.0013 | 0.0033 | yes |
| 27 | 0.0023 | 0.0113 | 0.0044 | 0.0008 | 0.0043 | yes |
| 28 | 0.0030 | 0.0139 | 0.0043 | 0.0011 | 0.0041 | yes |
| 29 | 0.0026 | 0.0148 | 0.0038 | 0.0008 | 0.0034 | yes |
| 30 | 0.0030 | 0.0225 | 0.0039 | 0.0008 | 0.0038 | yes |
| 31 | 0.0038 | 0.0151 | 0.0053 | 0.0005 | 0.0054 | yes |

Pair-level differences, S_full minus S_control, with the frozen rule applied in exact integer arithmetic:

| Pair | Linear | Ablated | Shuffle | IAAFT |
|---|---|---|---|---|
| 0 | -0.0094 (fail) | +0.0008 (fail) | +0.0025 (fail) | +0.0011 (fail) |
| 1 | -0.0115 (fail) | +0.0010 (fail) | +0.0023 (fail) | -0.0005 (fail) |
| 2 | -0.0162 (fail) | -0.0005 (fail) | +0.0028 (fail) | -0.0016 (fail) |
| 3 | -0.0152 (fail) | -0.0015 (fail) | +0.0015 (fail) | -0.0003 (fail) |
| 4 | -0.0177 (fail) | -0.0005 (fail) | +0.0020 (fail) | +0.0011 (fail) |
| 5 | -0.0146 (fail) | +0.0002 (fail) | +0.0033 (fail) | -0.0003 (fail) |
| 6 | -0.0062 (fail) | +0.0011 (fail) | +0.0043 (fail) | -0.0000 (fail) |
| 7 | -0.0126 (fail) | -0.0016 (fail) | +0.0028 (fail) | -0.0020 (fail) |
| 8 | -0.0090 (fail) | -0.0010 (fail) | +0.0023 (fail) | -0.0016 (fail) |
| 9 | -0.0177 (fail) | +0.0011 (fail) | +0.0029 (fail) | -0.0012 (fail) |
| 10 | -0.0147 (fail) | -0.0021 (fail) | +0.0015 (fail) | -0.0016 (fail) |
| 11 | -0.0097 (fail) | +0.0003 (fail) | +0.0021 (fail) | -0.0008 (fail) |
| 12 | -0.0125 (fail) | +0.0002 (fail) | +0.0031 (fail) | -0.0002 (fail) |
| 13 | -0.0121 (fail) | -0.0010 (fail) | +0.0021 (fail) | +0.0008 (fail) |
| 14 | -0.0074 (fail) | -0.0016 (fail) | +0.0021 (fail) | -0.0018 (fail) |
| 15 | -0.0143 (fail) | -0.0010 (fail) | +0.0028 (fail) | +0.0003 (fail) |
| 16 | -0.0083 (fail) | -0.0008 (fail) | +0.0023 (fail) | -0.0008 (fail) |
| 17 | -0.0107 (fail) | -0.0010 (fail) | +0.0030 (fail) | +0.0002 (fail) |
| 18 | -0.0172 (fail) | -0.0016 (fail) | +0.0020 (fail) | +0.0005 (fail) |
| 19 | -0.0116 (fail) | +0.0000 (fail) | +0.0016 (fail) | -0.0005 (fail) |
| 20 | -0.0098 (fail) | +0.0008 (fail) | +0.0026 (fail) | +0.0016 (fail) |
| 21 | -0.0184 (fail) | -0.0002 (fail) | +0.0030 (fail) | +0.0007 (fail) |
| 22 | -0.0090 (fail) | -0.0010 (fail) | +0.0025 (fail) | -0.0020 (fail) |
| 23 | -0.0085 (fail) | -0.0013 (fail) | +0.0005 (fail) | -0.0013 (fail) |
| 24 | -0.0213 (fail) | +0.0012 (fail) | +0.0039 (fail) | -0.0003 (fail) |
| 25 | -0.0108 (fail) | +0.0002 (fail) | +0.0031 (fail) | +0.0020 (fail) |
| 26 | -0.0181 (fail) | +0.0002 (fail) | +0.0028 (fail) | +0.0008 (fail) |
| 27 | -0.0090 (fail) | -0.0021 (fail) | +0.0015 (fail) | -0.0020 (fail) |
| 28 | -0.0110 (fail) | -0.0013 (fail) | +0.0018 (fail) | -0.0011 (fail) |
| 29 | -0.0121 (fail) | -0.0011 (fail) | +0.0018 (fail) | -0.0008 (fail) |
| 30 | -0.0195 (fail) | -0.0010 (fail) | +0.0021 (fail) | -0.0008 (fail) |
| 31 | -0.0113 (fail) | -0.0015 (fail) | +0.0033 (fail) | -0.0016 (fail) |

## Descriptive sensitivity: full minus linear

Each cell is the median over the configured pairs. No cell is tested, and no cell substitutes for the baseline.

| sigma \ g | 0.75 | 0.95 | 1.05 |
|---|---|---|---|
| 0.15 | -0.0007 | -0.0060 | -0.0359 |
| 0.5 | -0.0023 | -0.0119 (baseline) | -0.0458 |
| 0.9 | -0.0033 | -0.0130 | -0.0461 |

## Interpretation

Generated trajectories come from forcing one update with independent Gaussian innovations. The update, feedback sign, memory timescale, gain and forcing scale are imposed rules, not discovered ones. The four controls are the comparisons this run can speak to.

```text
e[t]   = sigma * z[t]
u[t]   = g*x[t] - b*h[t] + e[t]
x[t+1] = tanh(u[t])  (linear control: u[t])
h[t+1] = (1-alpha)*h[t] + alpha*x[t]
```

Baseline: g = 0.95, b = 0.6, alpha = 0.15, sigma = 0.5. Both updates read the old state. The memory weights decay geometrically; tanh saturates and keeps x bounded, and h is a convex combination of bounded states in the nonlinear model. Burn-in is not evidence of stationarity. Linear stability does not preclude oscillatory autocorrelation.
The test targets the proportion of independent pairs exceeding the margin, not the mean effect. Nonsignificance can be uninformative about modest effects.

Limits that apply to every decision:

- A win over shuffle alone is compatible with ordinary serial dependence. Shuffling removes all serial order, so beating it does not separate persistence from other structure.
- A tie with linear or IAAFT is no detected added value against that control on this metric.
- A low IAAFT error is an approximate circular-spectrum match, not proof of a general linear null.
- Failing the joint prediction does not falsify emergence or establish equivalence.
- No inference about chaos, strange attractors, basins, metastability, scale invariance or order parameters is drawn. Divergence under different forcing is not deterministic sensitivity, and no chaos diagnostic is run in this milestone.
- A positive result, if any, concerns trajectory organisation under imposed rules. It does not show spontaneous discovery of the rules, archetypal emergence or anything about human populations.
- The four-step observable is a close first step that continues through a four-sample window. Ordinary serial dependence can produce it.

Separate conceptual milestone, not tested here: whether recurring sequences form reproducible higher-order structures on held-out runs, against controls that preserve local persistence. Four-step matches alone do not establish meaningful organisation, and support here would not justify calling the next stage an archetype model.

## Context and references

- Cross-recurrence analysis is described in [cross-recurrence](https://arxiv.org/abs/physics/0201061). [Surrogate methods](https://arxiv.org/abs/chao-dyn/9909041) describe the null-model family. Neither source validates the operational thresholds used here (epsilon, length, margin and test level).
- [Empirical developmental constraints](https://www.sciencedirect.com/science/article/pii/S0163638384800077) are measured claims in their own literature. This model is an analogy to them, and this run does not test them.
- [Jung, CW 9i, paras 153-155](https://jungiancenter.org/wp-content/uploads/2023/09/vol-9-part-1-four-archetypes-the-collected-works-of-c-g-jung.pdf) separates form from representation. This run bears only on regularity in trajectory organisation under imposed rules. It gives no empirical proof of that distinction.
- Campbell's narrative categories, predictive processing, embodiment and human inheritance versus transmission are not measured. The detector sees no story. Testing human claims needs external held-out data and competing genre, contact and ancestry explanations.

## Figures

- [trajectories.png](trajectories.png): both members of baseline pair 0, aligned arriving e, x, h and x-h path.
- [recurrence.png](recurrence.png): pair 0 start-pair codes for the full model and four controls on identical axes, with the first nonidentical matched full-model window.
- [sensitivity.png](sensitivity.png): descriptive median difference across all configured gain and sigma cells.
