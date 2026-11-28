# Mathematical baseline and motivation (before confirmation)

## Archived observation

Read the `impulses` arrays in [Milestone 1B's archived cells](../001b-diagnostics/results/report.md#mechanism-baseline-sweep-and-impulse-responses). The calculation excludes index 0 and uses RMS over the first and last 32 of 128 arriving states. At fixed b=0.6, alpha=0.15, with initial (0,0) and no forcing after the first impulse:

| Gain | Input | Early RMS | Late RMS | Sign changes |
|---:|---:|---:|---:|---:|
| 0.95 | 0.25 | 0.09842395 | 0.00051778 | 13 |
| 0.95 | 1.00 | 0.25544543 | 0.00114566 | 13 |
| 1.20 | 0.25 | 0.33582517 | 0.44338688 | 10 |
| 1.20 | 1.00 | 0.46577601 | 0.43438755 | 10 |

The last-quarter persistence happened with zero continuing drive, but these were only two impulse amplitudes and one initial state in a selected exploratory cell. The archived prediction probe scored about −0.037 on the linear control: estimation cost of extra regressors, not the numerical undefined-gain floor. The [Milestone 1](../001-memory/results/report.md) recurrence result and [Milestone 1B](../001b-diagnostics/results/report.md) decisions remain unchanged.

## Fixed points, Jacobian, and local stability

With e=0 and alpha>0, fixed points satisfy h=x and x=tanh((g−b)x). For x>0, atanh(x)/x strictly increases from 1 to infinity: it is the average of the increasing function 1/(1−t²) on [0,x]. Thus for g−b≤1 the origin is unique, and for g−b>1 there are exactly two additional opposite fixed points. At both frozen gains (0.95 and 1.2, b=0.6), g−b<1. At feedback ablation with g=1.2 the two nonzero fixed points exist, so late nonzero x by itself is not oscillation.

For u=gx−bh+e, the derivative of the update with respect to the old state is:

```
J(x,h;e) = [[g d, −b d], [alpha, 1−alpha]],  d = 1−tanh(u)^2.
```

At a fixed point d=1−x², and at the origin with e=0, d=1. Its trace and determinant at the origin are T=g+0.85 and D=0.85g+0.09. The strict unit-disk conditions are 1−D>0, 1−T+D>0, 1+T+D>0 (the real quadratic has both roots inside the disk). For nonnegative gain, the active boundary is g*=(1−0.09)/0.85=1.0705882353. At g* the discriminant T²−4D is negative and the complex pair crosses modulus one. The origin's local change in linear stability is exact; this analysis does not establish a nonlinear bifurcation type or an invariant closed orbit.

| Gain | Eigenvalues at origin | Modulus | Local deterministic implication |
|---:|---|---:|---|
| 0.95 | 0.90 ± 0.295804i | 0.947365 | nearby damped oscillatory response |
| 1.20 | 1.025 ± 0.243670i | 1.053565 | oscillatory growth of sufficiently small perturbations, until linearisation fails |

For e=0 the origin itself stays exactly at zero; repulsion only concerns perturbations. A nonzero noisy state does not have the origin Jacobian; Gaussian forcing can also maintain oscillatory variability in a stable linear system. Hence the two tests: zero-drive finite-window persistence across fresh initial conditions, and noisy predictive advantage against controls. Unequal forcing is not used to measure sensitivity to initial conditions.

## Stable linear comparison

An identity-response model at g=1.2 with the original b and alpha is unstable: its divergence cannot be a comparison win. The frozen alternative uses the same state equations with identity response and same alpha, with complex eigenangle theta from candidate J(0,0;0), and modulus r from baseline J(0,0;0). Set g_L=2r cos(theta)−(1−alpha), b_L=[r²−g_L(1−alpha)]/alpha. The poles are precisely r exp(±i theta); r<1 ensures bounded variance under independent finite-variance drive. This is a frequency-matched damped reference with the same input channel, not an exact match to all lag, variance or nonlinear response properties. It is specified analytically without fitting candidate trajectories.
