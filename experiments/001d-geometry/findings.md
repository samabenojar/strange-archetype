# Milestone 1D findings

**Local bifurcation established analytically; numerical agreement supported.** For the autonomous two-state model, the origin undergoes a nondegenerate supercritical Neimark–Sacker bifurcation at g*=91/85≈1.070588. The complex-pair modulus crosses with derivative 0.425, orders 1–4 are nonresonant, and the first Lyapunov coefficient is −1/2 in the [documented modal convention](analysis.md). The local theorem gives an attracting invariant curve just above the crossing; it does not classify motion on that curve. The independently seeded local grid agreed with the prediction: all negative-offset runs decayed within tolerance, all positive-offset runs passed the amplitude and drift checks, and the log–log radius slope was 0.49882 (prediction 0.5).

| Candidate test at g=1.2 | Decision | Observed evidence |
|---|---|---|
| Attraction to a common geometric set | Supported | All 23 held-out starts agreed with the reference radial graph in both late blocks. Maximum relative RMS error 4.84e−8; sampled one-step invariance error 2.23e−8. |
| Transverse stability | Supported | 32/32 inward and outward perturbations returned within the prescribed tolerances. Largest tail-to-initial error ratio 8.24e−7. A final time-matched phase offset reached 0.0819 rad despite geometric recovery. |
| Motion classification | Inconclusive (unresolved) | Rotation estimates covered 0.0414236–0.0414304 turns per transition. No lag through 256 met the frozen return tolerance: best worst-case return was 0.00544 at lag 169, versus 1e−8 required. The bounded attracting-lock screen was unsupported; irrational rotation and periods beyond the search were not established or excluded. |

Both extended-precision gates passed. These finite computations support attraction toward a common closed, approximately invariant set over the sampled starts and perturbations, not global attraction or rigorous invariance at g=1.2. No continuation from the local invariant curve to g=1.2 was tested. Neither chaos nor a forced predictive advantage was established. Milestone 1C remains unsupported; do not advance to agent-based Milestone 2 on this result.

[Protocol](protocol.md) · [Generated report and six figures](results/report.md) · [Replay manifest and state archive index](results/manifest.json) · [Machine-readable results](results/summary.json)
