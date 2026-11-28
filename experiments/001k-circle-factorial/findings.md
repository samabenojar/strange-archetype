# 001K circle factorial findings

With twist off, the revised noise response lowered late signed alignment by 0.278. Its adjusted interval lay wholly below the frozen −0.20 meaningful-effect margin. The other simple effects and the interaction were unresolved. Every contrast passed the validity gates.

| Effect on steps 769–1024 | Estimate | Adjusted interval | Frozen decision |
|---|---:|---:|---|
| Noise response with twist off | −0.278 | [−0.332, −0.227] | Meaningful negative effect |
| Noise response with twist on | −0.198 | [−0.245, −0.151] | Unresolved |
| Twist with original input | −0.204 | [−0.259, −0.150] | Unresolved |
| Twist with revised noise response | −0.124 | [−0.173, −0.076] | Unresolved |
| Interaction on the four-arm mask | +0.080 | [+0.019, +0.139] | Unresolved |

Every observation was eligible in the decision window. The largest adjusted amplitude-error upper bound was 0.0175 against the 0.10 limit. The minimum per-block support was 95.96%. Early-window alignment was 0.978–0.995 across arms and was descriptive.

The component effect applies within the archived circle family over the specified late window. The candidate was outside this factorial, so the [001J candidate–revised decision](../001j-phase-rematch/confirmation-results/report.md) remains unresolved.

See the [frozen protocol](protocol.md), [summary](results/summary.json), and [run manifest](results/manifest.json).

Reproduce from the repository root with a fresh output path.

```sh
uv run python -m archetypal_dynamics.circle_factorial \
  --protocol experiments/001k-circle-factorial/protocol.md \
  --out /tmp/001k-circle-factorial-replay
```
