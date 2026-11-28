![J4RVIS logo](j4rvis-logo.svg)

# Milestone 1C: independent mechanism confirmation

**Joint decision: unsupported.** The frozen joint rule fails: the unforced repeatability criterion, at least one nominal forced contrast, or both, do not pass. Unforced support alone establishes no forced advantage. It does not show that the oscillations vanished. Failing the joint prediction does not falsify emergence and does not establish equivalence with any control.

**Recommendation.** Defer Milestone 2. A retry needs a new frozen protocol, not retuning of this one.

**Statuses.** Noise calibration: supported. Forced confirmation (joint gate, sigma = 0.5): unsupported. Unforced repeatability: supported.

**Reasons recorded by the runner:**
- none

## Results by noise level

| Noise sigma | Role | Status | Calibration | Linear | Ablated | Baseline | IAAFT | IAAFT max error |
|---|---|---|---|---|---|---|---|---|
| 0.1 | descriptive | unsupported | strength 0.25: 0 of 32 positive, 0 of 32 false positive; strength 0.55: 32 of 32 positive, 0 of 32 false positive | 31 of 32; tail 0.0000; median diff +0.0857 | 29 of 32; tail 0.0000; median diff +0.1032 | 31 of 32; tail 0.0000; median diff +0.0807 | 19 of 32; tail 0.1885; median diff +0.0262 | 0.0070; 0 above 0.05 |
| 0.5 | confirmation (joint gate) | unsupported | strength 0.25: 29 of 32 positive, 0 of 32 false positive; strength 0.55: 32 of 32 positive, 0 of 32 false positive | 0 of 32; tail 1.0000; median diff +0.0063 | 0 of 32; tail 1.0000; median diff -0.0049 | 0 of 32; tail 1.0000; median diff +0.0042 | 0 of 32; tail 1.0000; median diff -0.0165 | 0.0062; 0 above 0.05 |
| 0.9 | descriptive | unsupported | strength 0.25: 0 of 32 positive, 0 of 32 false positive; strength 0.55: 30 of 32 positive, 0 of 32 false positive | 0 of 32; tail 1.0000; median diff +0.0041 | 0 of 32; tail 1.0000; median diff -0.0041 | 0 of 32; tail 1.0000; median diff +0.0024 | 0 of 32; tail 1.0000; median diff -0.0211 | 0.0088; 0 above 0.05 |

**Run.** 32 pairs of two independent members. Candidate g = 1.2, original gain g = 0.95, b = 0.6, alpha = 0.15. Seed 1204237. Each forced noise cell: burn-in 256, then 1024 arriving values. Unforced: zero drive, burn-in 1024, then two blocks of 512 arrivals.

**Archived artifacts.**
- [summary.json](summary.json): frozen summary: decision, statuses, counts, medians, IAAFT errors
- [config.json](config.json): configuration used for this run
- [protocol.md](protocol.md): frozen protocol
- [stability.md](stability.md): mathematical derivation and archived motivation
- [manifest.json](manifest.json): SHA-256 of config and protocol, source and dependency versions, stream scheme
- [calibration.csv](calibration.csv): one row per pair, noise cell and calibration strength
- [forced.csv](forced.csv): one row per pair, noise cell and condition
- [unforced.csv](unforced.csv): one row per member and condition
- [iaaft.csv](iaaft.csv): one row per IAAFT surrogate: error, iterations, reason
- [unforced.npz](unforced.npz): unforced states and same-drive perturbations; manifest indexes all forced and calibration arrays

**Replay.** `uv run --locked python -m archetypal_dynamics.confirmation --config experiments/001c-mechanism/config.json --out NEW_DIR`, into a new, empty output directory. A populated run directory is never overwritten.

## Regime distinction

The two tests answer different questions. The unforced test asks whether the candidate, with no input, keeps finite-window oscillation across fresh starts: repeatability under the imposed rules. The forced test asks whether noisy candidate trajectories recur more persistently and are predicted better than four comparators. A pass on the first does not supply the second, and the archive reports both whatever the joint decision.

