![J4RVIS logo](j4rvis-logo.svg)

# Milestone 1D: geometry, stability and bifurcation

**Candidate classification: unresolved.** Attraction: supported. Transverse stability: supported. Motion type: inconclusive. Finite attracting-lock screen: unsupported.

**Local bifurcation numerics: supported.** Analytical baseline: nondegenerate_supercritical (crossing transverse, nonresonance strong_nonresonant, nondegeneracy supercritical). The analytical conclusion is reported separately from the numerical status.

**Precision gate: candidate supported; local supported.**

Reference kind: radial graph. A1 and A2 use radial errors against the fitted radial graph of reference block 1.

**Candidate reasons recorded by the runner:**
- no attracting lock qualified within 256 steps

**Local reasons recorded by the runner:**
- none

## Scope and interpretation

- Autonomous zero forcing only (e = 0). The candidate is one gain, g = 1.2. Nothing here continues the local grid near g* into that gain.
- Candidate statuses are numerical checks on the sampled starts, the reference set and the configured finite horizons. They are not interval proofs.
- The words supported, unsupported and inconclusive carry the frozen meanings from the protocol. Inconclusive means a required numeric or precision check was invalid. It is not a negative result.
- The local analytical conclusion is a local application of the Neimark-Sacker theorem at g*. It is reported separately from the local numerical agreement. That agreement tests consistency within fixed bands; it does not prove the theorem or determine its coefficient.
- Milestone 1C's forced prediction remains unsupported. This milestone does not change that result.

## Analytical baseline

| Quantity | Value |
|---|---|
| Critical gain g* | 1.070588235 |
| Crossing angle theta | 0.2827417905 |
| Transversality d/λ//dg | 0.425 |
| First Lyapunov coefficient ℓ | -0.5 |
| Resonant cubic C (real, imaginary) | [-0.5353, 0.05032] |
| Crossing status | transverse |
| Nonresonance status | strong_nonresonant |
| Nondegeneracy status | supercritical |
| Overall theory status | nondegenerate_supercritical |
| Decisions | crossing=supported, nonresonance=supported, nondegeneracy=supported |

The analytical claims are local to g* = 1.070588235: transversality, strong nonresonance for k = 1 to 4, and nondegeneracy in the stated convention. They do not classify motion on the curve and do not extend to g = 1.2. The numerical local section is reported separately and does not confirm or refute them.

## Candidate g = 1.2

Reference kind: radial graph. A1 and A2 use radial errors against the fitted radial graph of reference block 1.

### Statuses and checks

| Check | Value |
|---|---|
| Attraction (A1) | supported |
| Transverse stability (A2) | supported |
| Motion type (A3) | inconclusive |
| Finite attracting-lock screen (A3) | unsupported |
| Classification | unresolved |
| Maximum angular gap of reference block 1 | 0.00130 |
| One-step invariance error | 2.229e-08 |
| Rotation range across starts and blocks | [0.04142361, 0.04143035] |
| Best return (lag, error) | lag=169, error=5.444e-03 |
| Refined periodic orbit (as recorded) | n/a |

Configured limits: rotation spread 2e-05; lock rotation tolerance 1e-07; return tolerance 1e-08; orbit residual 1e-11; orbit multiplier 0.99999.

### Starts

Per start: mean modal radius for each block, radial error for each block, rotation per block, drift between block means relative to block 1, and the reason for any ineligible start. Invalid starts keep their reason; they are not redrawn.

