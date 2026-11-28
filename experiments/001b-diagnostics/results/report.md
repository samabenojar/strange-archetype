![J4RVIS logo](j4rvis-logo.svg)

# Milestone 1B diagnostics

**Recommendation.** Recommend against agent-based Milestone 2. All four benchmark criteria pass and the tested mechanism is not supported, so the tested mechanism is the more likely bottleneck.

**Measurement.** four of four benchmark criteria supported. **Mechanism.** unsupported.

Run: 24 pairs of two members per group, burn-in 128, 384 retained samples, seed 918271. Protocol, measurement audit and configuration are archived beside this report: [protocol.md](protocol.md), [measurement-audit.md](measurement-audit.md) and [config.json](config.json).

## Frozen criteria

Positive checks require at least 19 successes out of 24 pairs. For absolute false-positive checks, at most five are allowed. Wilson 95% intervals describe the success counts and are descriptive only.

| Criterion | Status | Frozen rule |
|---|---|---|
| Periodic recurrence | supported | Sustained recurrence S for sine and for cycle each exceed S for IID, paired by pair. |
| Nonlinear recurrence | supported | S for chaotic exceeds its phase surrogate in at least 19 pairs. IID and AR(1) each fall short of 19 against their own phase null. |
| Autocorrelation repetition | supported | Peak ACF above 0.9 for sine and for cycle, each in at least 19 pairs. IID and AR(1) each show at most five pairs above 0.9. |
| Nonlinear prediction gain | supported | Chaotic G above 0.05 and G minus phase G above 0.05 in the same 19 or more pairs. False positives (G above 0.05) for IID, AR(1) and sine at most five each. The sine floor is an expected non-detection and is reported separately. |
| Mechanism (baseline) | unsupported | Baseline G(full) above 0.05 and G(full) minus G(control) above 0.05 in at least 19 pairs, against linear, ablated (b = 0) and IAAFT controls. Interpreted only if prediction_nonlinear is supported. |

### Periodic recurrence

| Check | Successes | Wilson 95% | Median | Reason |
|---|---|---|---|---|
| sine | 24/24 | [0.862, 1.000] | 0.420 | n/a |
| logistic_cycle | 24/24 | [0.862, 1.000] | 0.999 | n/a |

### Nonlinear recurrence

| Check | Successes | Wilson 95% | Median | Reason |
|---|---|---|---|---|
| logistic_chaotic | 24/24 | [0.862, 1.000] | 0.134 | n/a |
| iid | 14/24 | [0.388, 0.755] | 0.000 | n/a |
| ar1 | 12/24 | [0.314, 0.686] | 0.000 | n/a |

### Autocorrelation repetition

| Check | Successes | Wilson 95% | Median | Reason |
|---|---|---|---|---|
| sine | 24/24 | [0.862, 1.000] | 1.000 | n/a |
| logistic_cycle | 24/24 | [0.862, 1.000] | 1.000 | n/a |
| iid | 0/24 | [0.000, 0.138] | 0.097 | n/a |
| ar1 | 0/24 | [0.000, 0.138] | 0.380 | n/a |

### Nonlinear prediction gain

| Check | Successes | Wilson 95% | Median | Reason |
|---|---|---|---|---|
| logistic_chaotic | 24/24 | [0.862, 1.000] | 1.000 | n/a |
| iid | 0/24 | [0.000, 0.138] | -0.054 | n/a |
| ar1 | 0/24 | [0.000, 0.138] | -0.071 | n/a |
| sine | 0/24 | [0.000, 0.138] | -1.033 | n/a |

### Mechanism (baseline)

| Check | Successes | Wilson 95% | Median | Reason |
|---|---|---|---|---|
| linear | 0/24 | [0.000, 0.138] | 0.014 | n/a |
| ablated | 0/24 | [0.000, 0.138] | -0.005 | n/a |
| iaaft | 0/24 | [0.000, 0.138] | -0.016 | n/a |

## Benchmarks: recurrence, prediction and generator checks

Values are medians over pairs. Parentheses show the median within-trace SD of x, not uncertainty in S. Prediction gain G is relative to linear prediction on holdout targets.