Unforced: the candidate meets the sustained-oscillation rule in 32 of 32 (95% Wilson [0.893, 1.000]) pairs.

Forced: unsupported at sigma = 0.5.

## Stability and matched resonator

At e = 0 the origin Jacobian is [[g, -b], [alpha, 1 - alpha]] with b = 0.6 and alpha = 0.15. The origin is linearly stable below the active boundary, g* = 1.0706, set by the complex pair. The complex pair leaves the unit disk at g = 1.0706; a real eigenvalue reaches +1 at g = 1.6000, where nonzero fixed points appear. The candidate, g = 1.2, has origin radius 1.0536; the original gain, g = 0.95, has 0.9474. A radius above one is local growth of small perturbations. It is not a bifurcation type, an invariant orbit or a chaos test.

The identity-response control at g = 1.2 is unstable at the origin and is never scored. The matched linear resonator keeps the candidate's eigenangle at the origin (0.2334 rad) and the baseline's modulus (0.9474), with g = 0.9934, b = 0.3543 and alpha = 0.15. Its realised origin radius is 0.9474. It is a stable, frequency-matched damped reference driven by the same input channel. It is not an unstable identity control, and it does not match lag, variance or nonlinear response.

The full gain grid and its spectra are in `summary.json`.

**Configured series at the fixed points.**

| Series | Gain | b | Fixed points | Radius at x = 0 | Radius range over fixed points |
|---|---|---|---|---|---|
| Baseline | 0.95 | 0.6 | 1 | 0.9474 | 0.9474 to 0.9474 |
| Candidate | 1.2 | 0.6 | 1 | 1.0536 | 1.0536 to 1.0536 |
| Feedback ablation (b = 0) | 1.2 | 0 | 3 | 1.2000 | 0.8500 to 1.2000 |
| Matched linear | 0.9934 | 0.3543 | 1 | 0.9474 | 0.9474 |

Figure 1 shows the gain sweep, the fixed-point radii and the eigenvalues.

## Noise calibration

**Status: supported.**

Calibration instruments: positive members follow a known nonlinear conditional mean with additive noise, y[t+1] = a tanh(4(y[t]^2 - 0.25)) + sigma z[t]. Strength 0.55 gates sigma = 0.5; other strengths are descriptive. The negative control is the stable linear resonator on the same starts and innovations. These are instruments, not candidate mechanisms.

Gate, nominal sigma: at least 22 of 32 positive pairs with G_pos above 0.02 and G_pos minus G_lin above 0.02, and at most five of 32 negative pairs with G_lin above 0.02. Missing or nonfinite data, or an undefined gain, fails the gate. These counts are floors for detection, not offsets: a negative median below zero is estimation cost from extra regressors and is not subtracted.

| Sigma | Strength | Role | Positive pairs | False positives | Positive gain median | Negative gain median | SNR median | Positive SD median |
|---|---|---|---|---|---|---|---|---|
| 0.1 | 0.25 | descriptive | 0 of 32 (95% Wilson [0.000, 0.107]) | 0 of 32 (95% Wilson [0.000, 0.107]) | -0.004 | -0.018 | 0.054 | 0.102 |
| 0.1 | 0.55 | descriptive | 32 of 32 (95% Wilson [0.893, 1.000]) | 0 of 32 (95% Wilson [0.000, 0.107]) | 0.420 | -0.018 | 2.160 | 0.178 |
| 0.5 | 0.25 | descriptive | 29 of 32 (95% Wilson [0.758, 0.968]) | 0 of 32 (95% Wilson [0.000, 0.107]) | 0.045 | -0.018 | 0.104 | 0.524 |
| 0.5 | 0.55 | gate | 32 of 32 (95% Wilson [0.893, 1.000]) | 0 of 32 (95% Wilson [0.000, 0.107]) | 0.221 | -0.018 | 0.589 | 0.629 |
| 0.9 | 0.25 | descriptive | 0 of 32 (95% Wilson [0.000, 0.107]) | 0 of 32 (95% Wilson [0.000, 0.107]) | -0.002 | -0.018 | 0.041 | 0.917 |
| 0.9 | 0.55 | descriptive | 30 of 32 (95% Wilson [0.799, 0.983]) | 0 of 32 (95% Wilson [0.000, 0.107]) | 0.041 | -0.018 | 0.197 | 0.982 |