| Start | Mean radius per block | Radial error per block | Rotation per block | Drift | Reason |
|---|---|---|---|---|---|
| 0 (reference sample) | [0.32845, 0.32846] | [0.000e+00, 3.293e-08] | [0.04143019, 0.04142959] | 4.036e-05 | none |
| 1 | [0.32848, 0.32847] | [4.451e-08, 2.987e-08] | [0.04142441, 0.04142639] | 5.063e-05 | none |
| 2 | [0.32848, 0.32845] | [3.004e-08, 4.452e-08] | [0.04142455, 0.04143008] | 7.610e-05 | none |
| 3 | [0.32847, 0.32848] | [3.757e-08, 4.835e-08] | [0.04142903, 0.04142422] | 4.427e-05 | none |
| 4 | [0.32848, 0.32846] | [4.570e-08, 2.646e-08] | [0.04142362, 0.04142885] | 8.059e-05 | none |
| 5 | [0.32848, 0.32845] | [2.207e-08, 1.990e-08] | [0.04142459, 0.04143009] | 7.563e-05 | none |
| 6 | [0.32848, 0.32848] | [4.352e-08, 2.652e-08] | [0.04142681, 0.04142398] | 1.793e-06 | none |
| 7 | [0.32848, 0.32848] | [4.581e-08, 4.044e-08] | [0.04142616, 0.04142442] | 1.128e-05 | none |
| 8 | [0.32846, 0.32846] | [4.332e-08, 4.494e-08] | [0.04142904, 0.04143004] | 6.356e-06 | none |
| 9 | [0.32848, 0.32845] | [3.672e-08, 4.597e-08] | [0.04142412, 0.04142982] | 8.077e-05 | none |
| 10 | [0.32848, 0.32847] | [1.949e-08, 3.955e-08] | [0.04142507, 0.04142549] | 3.475e-05 | none |
| 11 | [0.32848, 0.32847] | [2.996e-08, 4.611e-08] | [0.04142456, 0.04142615] | 4.670e-05 | none |
| 12 | [0.32847, 0.32848] | [3.584e-08, 1.128e-08] | [0.04142857, 0.04142376] | 3.561e-05 | none |
| 13 | [0.32845, 0.32846] | [2.911e-08, 4.434e-08] | [0.04143002, 0.04142971] | 3.378e-05 | none |
| 14 | [0.32847, 0.32848] | [4.271e-08, 4.509e-08] | [0.04142868, 0.04142384] | 3.777e-05 | none |
| 15 | [0.32848, 0.32846] | [3.012e-08, 1.566e-08] | [0.04142389, 0.04142738] | 6.526e-05 | none |
| 16 | [0.32845, 0.32846] | [2.803e-08, 4.442e-08] | [0.04142919, 0.04143001] | 1.008e-05 | none |
| 17 | [0.32848, 0.32848] | [3.180e-08, 1.557e-08] | [0.04142618, 0.04142441] | 1.090e-05 | none |
| 18 | [0.32846, 0.32845] | [4.001e-08, 4.602e-08] | [0.04142746, 0.04143029] | 2.802e-05 | none |
| 19 | [0.32848, 0.32848] | [3.063e-08, 4.533e-08] | [0.04142580, 0.04142473] | 1.878e-05 | none |
| 20 | [0.32848, 0.32846] | [2.274e-08, 4.116e-08] | [0.04142361, 0.04142873] | 7.973e-05 | none |
| 21 | [0.32847, 0.32845] | [4.046e-08, 2.042e-08] | [0.04142606, 0.04143035] | 5.360e-05 | none |
| 22 | [0.32848, 0.32848] | [1.550e-08, 3.002e-08] | [0.04142643, 0.04142422] | 5.724e-06 | none |
| 23 | [0.32848, 0.32846] | [4.595e-08, 2.587e-08] | [0.04142367, 0.04142912] | 8.199e-05 | none |

### Perturbations

32 trials: eight target phases, two displacement scales, and two directions. An initial radial error below half the displacement makes the trial invalid. The ratio is tail radial error RMS divided by initial radial error; the limit is 0.1.