| Group | S original (sd) | S shuffle (sd) | S phase (sd) | Lag-1 ACF | Peak ACF | Prediction gain G |
|---|---|---|---|---|---|---|
| IID noise | 0.0009748 (1.01) | 0.0009399 (1.01) | 0.0009394 (1.01) | 0.006 | 0.097 | -0.054 |
| AR(1) | 0.00918 (0.973) | 0.001008 (0.973) | 0.009607 (0.973) | 0.788 | 0.380 | -0.071 |
| Sine | 0.4212 (0.707) | 0.0009069 (0.707) | 0.2706 (0.707) | 0.966 | 1.000 | -1.033 |
| Chaotic logistic | 0.1342 (0.353) | 0.0008701 (0.353) | 0.001009 (0.353) | -0.005 | 0.099 | 1.000 |
| Period-four logistic | 1 (0.209) | 0.01586 (0.209) | 1 (0.209) | -0.954 | 1.000 | 1.000 |

Medians of paired original-minus-control S:

| Group | Original minus shuffle | Original minus phase |
|---|---|---|
| IID noise | +3.543e-05 | +6.981e-05 |
| AR(1) | +0.008137 | +0.0001018 |
| Sine | +0.4202 | +0.0004821 |
| Chaotic logistic | +0.1334 | +0.1336 |
| Period-four logistic | +0.9841 | +0 |

Generator and surrogate checks:
- IID noise: 0 generator-check failures. Phase spectrum error maximum 4.12e-16, within the 1e-10 tolerance. Invalid phase spectra: 0. Prediction-floor members: original=0; shuffle=0; phase=0. Counts with original S higher: shuffle=13; phase=14; ar1=0.
- AR(1): 0 generator-check failures. Phase spectrum error maximum 3.94e-16, within the 1e-10 tolerance. Invalid phase spectra: 0. Prediction-floor members: original=0; shuffle=0; phase=0. Counts with original S higher: shuffle=24; phase=12; ar1=0.
- Sine: 0 generator-check failures. Phase spectrum error maximum 4.90e-16, within the 1e-10 tolerance. Invalid phase spectra: 0. Prediction-floor members: original=0; shuffle=0; phase=0. Counts with original S higher: shuffle=24; phase=12; ar1=24.
- Chaotic logistic: 0 generator-check failures. Phase spectrum error maximum 5.34e-16, within the 1e-10 tolerance. Invalid phase spectra: 0. Prediction-floor members: original=0; shuffle=0; phase=0. Counts with original S higher: shuffle=24; phase=24; ar1=24.
- Period-four logistic: 0 generator-check failures. Phase spectrum error maximum 5.53e-16, within the 1e-10 tolerance. Invalid phase spectra: 0. Prediction-floor members: original=0; shuffle=0; phase=0. Counts with original S higher: shuffle=24; phase=9; ar1=24.

## Baseline surrogates and the IAAFT gate

Surrogate gate passed: 48 finite errors of 48 baseline surrogates. Median error 0.0102 and maximum 0.0123, both over the finite errors. Median iterations 25. Errors above 0.05: zero. Missing or nonfinite: zero.

A failed gate makes the mechanism criterion inconclusive, whatever the contrasts show. Each baseline surrogate error appears below, indexed by pair and member.

