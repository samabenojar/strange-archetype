# Bispectrum calibration on the small periodic square

This synthetic screen follows the [failed circular-probe shape calibration](shape-calibration-results.md). Its smallest targeted shape change is a relative Fourier phase shift of π/2 in a component of amplitude at least 0.14, with both interacting components of amplitude at least 0.36. Shifts and all eight symmetries of the square count as matches. A phase change preserves the Fourier power and changes the arrangement of crests or peaks. Use π/2 and π as distinct nonmatch families and never pool their acceptance counts.

## Statistic

For each frame on the 48 × 48 torus, use the observed point coordinates directly. For a zero-sum frequency triad `(a, b, c)`, write \(S(k)=\sum_j e^{-2\pi i k\cdot x_j/48}\) for \(n\) observed points. Compute

\[
B(a,b,c)=\operatorname{Re}\frac{S(a)S(b)S(c)-|S(a)|^2-|S(b)|^2-|S(c)|^2+2n}{n(n-1)(n-2)}.
\]

The correction excludes terms that reuse a point. For independent continuous samples it targets the population Fourier triple product. Lattice samples depend on one another, so check the two supports empirically. The phases from a common translation cancel in each product. Sum over the unique unordered triads in each square-symmetry orbit. Use three fixed coordinates from the generating pairs `((2, 0), (2, 0))`, `((2, 2), (2, 2))`, and `((2, 0), (0, 2))`, with the third frequency equal to minus their sum. An orbit sum retains the full real contribution from an active direction and its inverse, regardless of orbit size. Use the maximum absolute coordinate difference between two frame-averaged profiles. Translation invariance and phase sensitivity motivate the bispectrum. [Bendory et al.](https://arxiv.org/abs/1705.00641)

Before rendering, verify against an explicit distinct-index sum, a translated and square-transformed point cloud, and exact Fourier coefficients. Require an oracle distance equal to \(ABH/4\) for quadrature and \(ABH/2\) for reversal in the affected orbit, where \(A,B,H\) are the amplitudes at the interacting frequencies. For the wave \(A=B\). Check a uniform field has a zero oracle profile. As a diagnostic, record the oracle distance for a harmonic wave with fundamental `(3, 0)` and report any blind spot.

## Synthetic observations and decisions

Use independent frames at a fixed count of 92 or 184. Each observation has 128 frames. Score the first 32 frames descriptively to check the effect of budget. For each comparison use independently sampled points, independent uniform origins on the torus, and independent uniform square symmetries. Translate each field at its declared constant velocity. Draw continuous points by rejection and lattice points by random-order systematic sampling with prescribed first-order inclusion probabilities.

Test three strata independently on both counts. Each stratum uses a common density law within each comparison, with only the specified phase change in a nonmatch.

| Stratum | Frequencies | Development amplitudes | Fresh holdout amplitudes |
| --- | --- | --- | --- |
| Axial wave | (2,0), (4,0) | .52, .15 | .49, .17 |
| Diagonal wave | (2,2), (4,4) | .52, .15 | .49, .17 |
| Two-dimensional pattern | (2,0), (0,2), (2,2), nuisance | .38, .37, .15, .06 | .36, .39, .16, .06 |

The targeted mode is the second harmonic for waves and the sum frequency (2,2) for the two-dimensional pattern. Nuisance frequency and phase are (1,2) and 0.37 rad in development, (3,1) and −0.62 rad in holdout. The base phases of the targeted mode and other modes are zero. Velocities are (0.23, −0.31) and (−0.37, 0.19) lattice spacings per frame in development and holdout. Every intensity is one plus the sum of the specified cosine terms.

Use 16 development blocks and 32 independent holdout blocks per stratum and count. In each block compare independent lattice–lattice and continuous–continuous matches, plus lattice–continuous matches, quadrature nonmatches and sign-reversal nonmatches. Reuse one baseline observation per support within a block. Apply the same quantile rule as the previous calibration at each count. Pool the three match categories and strata for match q95. Take the smallest q10 across the six phase-change-by-stratum groups. Use their midpoint if separated. Otherwise freeze match q95 and flag overlap. The same threshold applies to all strata of that count.

The gate requires a development gap at both counts and, in every 128-frame holdout stratum, at least 29/32 accepted matches of each support pairing and no more than 3/32 accepts of each phase change. An accept means distance at or below the threshold. These are screening rules. The count, orbit, threshold, phase changes and frame budget are fixed before generating holdout data. Report the 32- and 128-frame distances, thresholds and exact acceptance counts. Use the [recorded configuration](bispectrum-calibration.json) for the independent phase seeds.

This panel covers three fixed Fourier triads and square symmetries. Other wavelengths, rotations that do not preserve the torus, bounded disks, varying counts, persistent identities and the joint spatial and temporal gate remain outside its scope. Candidate generation requires the full measurement gate.