| Trial | Target phase | Scale | Direction | Initial radial error | Tail radial error RMS | Ratio | Phase end | Valid | Passed | Reason |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0.0000 | 0.05 | add | 1.433e-02 | 5.441e-09 | 3.797e-07 | 0.0255 | yes | yes | recovered |
| 1 | 0.0000 | 0.05 | subtract | 1.433e-02 | 1.159e-08 | 8.090e-07 | -0.0263 | yes | yes | recovered |
| 2 | 0.0000 | 0.15 | add | 4.298e-02 | 1.495e-08 | 3.477e-07 | 0.0741 | yes | yes | recovered |
| 3 | 0.0000 | 0.15 | subtract | 4.298e-02 | 6.035e-09 | 1.404e-07 | -0.0819 | yes | yes | recovered |
| 4 | 0.7854 | 0.05 | add | 1.469e-02 | 1.103e-08 | 7.512e-07 | 0.0170 | yes | yes | recovered |
| 5 | 0.7854 | 0.05 | subtract | 1.469e-02 | 8.748e-09 | 5.957e-07 | -0.0190 | yes | yes | recovered |
| 6 | 0.7854 | 0.15 | add | 4.406e-02 | 1.191e-09 | 2.704e-08 | 0.0459 | yes | yes | recovered |
| 7 | 0.7854 | 0.15 | subtract | 4.406e-02 | 1.531e-08 | 3.476e-07 | -0.0638 | yes | yes | recovered |
| 8 | 1.5708 | 0.05 | add | 1.746e-02 | 4.097e-09 | 2.347e-07 | 0.0098 | yes | yes | recovered |
| 9 | 1.5708 | 0.05 | subtract | 1.746e-02 | 1.051e-09 | 6.021e-08 | -0.0113 | yes | yes | recovered |
| 10 | 1.5708 | 0.15 | add | 5.237e-02 | 1.479e-08 | 2.824e-07 | 0.0254 | yes | yes | recovered |
| 11 | 1.5708 | 0.15 | subtract | 5.237e-02 | 7.401e-09 | 1.413e-07 | -0.0390 | yes | yes | recovered |
| 12 | 2.3562 | 0.05 | add | 1.834e-02 | 3.671e-09 | 2.002e-07 | 0.0164 | yes | yes | recovered |
| 13 | 2.3562 | 0.05 | subtract | 1.834e-02 | 1.389e-08 | 7.573e-07 | -0.0177 | yes | yes | recovered |
| 14 | 2.3562 | 0.15 | add | 5.502e-02 | 1.479e-08 | 2.689e-07 | 0.0460 | yes | yes | recovered |
| 15 | 2.3562 | 0.15 | subtract | 5.502e-02 | 1.466e-08 | 2.664e-07 | -0.0577 | yes | yes | recovered |
| 16 | 3.1416 | 0.05 | add | 1.433e-02 | 5.070e-09 | 3.538e-07 | 0.0255 | yes | yes | recovered |
| 17 | 3.1416 | 0.05 | subtract | 1.433e-02 | 1.181e-08 | 8.239e-07 | -0.0263 | yes | yes | recovered |
| 18 | 3.1416 | 0.15 | add | 4.299e-02 | 1.480e-08 | 3.442e-07 | 0.0741 | yes | yes | recovered |
| 19 | 3.1416 | 0.15 | subtract | 4.299e-02 | 6.057e-09 | 1.409e-07 | -0.0819 | yes | yes | recovered |
| 20 | -2.3562 | 0.05 | add | 1.468e-02 | 1.128e-08 | 7.683e-07 | 0.0170 | yes | yes | recovered |
| 21 | -2.3562 | 0.05 | subtract | 1.468e-02 | 8.442e-09 | 5.749e-07 | -0.0190 | yes | yes | recovered |
| 22 | -2.3562 | 0.15 | add | 4.405e-02 | 2.577e-09 | 5.849e-08 | 0.0460 | yes | yes | recovered |
| 23 | -2.3562 | 0.15 | subtract | 4.405e-02 | 2.118e-08 | 4.809e-07 | -0.0638 | yes | yes | recovered |
| 24 | -1.5708 | 0.05 | add | 1.746e-02 | 1.182e-08 | 6.772e-07 | 0.0098 | yes | yes | recovered |
| 25 | -1.5708 | 0.05 | subtract | 1.746e-02 | 1.051e-09 | 6.020e-08 | -0.0113 | yes | yes | recovered |
| 26 | -1.5708 | 0.15 | add | 5.238e-02 | 1.978e-08 | 3.776e-07 | 0.0254 | yes | yes | recovered |
| 27 | -1.5708 | 0.15 | subtract | 5.238e-02 | 7.401e-09 | 1.413e-07 | -0.0390 | yes | yes | recovered |
| 28 | -0.7854 | 0.05 | add | 1.834e-02 | 4.975e-09 | 2.712e-07 | 0.0164 | yes | yes | recovered |
| 29 | -0.7854 | 0.05 | subtract | 1.834e-02 | 1.402e-08 | 7.642e-07 | -0.0177 | yes | yes | recovered |
| 30 | -0.7854 | 0.15 | add | 5.503e-02 | 1.230e-08 | 2.235e-07 | 0.0460 | yes | yes | recovered |
| 31 | -0.7854 | 0.15 | subtract | 5.503e-02 | 1.346e-08 | 2.447e-07 | -0.0577 | yes | yes | recovered |