| Pair | Member | Relative error | Iterations | Reason |
|---|---|---|---|---|
| 0 | 0 | 0.0115 | 34 | none |
| 0 | 1 | 0.0112 | 32 | none |
| 1 | 0 | 0.0111 | 18 | none |
| 1 | 1 | 0.0101 | 31 | none |
| 2 | 0 | 0.00989 | 21 | none |
| 2 | 1 | 0.0099 | 23 | none |
| 3 | 0 | 0.00799 | 21 | none |
| 3 | 1 | 0.011 | 60 | none |
| 4 | 0 | 0.0096 | 41 | none |
| 4 | 1 | 0.00974 | 21 | none |
| 5 | 0 | 0.011 | 25 | none |
| 5 | 1 | 0.0103 | 24 | none |
| 6 | 0 | 0.00901 | 22 | none |
| 6 | 1 | 0.0103 | 22 | none |
| 7 | 0 | 0.0103 | 30 | none |
| 7 | 1 | 0.0112 | 33 | none |
| 8 | 0 | 0.0107 | 24 | none |
| 8 | 1 | 0.0114 | 25 | none |
| 9 | 0 | 0.00903 | 33 | none |
| 9 | 1 | 0.0099 | 27 | none |
| 10 | 0 | 0.00982 | 25 | none |
| 10 | 1 | 0.0103 | 26 | none |
| 11 | 0 | 0.0118 | 35 | none |
| 11 | 1 | 0.00917 | 25 | none |
| 12 | 0 | 0.0118 | 28 | none |
| 12 | 1 | 0.011 | 21 | none |
| 13 | 0 | 0.0121 | 25 | none |
| 13 | 1 | 0.00886 | 26 | none |
| 14 | 0 | 0.00975 | 34 | none |
| 14 | 1 | 0.0121 | 33 | none |
| 15 | 0 | 0.0108 | 28 | none |
| 15 | 1 | 0.00879 | 25 | none |
| 16 | 0 | 0.00992 | 29 | none |
| 16 | 1 | 0.0101 | 20 | none |
| 17 | 0 | 0.00958 | 33 | none |
| 17 | 1 | 0.011 | 39 | none |
| 18 | 0 | 0.00899 | 21 | none |
| 18 | 1 | 0.0119 | 25 | none |
| 19 | 0 | 0.0102 | 21 | none |
| 19 | 1 | 0.00963 | 21 | none |
| 20 | 0 | 0.00948 | 22 | none |
| 20 | 1 | 0.0123 | 20 | none |
| 21 | 0 | 0.0109 | 26 | none |
| 21 | 1 | 0.00939 | 23 | none |
| 22 | 0 | 0.0113 | 34 | none |
| 22 | 1 | 0.00912 | 30 | none |
| 23 | 0 | 0.00868 | 27 | none |
| 23 | 1 | 0.0098 | 23 | none |

## Mechanism: baseline, sweep and impulse responses

Tested equations (baseline parameters from the configuration):

```
x[t+1] = tanh(g * x[t] - b * h[t] + sigma * z[t])    (linear control: no tanh)
h[t+1] = (1 - alpha) * h[t] + alpha * x[t]
baseline: g = 0.95, b = 0.6, alpha = 0.15, sigma = 0.5
```

Mechanism criterion: unsupported. Interpreted: yes.

Baseline cell:

| Model | S | Peak ACF | Prediction gain G |
|---|---|---|---|
| Full model | 0.003 | 0.151 | -0.043 |
| Linear control | 0.019 | 0.430 | -0.037 |
| Memory ablation | 0.004 | 0.251 | -0.034 |
| IAAFT | 0.004 | 0.145 | -0.026 |

Baseline impulse response: radius 0.947, complex True, sign changes 13, 13.

Sweep, one parameter at a time from the baseline. The linear control runs only where the origin Jacobian spectral radius is below one; missing linear entries are labelled.

| Cell | g | b | alpha | sigma | x SD | Lag-1 ACF | G full | S full | S linear | Peak full | Peak linear | Radius |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 0.95 | 0.6 | 0.15 | 0.5 | 0.520 | 0.676 | -0.043 | 0.003 | 0.019 | 0.151 | 0.430 | 0.947 |
| g=0.65 | 0.65 | 0.6 | 0.15 | 0.5 | 0.464 | 0.482 | -0.028 | 0.002 | 0.003 | 0.128 | 0.143 | 0.802 |
| g=1.2 | 1.2 | 0.6 | 0.15 | 0.5 | 0.589 | 0.793 | -0.024 | 0.006 | missing | 0.204 | missing | 1.054 |
| b=0 | 0.95 | 0 | 0.15 | 0.5 | 0.522 | 0.704 | -0.034 | 0.004 | 0.048 | 0.251 | 0.780 | 0.950 |
| b=1.2 | 0.95 | 1.2 | 0.15 | 0.5 | 0.537 | 0.666 | -0.040 | 0.004 | 0.036 | 0.173 | 0.909 | 0.994 |
| alpha=0.05 | 0.95 | 0.6 | 0.05 | 0.5 | 0.523 | 0.697 | -0.027 | 0.004 | 0.031 | 0.166 | 0.548 | 0.966 |
| alpha=0.4 | 0.95 | 0.6 | 0.4 | 0.5 | 0.509 | 0.607 | -0.038 | 0.003 | 0.007 | 0.148 | 0.288 | 0.900 |
| sigma=0.1 | 0.95 | 0.6 | 0.15 | 0.1 | 0.203 | 0.842 | -0.038 | 0.012 | 0.019 | 0.337 | 0.430 | 0.947 |
| sigma=0.9 | 0.95 | 0.6 | 0.15 | 0.9 | 0.651 | 0.536 | -0.027 | 0.002 | 0.019 | 0.119 | 0.430 | 0.947 |