## Forced confirmation

**Status: unsupported.** The joint gate applies at sigma = 0.5 only. Other noise levels are descriptive: their results are reported and their quality failures are flagged, but they do not substitute for the nominal result.

Each comparator is tested pairwise. A success needs G_full above 0.02 and G_full minus G_control above 0.02, strictly. Each contrast is judged by the exact one-sided binomial tail at probability one half, which must be at or below the test level for all four comparators at nominal sigma. Any IAAFT error missing, nonfinite or above 0.05 among the nominal surrogates invalidates the joint test. Surrogate errors are approximate spectrum matches and do not establish a general linear null.

### Noise sigma = 0.1 (descriptive), status unsupported

**Medians across pairs.**

| Series | S | Gain G | Lag-1 ACF | Peak ACF | x SD |
|---|---|---|---|---|---|
| Candidate (g = 1.2) | 0.044 | 0.067 | 0.948 | 0.771 | 0.427 |
| Matched linear resonator | 0.025 | -0.019 | 0.902 | 0.416 | 0.255 |
| Feedback ablation (b = 0, g = 1.2) | 0.006 | -0.023 | 0.760 | 0.355 | 0.094 |
| Original gain (g = 0.95) | 0.013 | -0.015 | 0.845 | 0.281 | 0.204 |
| IAAFT surrogate | 0.057 | 0.035 | 0.947 | 0.757 | 0.427 |

**Paired contrasts (full model minus comparator).**

| Comparator | Pairs succeeding | One-sided tail | Median difference | Missing |
|---|---|---|---|---|
| Matched linear resonator | 31 of 32 (95% Wilson [0.843, 0.994]) | 0.0000 | +0.0857 | none |
| Feedback ablation (b = 0, g = 1.2) | 29 of 32 (95% Wilson [0.758, 0.968]) | 0.0000 | +0.1032 | none |
| Original gain (g = 0.95) | 31 of 32 (95% Wilson [0.843, 0.994]) | 0.0000 | +0.0807 | none |
| IAAFT surrogate | 19 of 32 (95% Wilson [0.423, 0.745]) | 0.1885 | +0.0262 | none |

**IAAFT quality.** Relative centred-spectrum error: 64 finite of 64 surrogates. Median 0.0051 and maximum 0.0070 are over the 64 finite errors. Above 0.05: 0. Missing: none.

<details><summary>IAAFT errors at sigma = 0.1 (64 surrogates)</summary>