### Rotation and returns

Rotation numbers are principal-angle increments of z divided by 2 pi, estimated on each block. Return distances are the worst full-state distances over valid starts for each period q, adjacent indices entirely inside each late block.

## Local bifurcation

**Status: supported.** OLS slope of log(final-block mean radius across starts) against log(offset): 0.4988; required band [0.400, 0.600]. Per-start radii are block means [early, late] for each start index, with no best start selected.

| Offset | Gain | Burn | Mean radius | Ratio | Per-start [early, late] |
|---|---|---|---|---|---|
| -0.008 | 1.062588235 | 10000 | 4.6956e-25 | n/a | 0: [8.475e-19, 7.233e-25]; 1: [1.027e-18, 8.768e-25]; 2: [2.189e-19, 1.869e-25]; 3: [4.785e-19, 4.084e-25]; 4: [6.321e-19, 5.395e-25]; 5: [2.403e-19, 2.051e-25]; 6: [6.225e-19, 5.312e-25]; 7: [3.343e-19, 2.853e-25] |
| -0.004 | 1.066588235 | 20000 | 1.4767e-21 | n/a | 0: [1.676e-18, 1.567e-21]; 1: [4.865e-19, 4.548e-22]; 2: [1.600e-18, 1.495e-21]; 3: [1.345e-18, 1.258e-21]; 4: [1.776e-18, 1.660e-21]; 5: [1.417e-18, 1.324e-21]; 6: [2.084e-18, 1.948e-21]; 7: [2.252e-18, 2.106e-21] |
| -0.002 | 1.068588235 | 40000 | 8.8466e-20 | n/a | 0: [2.292e-18, 7.030e-20]; 1: [3.991e-18, 1.224e-19]; 2: [2.162e-18, 6.630e-20]; 3: [2.129e-18, 6.528e-20]; 4: [2.696e-18, 8.267e-20]; 5: [2.777e-18, 8.518e-20]; 6: [3.427e-18, 1.051e-19]; 7: [3.603e-18, 1.105e-19] |
| -0.001 | 1.069588235 | 80000 | 6.5747e-19 | n/a | 0: [2.045e-18, 3.584e-19]; 1: [2.956e-18, 5.180e-19]; 2: [4.614e-18, 8.087e-19]; 3: [5.902e-18, 1.034e-18]; 4: [2.709e-18, 4.748e-19]; 5: [1.850e-18, 3.243e-19]; 6: [4.732e-18, 8.292e-19]; 7: [5.204e-18, 9.120e-19] |
| +0.001 | 1.071588235 | 80000 | 2.9144e-02 | 0.9996 | 0: [2.914e-02, 2.914e-02]; 1: [2.914e-02, 2.914e-02]; 2: [2.914e-02, 2.914e-02]; 3: [2.914e-02, 2.914e-02]; 4: [2.914e-02, 2.914e-02]; 5: [2.914e-02, 2.914e-02]; 6: [2.914e-02, 2.914e-02]; 7: [2.914e-02, 2.914e-02] |
| +0.002 | 1.072588235 | 40000 | 4.1201e-02 | 0.9993 | 0: [4.120e-02, 4.120e-02]; 1: [4.120e-02, 4.120e-02]; 2: [4.120e-02, 4.120e-02]; 3: [4.120e-02, 4.120e-02]; 4: [4.120e-02, 4.120e-02]; 5: [4.120e-02, 4.120e-02]; 6: [4.120e-02, 4.120e-02]; 7: [4.120e-02, 4.120e-02] |
| +0.004 | 1.074588235 | 20000 | 5.8224e-02 | 0.9985 | 0: [5.822e-02, 5.822e-02]; 1: [5.822e-02, 5.822e-02]; 2: [5.822e-02, 5.822e-02]; 3: [5.822e-02, 5.822e-02]; 4: [5.822e-02, 5.822e-02]; 5: [5.822e-02, 5.822e-02]; 6: [5.822e-02, 5.822e-02]; 7: [5.822e-02, 5.822e-02] |
| +0.008 | 1.078588235 | 10000 | 8.2226e-02 | 0.9971 | 0: [8.223e-02, 8.223e-02]; 1: [8.223e-02, 8.223e-02]; 2: [8.223e-02, 8.223e-02]; 3: [8.223e-02, 8.223e-02]; 4: [8.223e-02, 8.223e-02]; 5: [8.223e-02, 8.223e-02]; 6: [8.223e-02, 8.223e-02]; 7: [8.223e-02, 8.223e-02] |