Impulse responses from x = h = 0 for every cell:

| Cell | Complex | Early RMS | Late RMS | Sign changes | Normalised difference |
|---|---|---|---|---|---|
| baseline | True | 0.0984, 0.255 | 0.000518, 0.00115 | 13, 13 | 0.0742 |
| g=0.65 | True | 0.057, 0.172 | 3.29e-11, 9.43e-11 | 9, 9 | 0.0281 |
| g=1.2 | True | 0.336, 0.466 | 0.443, 0.434 | 10, 10 | 1.26 |
| b=0 | False | 0.126, 0.287 | 0.000844, 0.00143 | 0, 0 | 0.118 |
| b=1.2 | True | 0.15, 0.331 | 0.0607, 0.0836 | 18, 18 | 0.232 |
| alpha=0.05 | True | 0.11, 0.273 | 0.00348, 0.00702 | 7, 7 | 0.0954 |
| alpha=0.4 | True | 0.0809, 0.223 | 2.79e-06, 6.67e-06 | 21, 21 | 0.053 |
| sigma=0.1 | True | 0.0984, 0.255 | 0.000518, 0.00115 | 13, 13 | 0.0742 |
| sigma=0.9 | True | 0.0984, 0.255 | 0.000518, 0.00115 | 13, 13 | 0.0742 |

## Sensitivity audit of sustained recurrence

Median S by group, scoring mode, window length and epsilon. Rank mode scores midrank quantiles; raw mode scores unmapped values. Missing cells stay missing; none is substituted.