| Pair | Member | Relative error | Iterations | Reason |
|---|---|---|---|---|
| 0 | 0 | 0.0056 | 36 | none |
| 0 | 1 | 0.0044 | 41 | none |
| 1 | 0 | 0.0047 | 45 | none |
| 1 | 1 | 0.0070 | 79 | none |
| 2 | 0 | 0.0051 | 44 | none |
| 2 | 1 | 0.0047 | 39 | none |
| 3 | 0 | 0.0049 | 45 | none |
| 3 | 1 | 0.0067 | 87 | none |
| 4 | 0 | 0.0054 | 46 | none |
| 4 | 1 | 0.0049 | 50 | none |
| 5 | 0 | 0.0059 | 56 | none |
| 5 | 1 | 0.0042 | 33 | none |
| 6 | 0 | 0.0053 | 72 | none |
| 6 | 1 | 0.0037 | 43 | none |
| 7 | 0 | 0.0060 | 71 | none |
| 7 | 1 | 0.0065 | 75 | none |
| 8 | 0 | 0.0038 | 35 | none |
| 8 | 1 | 0.0056 | 45 | none |
| 9 | 0 | 0.0043 | 38 | none |
| 9 | 1 | 0.0060 | 64 | none |
| 10 | 0 | 0.0049 | 49 | none |
| 10 | 1 | 0.0055 | 51 | none |
| 11 | 0 | 0.0063 | 50 | none |
| 11 | 1 | 0.0052 | 55 | none |
| 12 | 0 | 0.0036 | 46 | none |
| 12 | 1 | 0.0048 | 70 | none |
| 13 | 0 | 0.0048 | 44 | none |
| 13 | 1 | 0.0045 | 53 | none |
| 14 | 0 | 0.0048 | 64 | none |
| 14 | 1 | 0.0057 | 48 | none |
| 15 | 0 | 0.0052 | 58 | none |
| 15 | 1 | 0.0068 | 69 | none |
| 16 | 0 | 0.0067 | 70 | none |
| 16 | 1 | 0.0047 | 46 | none |
| 17 | 0 | 0.0050 | 39 | none |
| 17 | 1 | 0.0051 | 58 | none |
| 18 | 0 | 0.0064 | 68 | none |
| 18 | 1 | 0.0042 | 53 | none |
| 19 | 0 | 0.0052 | 46 | none |
| 19 | 1 | 0.0049 | 38 | none |
| 20 | 0 | 0.0043 | 65 | none |
| 20 | 1 | 0.0069 | 96 | none |
| 21 | 0 | 0.0069 | 77 | none |
| 21 | 1 | 0.0047 | 41 | none |
| 22 | 0 | 0.0050 | 50 | none |
| 22 | 1 | 0.0044 | 57 | none |
| 23 | 0 | 0.0065 | 70 | none |
| 23 | 1 | 0.0052 | 49 | none |
| 24 | 0 | 0.0045 | 36 | none |
| 24 | 1 | 0.0051 | 68 | none |
| 25 | 0 | 0.0050 | 50 | none |
| 25 | 1 | 0.0056 | 62 | none |
| 26 | 0 | 0.0070 | 57 | none |
| 26 | 1 | 0.0048 | 39 | none |
| 27 | 0 | 0.0043 | 56 | none |
| 27 | 1 | 0.0064 | 53 | none |
| 28 | 0 | 0.0037 | 63 | none |
| 28 | 1 | 0.0049 | 42 | none |
| 29 | 0 | 0.0063 | 57 | none |
| 29 | 1 | 0.0046 | 40 | none |
| 30 | 0 | 0.0056 | 73 | none |
| 30 | 1 | 0.0058 | 48 | none |
| 31 | 0 | 0.0044 | 46 | none |
| 31 | 1 | 0.0060 | 46 | none |

</details>

**Perturbation separation** (x0 changed by 1e-06, same h0 and drive): 16: 0.0000; 128: 0.0000; 512: 0.0000; 1280: 0.0000; max: 0.0000.

### Noise sigma = 0.5 (nominal confirmation), status unsupported

**Medians across pairs.**

| Series | S | Gain G | Lag-1 ACF | Peak ACF | x SD |
|---|---|---|---|---|---|
| Candidate (g = 1.2) | 0.006 | -0.006 | 0.794 | 0.151 | 0.593 |
| Matched linear resonator | 0.025 | -0.019 | 0.902 | 0.416 | 1.276 |
| Feedback ablation (b = 0, g = 1.2) | 0.007 | -0.003 | 0.845 | 0.511 | 0.614 |
| Original gain (g = 0.95) | 0.004 | -0.014 | 0.683 | 0.108 | 0.528 |
| IAAFT surrogate | 0.008 | 0.011 | 0.793 | 0.148 | 0.593 |

