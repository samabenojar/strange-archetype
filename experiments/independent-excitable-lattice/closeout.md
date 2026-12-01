# Independent excitable lattice closeout

**Closed 2026-12-01.** The small-torus mechanism comparison is complete.
The frozen assay distinguished the two mechanisms by gap coherence.
Literal disappearance and return and the broader equivalence claim remain
unresolved.

| Phase | Decision |
| --- | --- |
| [Feasibility and cadence](recurrence-validation-results.md) | A 92-point budget was feasible. Wider spacing improved information per observed mover frame. The first labelled recurrence rule failed fresh validation. |
| [Support and disappearance](support-disappearance-results.md) | Conditioning on distinct lattice sites accounted for more of the signed shift than grid placement. The combined rule missed returns and accepted some phase replacements. |
| [Endpoint identity](endpoint-identity-results.md) and [endpoint windows](endpoint-window-findings.md) | The complex Fourier score reduced replacement accepts. The 192-frame endpoint rule cleared development, while the combined rule still missed one mover cell. |
| [Gap absence](gap-absence-findings.md) | The frozen 192/64/192-frame rule passed all 12 stationary synthetic holdout cells, with 29–32 true returns per cell and zero false accepts across 2,304 negative path evaluations. All five misses among 384 known returns came from endpoint shape identity. |
| [Mechanism comparison](mechanism-return-findings.md) | The frozen rule called 12/12 lattice runs and 0/12 adaptive-mover runs across four blocks and three start families on the 48 × 48 torus. All 24 populations met the point budget. |

Average within-frame gap power exceeded the endpoint-presence floor in
10 of 12 lattice records. Rigid translation alone triggered all 15
transport controls whose endpoints cleared presence. The comparison
therefore establishes a difference in Fourier coherence on the scheduled
observations. A claim of physical disappearance would require separating
transport-induced phase change from a loss of within-frame structure.
The 96 × 96 torus, disk, independent-dynamics ablations, and cross-mechanism
equivalence remain outside this closed study.

The archived [population scores and counts](mechanism-return-results/populations.json.gz),
[summary](mechanism-return-results/summary.json), and [manifest](mechanism-return-results/manifest.json)
support the recorded comparison at `fd59600`. The follow-up motion-transfer
and motion-aware detector work has its own branch history.