| Group | Mode | Length | Epsilon | Median S | Missing |
|---|---|---|---|---|---|
| IID noise | rank | 2 | 0.025 | 0.04792 | 0 |
| IID noise | raw | 2 | 0.025 | 0.0137 | 0 |
| IID noise | rank | 2 | 0.05 | 0.09857 | 0 |
| IID noise | raw | 2 | 0.05 | 0.02832 | 0 |
| IID noise | rank | 2 | 0.1 | 0.1902 | 0 |
| IID noise | raw | 2 | 0.1 | 0.05526 | 0 |
| IID noise | rank | 4 | 0.025 | 0 | 0 |
| IID noise | raw | 4 | 0.025 | 0 | 0 |
| IID noise | rank | 4 | 0.05 | 0.0009748 | 0 |
| IID noise | raw | 4 | 0.05 | 0 | 0 |
| IID noise | rank | 4 | 0.1 | 0.006947 | 0 |
| IID noise | raw | 4 | 0.1 | 0.0001233 | 0 |
| IID noise | rank | 8 | 0.025 | 0 | 0 |
| IID noise | raw | 8 | 0.025 | 0 | 0 |
| IID noise | rank | 8 | 0.05 | 0 | 0 |
| IID noise | raw | 8 | 0.05 | 0 | 0 |
| IID noise | rank | 8 | 0.1 | 0 | 0 |
| IID noise | raw | 8 | 0.1 | 0 | 0 |
| AR(1) | rank | 2 | 0.025 | 0.09647 | 0 |
| AR(1) | raw | 2 | 0.025 | 0.02341 | 0 |
| AR(1) | rank | 2 | 0.05 | 0.1814 | 0 |
| AR(1) | raw | 2 | 0.05 | 0.04641 | 0 |
| AR(1) | rank | 2 | 0.1 | 0.3227 | 0 |
| AR(1) | raw | 2 | 0.1 | 0.09409 | 0 |
| AR(1) | rank | 4 | 0.025 | 0.001833 | 0 |
| AR(1) | raw | 4 | 0.025 | 0 | 0 |
| AR(1) | rank | 4 | 0.05 | 0.00918 | 0 |
| AR(1) | raw | 4 | 0.05 | 0 | 0 |
| AR(1) | rank | 4 | 0.1 | 0.04113 | 0 |
| AR(1) | raw | 4 | 0.1 | 0.0006576 | 0 |
| AR(1) | rank | 8 | 0.025 | 0 | 0 |
| AR(1) | raw | 8 | 0.025 | 0 | 0 |
| AR(1) | rank | 8 | 0.05 | 7.083e-05 | 0 |
| AR(1) | raw | 8 | 0.05 | 0 | 0 |
| AR(1) | rank | 8 | 0.1 | 0.0009806 | 0 |
| AR(1) | raw | 8 | 0.1 | 0 | 0 |
| Sine | rank | 2 | 0.025 | 0.5949 | 0 |
| Sine | raw | 2 | 0.025 | 0.25 | 0 |
| Sine | rank | 2 | 0.05 | 0.4245 | 0 |
| Sine | raw | 2 | 0.05 | 0.4369 | 0 |
| Sine | rank | 2 | 0.1 | 0.563 | 0 |
| Sine | raw | 2 | 0.1 | 0.5162 | 0 |
| Sine | rank | 4 | 0.025 | 0.427 | 0 |
| Sine | raw | 4 | 0.025 | 0 | 0 |
| Sine | rank | 4 | 0.05 | 0.4212 | 0 |
| Sine | raw | 4 | 0.05 | 0.1578 | 0 |
| Sine | rank | 4 | 0.1 | 0.444 | 0 |
| Sine | raw | 4 | 0.1 | 0.3939 | 0 |
| Sine | rank | 8 | 0.025 | 0.2389 | 0 |
| Sine | raw | 8 | 0.025 | 0 | 0 |
| Sine | rank | 8 | 0.05 | 0.4211 | 0 |
| Sine | raw | 8 | 0.05 | 0 | 0 |
| Sine | rank | 8 | 0.1 | 0.3899 | 0 |
| Sine | raw | 8 | 0.1 | 0.3682 | 0 |
| Chaotic logistic | rank | 2 | 0.025 | 0.3874 | 0 |
| Chaotic logistic | raw | 2 | 0.025 | 0.4453 | 0 |
| Chaotic logistic | rank | 2 | 0.05 | 0.5105 | 0 |
| Chaotic logistic | raw | 2 | 0.05 | 0.4682 | 0 |
| Chaotic logistic | rank | 2 | 0.1 | 0.5375 | 0 |
| Chaotic logistic | raw | 2 | 0.1 | 0.5021 | 0 |
| Chaotic logistic | rank | 4 | 0.025 | 0.06091 | 0 |
| Chaotic logistic | raw | 4 | 0.025 | 0.1131 | 0 |
| Chaotic logistic | rank | 4 | 0.05 | 0.1342 | 0 |
| Chaotic logistic | raw | 4 | 0.05 | 0.1278 | 0 |
| Chaotic logistic | rank | 4 | 0.1 | 0.1572 | 0 |
| Chaotic logistic | raw | 4 | 0.1 | 0.1441 | 0 |
| Chaotic logistic | rank | 8 | 0.025 | 0.001151 | 0 |
| Chaotic logistic | raw | 8 | 0.025 | 0.007778 | 0 |
| Chaotic logistic | rank | 8 | 0.05 | 0.007954 | 0 |
| Chaotic logistic | raw | 8 | 0.05 | 0.008555 | 0 |
| Chaotic logistic | rank | 8 | 0.1 | 0.01299 | 0 |
| Chaotic logistic | raw | 8 | 0.1 | 0.01091 | 0 |
| Period-four logistic | rank | 2 | 0.025 | 1 | 0 |
| Period-four logistic | raw | 2 | 0.025 | 1 | 0 |
| Period-four logistic | rank | 2 | 0.05 | 1 | 0 |
| Period-four logistic | raw | 2 | 0.05 | 0.6667 | 0 |
| Period-four logistic | rank | 2 | 0.1 | 1 | 0 |
| Period-four logistic | raw | 2 | 0.1 | 0.6667 | 0 |
| Period-four logistic | rank | 4 | 0.025 | 1 | 0 |
| Period-four logistic | raw | 4 | 0.025 | 1 | 0 |
| Period-four logistic | rank | 4 | 0.05 | 1 | 0 |
| Period-four logistic | raw | 4 | 0.05 | 0.6667 | 0 |
| Period-four logistic | rank | 4 | 0.1 | 1 | 0 |
| Period-four logistic | raw | 4 | 0.1 | 0.6667 | 0 |
| Period-four logistic | rank | 8 | 0.025 | 1 | 0 |
| Period-four logistic | raw | 8 | 0.025 | 1 | 0 |
| Period-four logistic | rank | 8 | 0.05 | 1 | 0 |
| Period-four logistic | raw | 8 | 0.05 | 0.6667 | 0 |
| Period-four logistic | rank | 8 | 0.1 | 1 | 0 |
| Period-four logistic | raw | 8 | 0.1 | 0.6667 | 0 |