**Paired contrasts (full model minus comparator).**

| Comparator | Pairs succeeding | One-sided tail | Median difference | Missing |
|---|---|---|---|---|
| Matched linear resonator | 0 of 32 (95% Wilson [0.000, 0.107]) | 1.0000 | +0.0063 | none |
| Feedback ablation (b = 0, g = 1.2) | 0 of 32 (95% Wilson [0.000, 0.107]) | 1.0000 | -0.0049 | none |
| Original gain (g = 0.95) | 0 of 32 (95% Wilson [0.000, 0.107]) | 1.0000 | +0.0042 | none |
| IAAFT surrogate | 0 of 32 (95% Wilson [0.000, 0.107]) | 1.0000 | -0.0165 | none |

**IAAFT quality.** Relative centred-spectrum error: 64 finite of 64 surrogates. Median 0.0046 and maximum 0.0062 are over the 64 finite errors. Above 0.05: 0. Missing: none.

<details><summary>IAAFT errors at sigma = 0.5 (64 surrogates)</summary>

| Pair | Member | Relative error | Iterations | Reason |
|---|---|---|---|---|
| 0 | 0 | 0.0047 | 47 | none |
| 0 | 1 | 0.0049 | 41 | none |
| 1 | 0 | 0.0045 | 38 | none |
| 1 | 1 | 0.0047 | 43 | none |
| 2 | 0 | 0.0040 | 35 | none |
| 2 | 1 | 0.0047 | 60 | none |
| 3 | 0 | 0.0048 | 40 | none |
| 3 | 1 | 0.0054 | 55 | none |
| 4 | 0 | 0.0046 | 48 | none |
| 4 | 1 | 0.0047 | 78 | none |
| 5 | 0 | 0.0046 | 49 | none |
| 5 | 1 | 0.0048 | 51 | none |
| 6 | 0 | 0.0048 | 52 | none |
| 6 | 1 | 0.0051 | 38 | none |
| 7 | 0 | 0.0042 | 50 | none |
| 7 | 1 | 0.0047 | 48 | none |
| 8 | 0 | 0.0043 | 56 | none |
| 8 | 1 | 0.0053 | 57 | none |
| 9 | 0 | 0.0054 | 41 | none |
| 9 | 1 | 0.0046 | 41 | none |
| 10 | 0 | 0.0048 | 55 | none |
| 10 | 1 | 0.0042 | 44 | none |
| 11 | 0 | 0.0044 | 39 | none |
| 11 | 1 | 0.0048 | 50 | none |
| 12 | 0 | 0.0037 | 52 | none |
| 12 | 1 | 0.0045 | 39 | none |
| 13 | 0 | 0.0062 | 54 | none |
| 13 | 1 | 0.0041 | 41 | none |
| 14 | 0 | 0.0041 | 47 | none |
| 14 | 1 | 0.0043 | 36 | none |
| 15 | 0 | 0.0045 | 50 | none |
| 15 | 1 | 0.0048 | 46 | none |
| 16 | 0 | 0.0045 | 43 | none |
| 16 | 1 | 0.0044 | 46 | none |
| 17 | 0 | 0.0055 | 42 | none |
| 17 | 1 | 0.0056 | 52 | none |
| 18 | 0 | 0.0043 | 39 | none |
| 18 | 1 | 0.0038 | 37 | none |
| 19 | 0 | 0.0048 | 43 | none |
| 19 | 1 | 0.0044 | 37 | none |
| 20 | 0 | 0.0042 | 39 | none |
| 20 | 1 | 0.0044 | 51 | none |
| 21 | 0 | 0.0046 | 71 | none |
| 21 | 1 | 0.0050 | 55 | none |
| 22 | 0 | 0.0053 | 68 | none |
| 22 | 1 | 0.0047 | 48 | none |
| 23 | 0 | 0.0046 | 64 | none |
| 23 | 1 | 0.0041 | 53 | none |
| 24 | 0 | 0.0050 | 58 | none |
| 24 | 1 | 0.0042 | 48 | none |
| 25 | 0 | 0.0043 | 59 | none |
| 25 | 1 | 0.0041 | 34 | none |
| 26 | 0 | 0.0046 | 54 | none |
| 26 | 1 | 0.0051 | 54 | none |
| 27 | 0 | 0.0044 | 47 | none |
| 27 | 1 | 0.0057 | 60 | none |
| 28 | 0 | 0.0040 | 40 | none |
| 28 | 1 | 0.0052 | 56 | none |
| 29 | 0 | 0.0047 | 44 | none |
| 29 | 1 | 0.0045 | 46 | none |
| 30 | 0 | 0.0050 | 47 | none |
| 30 | 1 | 0.0045 | 48 | none |
| 31 | 0 | 0.0050 | 63 | none |
| 31 | 1 | 0.0033 | 39 | none |