**Local reasons recorded by the runner:**
- none

## Precision gate

Checks rerun four candidate starts and the first local start per offset in extended precision, on the same physical starts. Missing precision checks are inconclusive, not successful.

| Quantity | Value |
|---|---|
| Candidate gate | supported |
| Local gate | supported |
| float64 epsilon | 2.220e-16 |
| longdouble epsilon | 1.084e-19 |
| Candidate checks | [start=0, radius_error=1.665e-16, rotation_error=6.939e-18, passed=yes, start=1, radius_error=2.22e-16, rotation_error=0, passed=yes, start=2, radius_error=1.665e-16, rotation_error=6.939e-18, passed=yes, start=3, radius_error=1.665e-16, rotation_error=6.939e-18, passed=yes] |
| Local checks | [delta=-0.008, start=0, radius_error=2.71e-31, rotation_error=n/a, passed=yes, delta=-0.004, start=0, radius_error=1.006e-30, rotation_error=n/a, passed=yes, delta=-0.002, start=0, radius_error=2.688e-30, rotation_error=n/a, passed=yes, delta=-0.001, start=0, radius_error=3.211e-30, rotation_error=n/a, passed=yes, delta=0.001, start=0, radius_error=2.54e-15, rotation_error=n/a, passed=yes, delta=0.002, start=0, radius_error=6.453e-16, rotation_error=n/a, passed=yes, delta=0.004, start=0, radius_error=4.233e-16, rotation_error=n/a, passed=yes, delta=0.008, start=0, radius_error=3.192e-16, rotation_error=n/a, passed=yes] |

## Run

**Candidate.** Gain g = 1.2 with b = 0.6 and alpha = 0.15. Seed 5731891. 24 candidate starts drawn uniformly from [-1, 1] squared; the first is the reference sample and the rest are held out. Burn-in 8192 arrivals, then two blocks of 8192.

**Local.** eight signed offsets from g* = 1.070588. eight starts per offset, with uniform angle and initial modal radius in [0.002, 0.01]. Burn-in is ceil(80 / |offset|), then two blocks of 4096 arrivals.

**Precision.** The first four candidate starts and the first local start per offset are rerun in NumPy longdouble.

**Replay.** `uv run --locked python -m archetypal_dynamics.geometry --config experiments/001d-geometry/config.json --out NEW_DIR`, into a new, empty output directory. A populated directory is refused.