## Negative findings

Checks that fell short of the minimum successes appear in the criteria tables above.

- Mechanism (baseline): unsupported.

## Limits

- Imposed rules: the benchmark generators and the feedback equations are fixed by the protocol. The detectors see trajectories, not stories. A positive result describes trajectory organisation under those rules, not spontaneous discovery of the rules.
- Chaos: the logistic r = 4 benchmark is a known chaotic generator, but no chaos diagnostic is run here. Nothing in this report infers strange attractors, basins, metastability, scale invariance or order parameters.
- Divergence under different forcing is not deterministic sensitivity. The sensitivity sweep is descriptive, and no cell carries an inferential test.
- Surrogates: a low IAAFT error is an approximate circular-spectrum match, not proof of a general linear null. A win over shuffle alone is compatible with ordinary serial dependence.
- Prediction: the one-step gain uses a cubic ridge model on one holdout half. It measures predictability within that model class, not the full structure of the process.
- Human claims: Campbell's narrative categories, predictive processing, embodiment and human inheritance versus transmission are not measured. Testing human claims would need external held-out data and competing genre, contact and ancestry explanations.

## Interpretation

A supported mechanism criterion means the tested update rules add one-step prediction gain beyond the linear, ablated and IAAFT controls in the frozen number of baseline pairs. It concerns trajectory organisation under imposed rules. It does not show that the rules were discovered, that archetypes emerge, or that human populations share these dynamics.

A win over shuffle alone is compatible with ordinary serial dependence. A tie with linear or IAAFT is no detected added value against that control on this metric. Failing the joint prediction does not falsify emergence or establish equivalence.

Divergence under different forcing is not deterministic sensitivity. The logistic derivative check applies only to the known benchmark, not the forced mechanism.

## Context and links

- Cross-recurrence and surrogate methods: the recurrence score follows the cross-recurrence framing in [arXiv:physics/0201061](https://arxiv.org/abs/physics/0201061). The surrogate construction follows the surrogate-data framing in [arXiv:chao-dyn/9909041](https://arxiv.org/abs/chao-dyn/9909041). Neither validates these operational thresholds.
- Developmental constraints: [empirical developmental constraints](https://www.sciencedirect.com/science/article/pii/S0163638384800077) form an empirical literature in their own right. Mapping them onto trajectory constraints is an analogy, and this report does not test that mapping.
- Jung: [CW 9i, §§153 to 155](https://jungiancenter.org/wp-content/uploads/2023/09/vol-9-part-1-four-archetypes-the-collected-works-of-c-g-jung.pdf) bears on form versus representation. The benchmarks bear on representational regularity in trajectories. They do not supply empirical proof of archetypes.
- Human claims: testing them would need external held-out data and competing genre, contact and ancestry explanations.

## Figures

![Benchmark medians](benchmarks.png)

Figure 1. Median paired sustained recurrence differences versus shuffle and phase surrogates. Labels give unscaled differences.

![Sensitivity audit](sensitivity.png)

Figure 2. Median S by group, scoring mode, length and epsilon on a shared 0 to 1 scale. Small nonzero scores are shown in scientific notation.

![Mechanism](mechanism.png)

Figure 3. Sweep of S and peak autocorrelation for full and linear models, baseline impulse responses, and input-normalised impulse responses for every cell.