</details>

**Perturbation separation** (x0 changed by 1e-06, same h0 and drive): 16: 0.0000; 128: 0.0000; 512: 0.0000; 1280: 0.0000; max: 0.0000.

### Noise sigma = 0.9 (descriptive), status unsupported

**Medians across pairs.**

| Series | S | Gain G | Lag-1 ACF | Peak ACF | x SD |
|---|---|---|---|---|---|
| Candidate (g = 1.2) | 0.003 | -0.013 | 0.659 | 0.097 | 0.690 |
| Matched linear resonator | 0.025 | -0.019 | 0.902 | 0.416 | 2.297 |
| Feedback ablation (b = 0, g = 1.2) | 0.003 | -0.010 | 0.688 | 0.215 | 0.695 |
| Original gain (g = 0.95) | 0.002 | -0.012 | 0.549 | 0.093 | 0.658 |
| IAAFT surrogate | 0.004 | 0.007 | 0.657 | 0.103 | 0.690 |

**Paired contrasts (full model minus comparator).**

| Comparator | Pairs succeeding | One-sided tail | Median difference | Missing |
|---|---|---|---|---|
| Matched linear resonator | 0 of 32 (95% Wilson [0.000, 0.107]) | 1.0000 | +0.0041 | none |
| Feedback ablation (b = 0, g = 1.2) | 0 of 32 (95% Wilson [0.000, 0.107]) | 1.0000 | -0.0041 | none |
| Original gain (g = 0.95) | 0 of 32 (95% Wilson [0.000, 0.107]) | 1.0000 | +0.0024 | none |
| IAAFT surrogate | 0 of 32 (95% Wilson [0.000, 0.107]) | 1.0000 | -0.0211 | none |

**IAAFT quality.** Relative centred-spectrum error: 64 finite of 64 surrogates. Median 0.0063 and maximum 0.0088 are over the 64 finite errors. Above 0.05: 0. Missing: none.

<details><summary>IAAFT errors at sigma = 0.9 (64 surrogates)</summary>