**Archived artifacts.**
- [summary.json](summary.json): frozen summary: theory, candidate, local and precision statuses and numerics
- [config.json](config.json): configuration used for this run
- [protocol.md](protocol.md): frozen protocol
- [analysis.md](analysis.md): analytical baseline, written before numerical confirmation
- [manifest.json](manifest.json): SHA-256 of config, protocol, analysis and lock; source and dependency versions; RNG addressing; index of the compressed state arrays
- [starts.csv](starts.csv): one row per candidate start: block radii, errors, rotations, drift, reason
- [perturbations.csv](perturbations.csv): one row per radial or phase perturbation trial
- [returns.csv](returns.csv): one row per period q: worst full-state return distance
- [local.csv](local.csv): one row per signed local offset: burn-in, block radii, ratio, slope contribution

## Figures

![Candidate phase portraits](candidate_phase.png)

Figure 1. Illustrated candidate paths (fixed subset). Left: (x, h) block 2 orbits of the first four starts, with the first late point marked. Right: modal radius across burn-in and both blocks, log scale, with block edges dotted.

![Local trajectories](local_trajectories.png)

Figure 2. Local linear modal radius for each signed offset and every start. Burn-in is grey, block 1 pale blue and block 2 pale orange. Each title gives the offset and gain.

![Perturbations](perturbations.png)

Figure 3. Perturbation trials for the candidate orbit. Upper left: radial error from the reference against transition, log scale. Upper right: time-matched phase difference. Lower left: tail-to-initial ratio per trial against the recovery limit; grey crosses mark invalid trials. Lower right: counts and invalid reasons.

![Rotation and returns](rotation_returns.png)

Figure 4. Left: rotation numbers per start for block 1 (circles) and block 2 (squares), with the observed range shaded. Right: worst full-state return distance by period q, log scale, against return_error_max; the best lag is starred.

![Eigenvalue crossing](eigenvalues.png)

Figure 5. Eigenvalues of the origin Jacobian over the configured local grid around g*. Left: moduli against gain, with the unit circle. Centre: the positive-imaginary eigenvalue on the complex plane, coloured by gain. Right: its argument with the resonance angles 2 pi / k for k = 2, 3 and 4 dashed.

![Amplitude scaling](amplitude_scaling.png)

Figure 6. Left: final-block modal radius against positive offset, log-log, with every start, block means (diamonds) and the sqrt((1 - alpha) offset) reference. Centre: each start's ratio to that reference, with the configured band shaded. Right: block radii below g* against the origin tolerance.

## Limits and interpretation

- Finite horizons and sampled starts only. Block consistency, one-step invariance and recovery are checks on these samples. They do not prove global attraction or the absence of other sets.
- A periodic point set is a finite-sample reference. Its reference-set errors measure consistency with sampled periodic points. They do not establish an invariant curve.
- The attracting-lock screen is numerical evidence for an attracting period-q orbit from sampled starts. Strong angular coverage with no low-order closure does not demonstrate irrationality. High-order locking, slow transients and precision effects can remain unresolved.
- The local conclusion is local to g*. It does not classify motion on the curve and it is not continuation to g = 1.2.
- Perturbation recovery is a finite test around the reference and the sampled phases. It is not a synchronisation gate.
- Divergence between nearby trajectories is not reported as sensitivity or a Lyapunov estimate. No chaos claim is made.
- A low radius, or an all-origin outcome, does not support oscillatory organisation. Affected starts are reported, not redrawn.
- No inference about archetypes, psychology, narrative, human populations or inheritance is drawn. This run contains no story and no human data.

## Context and links

- [Neimark-Sacker bifurcation](http://www.scholarpedia.org/article/Neimark-Sacker_bifurcation): the local theorem applied at g*. These numerics do not verify the theorem.
- [Protocol](protocol.md) and [analytical baseline](analysis.md): frozen before generation; copies are archived with this run.
- Milestone 1C findings (experiments/001c-mechanism/findings.md): zero-drive oscillations at g = 1.2 in 32 of 32 pairs. Those finite observations did not classify the motion.
