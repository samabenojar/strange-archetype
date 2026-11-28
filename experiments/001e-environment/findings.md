# Milestone 1E findings

**Independent histories reproduced the same broad state distribution at nominal forcing, but did not preserve the deterministic oscillatory geometry at the frozen level.** See the [frozen protocol](protocol.md), [full report and seven figures](results/report.md), [simulation manifest](results/manifest.json), and [publication manifest](results/publication-manifest.json).

| Question | Decision | Evidence |
|---|---|---|
| A: Finite impulse recovery | Supported | All 96 phase/magnitude trials returned durably within 1–65 steps after forcing stopped. Final phase differences from matched unforced trajectories reached 1.20 radians. |
| B: Continuous-noise robustness at σ=.5 | Unsupported | 0/32 pairs passed (95% Wilson interval 0–.107). Median member occupancy of the .10 tube was .308, below the required >.50. |
| C: Cross-history consistency at σ=.5 | Supported | 32/32 pairs passed (95% Wilson interval .893–1); median pair total variation was .0449 versus the .10 cutoff. This is repeatability of a finite-window distribution, not synchronization or concentration on the deterministic reference. |
| D: Specificity against simpler controls at σ=.5 | Unsupported | 0/32 joint successes for each control. The candidate occupied the reference tube more often than the linear and ablated controls, but less often than the stable-gain nonlinear baseline. No contrast cleared the temporal effect margin in any nominal pair. |

Median candidate occupancy of the .10 tube was 1.000, .964, .550, .308, and .211 at σ=0, .05, .20, .50, and .90, respectively. Weak forcing cleared the descriptive robustness and all-control criteria. Moderate forcing cleared the descriptive robustness criterion, but not the joint control criterion: the ablated contrast failed. These cells do not replace the nominal outcome or locate a noise threshold.

The reference, deterministic coverage, seed and numerical gates passed. No outcome depended on doubling the polygon resolution. The reference was reproduced bit-for-bit from Milestone 1D before the run. Prior results are unchanged: Milestone 1C did not meet its noisy prediction criterion, and periodic versus quasiperiodic motion at g=1.2 remains unresolved.

**Recommendation:** Do not start agent-based Milestone 2. Independently confirm the weak-forcing result against amplitude-matched alternatives before testing a separately defined higher-order structure. A reproducible state distribution is not evidence that recurrent sequences form a reproducible higher-order organization.