| Pair | Member | Relative error | Iterations | Reason |
|---|---|---|---|---|
| 0 | 0 | 0.0053 | 55 | none |
| 0 | 1 | 0.0069 | 90 | none |
| 1 | 0 | 0.0061 | 55 | none |
| 1 | 1 | 0.0063 | 72 | none |
| 2 | 0 | 0.0054 | 62 | none |
| 2 | 1 | 0.0070 | 69 | none |
| 3 | 0 | 0.0057 | 81 | none |
| 3 | 1 | 0.0077 | 83 | none |
| 4 | 0 | 0.0063 | 66 | none |
| 4 | 1 | 0.0063 | 61 | none |
| 5 | 0 | 0.0065 | 50 | none |
| 5 | 1 | 0.0063 | 91 | none |
| 6 | 0 | 0.0064 | 85 | none |
| 6 | 1 | 0.0055 | 58 | none |
| 7 | 0 | 0.0058 | 58 | none |
| 7 | 1 | 0.0071 | 72 | none |
| 8 | 0 | 0.0060 | 62 | none |
| 8 | 1 | 0.0079 | 60 | none |
| 9 | 0 | 0.0074 | 77 | none |
| 9 | 1 | 0.0060 | 66 | none |
| 10 | 0 | 0.0053 | 69 | none |
| 10 | 1 | 0.0053 | 72 | none |
| 11 | 0 | 0.0076 | 84 | none |
| 11 | 1 | 0.0064 | 59 | none |
| 12 | 0 | 0.0082 | 89 | none |
| 12 | 1 | 0.0055 | 68 | none |
| 13 | 0 | 0.0061 | 83 | none |
| 13 | 1 | 0.0052 | 69 | none |
| 14 | 0 | 0.0053 | 50 | none |
| 14 | 1 | 0.0058 | 40 | none |
| 15 | 0 | 0.0060 | 56 | none |
| 15 | 1 | 0.0066 | 84 | none |
| 16 | 0 | 0.0066 | 69 | none |
| 16 | 1 | 0.0064 | 60 | none |
| 17 | 0 | 0.0056 | 62 | none |
| 17 | 1 | 0.0068 | 92 | none |
| 18 | 0 | 0.0055 | 65 | none |
| 18 | 1 | 0.0059 | 60 | none |
| 19 | 0 | 0.0068 | 91 | none |
| 19 | 1 | 0.0068 | 67 | none |
| 20 | 0 | 0.0054 | 78 | none |
| 20 | 1 | 0.0058 | 58 | none |
| 21 | 0 | 0.0065 | 59 | none |
| 21 | 1 | 0.0065 | 61 | none |
| 22 | 0 | 0.0065 | 88 | none |
| 22 | 1 | 0.0058 | 55 | none |
| 23 | 0 | 0.0054 | 70 | none |
| 23 | 1 | 0.0076 | 86 | none |
| 24 | 0 | 0.0072 | 79 | none |
| 24 | 1 | 0.0073 | 102 | none |
| 25 | 0 | 0.0071 | 76 | none |
| 25 | 1 | 0.0053 | 57 | none |
| 26 | 0 | 0.0055 | 46 | none |
| 26 | 1 | 0.0080 | 76 | none |
| 27 | 0 | 0.0061 | 63 | none |
| 27 | 1 | 0.0054 | 57 | none |
| 28 | 0 | 0.0053 | 85 | none |
| 28 | 1 | 0.0088 | 68 | none |
| 29 | 0 | 0.0072 | 75 | none |
| 29 | 1 | 0.0066 | 65 | none |
| 30 | 0 | 0.0054 | 79 | none |
| 30 | 1 | 0.0059 | 81 | none |
| 31 | 0 | 0.0078 | 90 | none |
| 31 | 1 | 0.0058 | 54 | none |

</details>

**Perturbation separation** (x0 changed by 1e-06, same h0 and drive): 16: 0.0000; 128: 0.0000; 512: 0.0000; 1280: 0.0000; max: 0.0000.

## Unforced repeatability

**Status: supported.** Zero drive from random starts. Burn-in 1024 transitions, then two consecutive 512-arrival blocks. A member passes only if both blocks have centred RMS above 0.1, at least 4 mean crossings, and a peak ACF above 0.8 at lags 4 to 64; late/early RMS must lie within the configured ratio band. A pair passes only if both members pass. The candidate needs at least 22 of 32 pairs; each control needs at most five of 32.

