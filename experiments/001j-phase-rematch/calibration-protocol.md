# Frozen calibration protocol: 001J revised control

**Frozen before running any 1J calibration or validation.** Read with `calibration.json`. Milestone 1I's fitted circle matched held-out angular and radial input responses (4.20%, 3.62%) but failed amplitude-to-phase twist (25.91% vs 15%) and the natural-run offset-clipping gate (4/64 runs, all offset clipping). This calibration builds a revised control and validates it independently. It generates no phase-kick trajectory and tests no phase retention. All 1I code, protocol, fingerprints and outputs are preserved unchanged.

## Pinned inputs

`../001i-noise-response/config.json` must hash to `base_config_sha256`. The archived 1H summary and the 1D reference are resolved relative to **1I's** config directory and verified by the hashes in that file. The candidate, modal coordinate, reference, circle radius `Rbar`, contraction `rho`, base rotation `omega` and control input `u` come from there. Require positive finite circle parameters with `0<rho<1` and reference mean radius equal to `Rbar` within the 1I kick tolerance. No 1I retention data is used to fit or select anything.

## Revised circle

With `phi=arg(z)` (`arg(0)=0`), `r=|z|`, `d=.6 tanh((r/Rbar-1)/.6)`, `v=4 tanh(xi/4)` and `F(phi)=[1,cos phi,sin phi,...,cos 5phi,sin 5phi]`:

- twist = sum of `[d,d^2,d^3] x F` terms (coefficients `(3,11)`);
- angular and log-radial responses = `[v, v d, v d^2, v^2, v^3] x F` terms (coefficients `(5,11)` each);
- next angle `phi+omega+twist+angular`; next radius `(Rbar+rho(r-Rbar)) exp(log_radial)`.

At `xi=0` on the circle the unforced radial law and rotation are unchanged. Features are bounded and smooth: no clip, no radius floor, positive radii for `0<rho<1`. Smoothness is not a claim of tail accuracy.

## Probes and fit

Probes start the candidate at `R(phi)(1+offset)` and the circle at `Rbar(1+offset)`, phase `(j+shift)2pi/64`. Fit: shift .125, offsets `[-.24,-.16,-.08,0,.08,.16,.24]`, innovations `[-3,-2,-1,1,2,3]`. Held-out validation: shift .625, offsets `[-.21,-.13,-.04,.04,.13,.21]`, innovations `[-2.75,-1.75,-.75,.75,1.75,2.75]`. Targets (principal-argument angles): twist = unforced angle at offset minus offset 0 (fit once per phase and offset); angular = forced minus unforced arrival angle; log-radial = `log(|forced|/|unforced|)`. Unweighted float64 `lstsq(rcond=None)`. Require ranks `(33,55,55)`, finite coefficients and all candidate and revised zero, unforced and forced arrivals at least `.10 Rbar`.

**Probe gate.** On held-out probes, computed from actual updates in original units (twist and angular principal arguments; radial `(|forced|-|unforced|)/Rbar`), each of the three relative errors `||pred-target||/||target||` must be finite and at most .15. The original control's errors are diagnostic only. No fallback fit. Validation outcomes never select a model, coefficients or cutoffs.

## Natural validation

64 runs, PCG64 `SeedSequence([641938703,0,replicate,0,stream])`: stream 0 two uniforms on `[-.9,.9]`, stream 1 8192 standard normals; innovations finite and unique. Candidate, original circle (1H `advance`) and revised circle share starts and innovations. Burn 4096, retain arrivals 4097-8192. Each circle's pooled RMS within 5% of the candidate; each system's occupancy of `[.75,1.25] Rbar` at least .10; all data finite; revised retained radii positive. Per-run and maximum fractions of retained transitions with `|r/Rbar-1|>.24` or `|xi|>3` (separate and union, state before transition) are reported as extrapolation diagnostics. They do not define validity and are not clamp rates. 1I's clamp-count gate is historical and is not replaced by a post hoc threshold.

## Outcome

`eligible_for_confirmation` is the conjunction of the probe gate and the natural gate. Scientific failure exits 0 with the actual gate results. Invalid frozen inputs or a non-empty output exit nonzero before simulation. If the calibration fails, no second variant is fitted on these held-out data and no threshold is relaxed.
