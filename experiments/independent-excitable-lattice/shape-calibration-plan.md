# Shape calibration: noiseless oracle, then fresh point samples

This is synthetic measurement work only. The [earlier failed validation](precision-calibration-results.md) stays on record. Do not run either emergence model unless the complete measurement gate passes, including support, count and geometry validation in the comparison domains.

## Ground truth without observation noise

Use continuum intensities \(1+A\cos\phi+H\cos(2\phi+\psi)\) on the 48 × 48 torus, with axial or diagonal integer waves. Compare sign reversal (\(\psi=\pi\)) and quadrature (\(\psi=\pi/2\)) to \(\psi=0\). Changing the common phase or translating the wave is a match; changing \(\psi\) is not equivalent to that translation. The pair statistics in the phase-averaged ideal are the same for all three shapes. This panel does not claim to cover shapes with identical third-order statistics.

Compute the third central moment of the three circular-probe averages under uniform phase and common probe angle. With \(q=2\pi|k|/48\), disk radius \(b\), \(D(z)=2J_1(z)/z\), separation \(r\), and included angle \(\eta\), the exact continuum profile is

\[
\frac{A^2H\cos\psi}{4}D(qb)^2D(2qb)
\left[2J_0(qr\sqrt{5-4\cos\eta})+J_0(qr\sqrt{2+2\cos\eta})\right].
\]

The three terms come from assigning the second harmonic to each vertex in turn. Verify numerically against a separate direct angle-and-phase quadrature at the fixed radii and triangles, and verify a common phase shift does not change the moment. The Bessel averages follow [DLMF 10.9](https://dlmf.nist.gov/10.9). Report exact distances on the two previous wave laws (development and failed holdout), and on the new holdout laws below. A noiseless distance smaller than the earlier triple ceiling (0.00933) is a miss at that decision margin, even with infinite samples.

Compare global RMS over the nine wide-probe coordinates to the maximum of the three within-separation RMS values (each across all three triangle angles). The revised score uses every fixed separation and does not switch to the winning triangle or distance after validation. Its output is invariant under common rotations in the continuum ideal; the torus and discrete supports still require empirical checks. The rationale is to avoid averaging an informative scale together with scales of weak or cancelling response. Compare old and revised scores, not the best feasible score per case.

## Sampling check and fresh validation

For each observation use the radius-two probe and either six or twelve independent 128-frame records; compare these nested budgets as a diagnostic and use twelve for the held-out decision. Use the same lattice and continuous fixed-count renderers as before. Development: 16 blocks at each count (184 or 92), with independent lattice–lattice, continuous–continuous and cross-support matches and cross-support sign-flip and quadrature nonmatches. Use \(A=.55,H=.155,\omega=.20\); each block contains either axial waves or diagonal waves (alternating, eight each). Estimate replicate RMS distances separately within each support for both budgets. Estimate the signed systematic cross-support excess using squared **global RMS** distances, not squared max scores (the replicate decomposition does not apply to the max). Report the false-match rates for the original ceiling as a diagnostic.

For each count separately set a revised max-score threshold using the same fixed quantile rule as the preceding study: the midpoint between the 95th percentile of pooled development matches and the smaller of the two 10th percentiles of development nonmatches, when separated; otherwise use match 95 and flag overlap. Never change it in validation. Thresholds describe these calibration contrasts, not a universal difference-in-shape margin.

Validate on fresh probe and point seeds and a distinct law \(A=.51,H=.18,\omega=.23\). At each count run 32 independently seeded blocks, alternating between an axial wave and a diagonal wave (16 each). Use randomized orientation, phase and samples within each of the three match families. Nonmatches independently vary only the relative harmonic phase (sign and quadrature); score each family and orientation separately. Require at least 15/16 accepted matches and at most 1/16 accepted nonmatches in every reported stratum, at both counts. Report the exact results even on failure. These are screening rules, not simultaneous confidence bounds. No threshold, scale, orientation or density is selected from the holdout. A pass on this restricted shape panel would still not certify the bounded-disk geometry, count variation, identity-preserving time tracks or the full combined decision.

Development and holdout have near-equal \(A^2H\) (0.0468875 and 0.046818 respectively), so the expected contrast strength changes by less than 0.2% within an orientation and phase contrast. This avoids confounding the fresh renderer test with a weaker synthetic signal.