| Condition | Pairs passing (95% Wilson) | Late RMS median | Peak ACF median | First-best lag median | Return residual median | Missing | Separation (as reported) |
|---|---|---|---|---|---|---|---|
| Candidate (g = 1.2) | 32 of 32 (95% Wilson [0.893, 1.000]) | 0.423 | 0.999 | 24.0 | 0.0362 | none | not reported |
| Matched linear resonator | 0 of 32 (95% Wilson [0.000, 0.107]) | 0.000 | 1.000 | 27.0 | n/a | none | not reported |
| Feedback ablation (b = 0, g = 1.2) | 0 of 32 (95% Wilson [0.000, 0.107]) | 0.000 | n/a | n/a | n/a | none | not reported |
| Original gain (g = 0.95) | 0 of 32 (95% Wilson [0.000, 0.107]) | 0.000 | 0.998 | 20.0 | n/a | none | not reported |

## Limits and interpretation

- Repeatability is not bifurcation, attractor or chaos. Unforced success counts finite-window oscillation that recurs across fresh starts. The origin's linear stability change is exact and local, but the nonlinear regime type is not classified, no invariant set is identified and no chaos diagnostic is run.
- Separation after a small change in x0 is a finite-time comparison under identical forcing. It is not a Lyapunov estimate, and divergence under different forcing is not deterministic sensitivity.
- Calibration members are instruments with a known nonlinear dependence. They show whether the predictive gain detects that dependence at the stated floors. They are not candidate mechanisms, and negative medians are estimation cost, not offsets.
- IAAFT surrogates keep the sorted amplitudes exactly and match the circular spectrum approximately. A low error is not proof of a general linear null.
- The matched linear resonator is a stable, frequency-matched reference with the same input channel. It does not match lag, variance or nonlinear response, and it is not the unstable identity-response control.
- Linear and IAAFT comparators keep much of the linear serial structure, so a win against them concerns nonlinear organisation at this metric only. A tie is no detected added value against that control. A win is compatible with ordinary serial dependence.
- The sigma = 0.1 and sigma = 0.9 cells are descriptive robustness checks. They do not substitute for the nominal sigma = 0.5 result.
- No inference about archetypes, psychology, narrative, human populations or inheritance is drawn. The detector sees no story.

## Context and links

- Cross-recurrence analysis is described in [cross-recurrence](https://arxiv.org/abs/physics/0201061). [Surrogate methods](https://arxiv.org/abs/chao-dyn/9909041) describe the null-model family. Neither source validates the operational thresholds used here (epsilon, length, margin and test level).
- [Empirical developmental constraints](https://www.sciencedirect.com/science/article/pii/S0163638384800077) are measured claims in their own literature. This model is an analogy to them, and this run does not test them.
- [Jung, CW 9i, paras 153-155](https://jungiancenter.org/wp-content/uploads/2023/09/vol-9-part-1-four-archetypes-the-collected-works-of-c-g-jung.pdf) separates form from representation. This run bears only on regularity in trajectory organisation under imposed rules. It gives no empirical proof of that distinction.
- Campbell's narrative categories, predictive processing, embodiment and human inheritance versus transmission are not measured. The detector sees no story. Testing human claims needs external held-out data and competing genre, contact and ancestry explanations.
- Separate conceptual milestone, not tested here: whether recurring sequences form reproducible higher-order structures on held-out runs, against controls that preserve local persistence. Four-step matches alone do not establish meaningful organisation, and support here would not justify calling the next stage an archetype model.

## Figures

![Stability](stability.png)

Figure 1. Origin spectral radius by gain with the boundary and unit circle; fixed-point radius by state x; and eigenvalues against the unit circle for the baseline, candidate, ablated model and matched resonator.

![Trajectories](trajectories.png)

Figure 2. Pair 0, both members. An excerpt of forced arriving x for candidate and controls; forced x against the IAAFT surrogate of the candidate; candidate memory h; zero-drive x with burn-in (grey) and the two arrival blocks (pale blue, then pale orange).

![Recurrence](recurrence.png)

Figure 3. Pair 0 start-pair recurrence over the first retained samples, with shared axes and thresholds. Codes: white not close; pale grey close at start only; mid blue sustained; dark blue sustained and raw-exact. The last panel shows the first sustained window that differs in raw x, or a no-match label.
