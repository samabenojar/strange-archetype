# Milestone 1E supplement: Independent replay and control consistency

This supplement does not change the [frozen protocol](protocol.md), [published results](results/report.md), or decisions: A supported, B unsupported, C supported, D unsupported.

## Full command-line reproduction

Ran both commands in the locked environment into a fresh temporary directory, using the frozen configuration, original seed 80476339, and archived 1D reference. The simulation did not read the published 1E noise, forcing, or states. It generated them again from the frozen inputs.

```sh
uv run --locked python -m archetypal_dynamics.environment \
  --config experiments/001e-environment/config.json \
  --reference experiments/001d-geometry/results \
  --out "$NEW_DIR"
uv run --locked python -m archetypal_dynamics.environment_report "$NEW_DIR"
```

All 15 numerical/archival artifacts and all 9 publication artifacts matched the archived results byte-for-byte. The two manifests also matched, including their source and reference fingerprints and runtime metadata. Independently checking decompressed contents confirmed matching dtypes, shapes, and bytes for all 32 arrays in seven NPZ archives, including innovations, applied forcing, and full-state trajectories. Frozen decisions and all seven figures reproduced. This establishes end-to-end reproducibility under the recorded software environment, not portability across numerical libraries or independent scientific evidence from new seeds.

## Descriptive control comparison

For each condition and forcing level, compare members 0 and 1 within each of the 32 independent pairs. Use the archived `joint_counts` from [`members.json`](results/members.json): the same 24 bins, formed by crossing eight candidate-reference angular sectors with three distance bands, and the same 4,096 retained arrivals per member. Compute total variation (TV) as half the sum of absolute differences between normalized bin counts, then apply the original descriptive cutoff TV ≤ 0.10. All candidate TV values exactly reproduced [`pairs.json`](results/pairs.json). Members have independent histories within each pair; matching the innovations across conditions for the same member makes candidate–control comparisons paired. No new decision rule or significance test was applied.

Cells show **median TV / pairs meeting the cutoff** (out of 32). Lower TV means more similar within-condition histograms, not greater similarity to the deterministic reference.

| Forcing σ | Candidate | Stable gain (g=.95) | Stable linear resonator | Feedback ablation (b=0) |
|---:|---:|---:|---:|---:|
| 0 | .0020 / 32 | .0012 / 32 | .0010 / 32 | .0000 / 18 |
| .05 | .0374 / 32 | .0186 / 32 | .0255 / 32 | .0000 / 17 |
| .20 | .0469 / 32 | .0452 / 32 | .0496 / 32 | .0955 / 17 |
| **.50** | **.0449 / 32** | **.0447 / 32** | **.0369 / 32** | **.0594 / 30** |
| .90 | .0360 / 32 | .0377 / 32 | .0295 / 32 | .0441 / 32 |

At nominal forcing, the stable-gain and linear controls both matched the candidate's 32/32 count; the resonator had lower median TV. The median paired candidate-minus-control TV differences were −.0001 against stable gain, +.0056 against the resonator, and −.0109 against ablation. Thus the C result establishes within-condition repeatability at the chosen binning and horizon, **not repeatability unique to the candidate**. It neither demonstrates stationarity nor shows that different conditions share the same state distribution. The weaker ablation consistency also shows the cutoff is not automatic: at σ=0 and .05, respectively, 14 and 15 ablation pairs had TV=1, exactly the pairs with opposite signs of the two histories' mean response. A zero median conceals those splits.

## Supplemental robustness check: common physical state-space grid

Recomputed TV for each archived pair at every frozen noise level. No simulations were rerun for this comparison. Use a single Cartesian grid in raw `(x,h)` coordinates, with quarter-unit cells centered on integer multiples of 0.25, including zero. Both axes have the same finite edges from −1.875 to +1.875, at intervals of 0.25, plus one overflow bin at each end (17 bins per axis). Interior edges belong to the bin on their right. This grid does not use the candidate reference, data-fitted bounds, per-model scaling, or per-pair alignment. It preserves all 4,096 retained arrivals per member, including those outside the finite grid.

Cells show **median TV / pairs with TV ≤ 0.10** (out of 32), as in the candidate-reference table above. The cutoff is shown only for comparison: it is not calibrated for the new grid, and these are not new pass/fail decisions.

| Forcing σ | Candidate | Stable gain (g=.95) | Stable linear resonator | Feedback ablation (b=0) |
|---:|---:|---:|---:|---:|
| 0 | .0022 / 32 | .0000 / 32 | .0000 / 32 | .0000 / 18 |
| .05 | .0247 / 32 | .0190 / 32 | .0310 / 32 | .0498 / 17 |
| .20 | .0515 / 32 | .0414 / 32 | .0815 / 30 | .1077 / 14 |
| **.50** | **.0643 / 32** | **.0563 / 32** | **.1395 / 0** | **.0818 / 29** |
| .90 | .0646 / 32 | .0559 / 32 | .1378 / 0 | .0728 / 30 |

At nominal forcing, the stable-gain control remains at 32/32 under the descriptive cutoff and has a lower median TV than the candidate. The linear resonator's count drops from 32/32 on the reference bins to 0/32 on the common grid. That drop does not establish a loss of cross-history consistency: the [length-matched comparison below](#grid-occupancy-length-matched-tv-and-overflow-diagnostics) shows that its higher TV is already present within individual runs. Ablation remains close by the descriptive count (30/32 on the reference bins, 29/32 on the common grid), with higher median TV than the candidate on both.

**Decision: retain the frozen C pass; mechanistic discrimination from C remains unresolved.** Milestone 1E demonstrated deterministic computational reproducibility of the pipeline and repeatability of the candidate's binned distributions across independent histories. Simpler stable dynamics can also show that repeatability; C alone does not establish that the candidate's feedback regime is necessary. In particular, the stable-gain control retains feedback, so that contrast does not isolate feedback itself. The common-grid analysis is supplemental and does not replace frozen C or alter the separate unsupported D decision.

All five input archive hashes matched the original manifest. The 1,280 histograms from edge indexing and integer counts matched `numpy.histogram2d` independently, with no dropped arrivals. To reproduce the common-grid table from the repository root:

```sh
uv run --locked python - <<'PY'
import json
from pathlib import Path
import numpy as np

root = Path("experiments/001e-environment/results")
cfg = json.loads((root / "config.json").read_text())
edges = np.r_[-np.inf, np.arange(-15, 16, 2) / 8, np.inf]
n = cfg["samples"]
for i, sigma in enumerate(cfg["sigmas"]):
    with np.load(root / f"noise-{i}.npz") as archive:
        states = archive["states"][..., cfg["burn"] + 1:, :]
    for label, pairs in zip(("candidate", "baseline", "linear", "ablated"), states, strict=True):
        l1 = []
        for pair in pairs:
            left, right = [np.histogram2d(*member.T, bins=(edges, edges))[0] for member in pair]
            assert left.sum() == right.sum() == n
            l1.append(np.abs(left - right).sum())
        l1 = np.asarray(l1)
        print(f"{sigma:g} {label:9} {np.median(l1 / (2*n)):.4f} / {np.count_nonzero(5*l1 <= n)}")
PY
```

## Grid occupancy, length-matched TV, and overflow diagnostics

Occupied-cell counts and Shannon entropy in bits are computed per member on the full 4,096-arrival histogram, including overflow cells, then summarized by the median across 64 members. Entropy describes the binned state distribution, not temporal entropy. For each pair, average two within-run TVs (first vs. second 2,048 arrivals in each member) and two between-run TVs (members compared separately in the first and second halves). Summarize these pair averages and their paired differences by medians across 32 pairs. Equal-length contiguous blocks retain serial dependence; within-run TV measures finite-window variability and possible drift, not a calibrated same-law sampling floor. There is no assumption that a run's two halves are independent.

| σ | Model | Occupied cells | Entropy (bits) | Within-run TV | Between-run TV | Paired Δ (between − within) |
|---:|---|---:|---:|---:|---:|---:|
| 0 | Candidate | 12 | 3.384 | .0042 | .0039 | −.0005 |
| 0 | Stable gain | 1 | .000 | .0000 | .0000 | .0000 |
| 0 | Linear | 1 | .000 | .0000 | .0000 | .0000 |
| 0 | Ablated | 1 | .000 | .0000 | .0000 | .0000 |
| .05 | Candidate | 20 | 3.710 | .0319 | .0319 | −.0007 |
| .05 | Stable gain | 8 | 1.207 | .0325 | .0294 | −.0002 |
| .05 | Linear | 13 | 1.722 | .0436 | .0427 | −.0006 |
| .05 | Ablated | 4 | 1.234 | .0339 | .0560 | +.0260 |
| .20 | Candidate | 36 | 4.599 | .0739 | .0735 | −.0015 |
| .20 | Stable gain | 24 | 3.777 | .0576 | .0568 | +.0018 |
| .20 | Linear | 84.5 | 5.206 | .1084 | .1099 | −.0012 |
| .20 | Ablated | 44 | 4.262 | .1660 | .1625 | −.0020 |
| .50 | Candidate | 52 | 5.191 | .0874 | .0867 | +.0007 |
| .50 | Stable gain | 44 | 4.843 | .0811 | .0819 | −.0016 |
| .50 | Linear | 244.5 | 7.371 | .1885 | .1914 | +.0024 |
| .50 | Ablated | 59 | 5.442 | .1171 | .1135 | −.0016 |
| .90 | Candidate | 61 | 5.371 | .0914 | .0898 | +.0009 |
| .90 | Stable gain | 53 | 5.221 | .0817 | .0809 | −.0020 |
| .90 | Linear | 288 | 7.502 | .2001 | .1968 | −.0038 |
| .90 | Ablated | 63 | 5.591 | .1013 | .1022 | +.0013 |

The paired Δ is the median of the 32 paired differences, not the difference of the displayed medians. In the resonator at σ=.50 and .90, the increase over the candidate in between-run TV is already present within runs of the same length. The resonator fills far more cells at these noise levels. Its median paired between-minus-within differences (+.0024 and −.0038) are small relative to the TVs themselves. This is consistent with histogram variability from finite windows in a broad, temporally dependent process; there is no clear extra cross-history discrepancy in this comparison. The split does not disentangle sparsity, serial dependence and drift, prove stationarity, or provide a test of equality. Medians also conceal the opposing-sign ablation pairs at zero and weak noise noted above.

### Overflow and tail resolution

Overflow means a state lies in an outer cell on either axis. The overflow share of TV is the sum of absolute count differences in outer cells divided by the sum across all cells and all full-length pairs. To check what the outer cells pool together, extend the finite edges to ±7.875 at the same cell width; keep the original interior cells and overflow beyond the new edges. This subdivides the old outer cells, so TV can only increase or stay the same. It is a sensitivity check, not a replacement grid.

Only the linear resonator had overflow on the original grid. Total overflow below is aggregated over all its retained arrivals, as are the three disjoint axis categories; rounding can affect sums.

| σ | Response only | Memory only | Both axes | Total overflow | Overflow share of TV | Median full-length TV: original → extended | Extended overflow |
|---:|---:|---:|---:|---:|---:|---:|---:|
| .20 | .028% | 0% | 0% | .028% | .297% | .0815 → .0815 | 0% |
| .50 | 13.578% | .526% | .437% | 14.542% | 14.460% | .1395 → .1671 | 0% |
| .90 | 33.686% | 6.673% | 8.243% | 48.602% | 29.762% | .1378 → .2617 | .06142% |

At σ=.90, the original grid discarded no samples, but pooled substantial tail detail, mostly from the response axis. Resolving that detail raised TV rather than explaining away the original disparity. More cells also make histograms sparser, so the wider-grid increase is not evidence of different underlying laws or weaker dynamical organization.

**Final interpretation:** The frozen C pass and end-to-end computational reproduction stand unchanged. The candidate's binned distributions are repeatable at the tested horizon, but stable controls can also show that property. Neither the common-grid result nor its split-window and overflow diagnostics establish that the candidate's feedback mechanism is necessary. Mechanistic discrimination from C remains unresolved; D remains unsupported.

<details>
<summary>Reproduce the occupancy, split-window and overflow diagnostics</summary>

```sh
uv run --locked python - <<'PY'
import json
from pathlib import Path
import numpy as np

root = Path("experiments/001e-environment/results")
cfg = json.loads((root / "config.json").read_text())
edges = np.arange(-15, 16, 2) / 8
wide_edges = np.arange(-63, 64, 2) / 8
n = cfg["samples"]
half = n // 2

def bins_and_counts(states, edges):
    k = len(edges) + 1
    bins = np.searchsorted(edges, states, side="right")
    ids = bins[..., 0] * k + bins[..., 1]
    rows = ids.reshape(cfg["pairs"], 2, 2, half)
    counts = np.array([np.bincount(row, minlength=k*k) for row in rows.reshape(-1, half)])
    counts = counts.reshape(*rows.shape[:-1], k*k)
    assert np.all(counts.sum(axis=-1) == half)
    return bins, counts

def tv_counts(a, b):
    return np.abs(a - b).sum(axis=-1)

k = len(edges) + 1
axis = np.arange(k)
outer = (axis == 0) | (axis == k - 1)
outer_cells = (outer[:, None] | outer[None, :]).ravel()
for i, sigma in enumerate(cfg["sigmas"]):
    with np.load(root / f"noise-{i}.npz") as archive:
        states = archive["states"][..., cfg["burn"] + 1:, :]
    for label, group in zip(("candidate", "baseline", "linear", "ablated"), states, strict=True):
        assert group.shape == (cfg["pairs"], 2, n, 2) and np.isfinite(group).all()
        bins, halves = bins_and_counts(group, edges)
        full = halves.sum(axis=2)
        p = full / n
        entropy = -(p * np.log2(np.where(p > 0, p, 1))).sum(axis=-1)
        within = tv_counts(halves[:, :, 0], halves[:, :, 1]).mean(axis=1) / (2*half)
        between = tv_counts(halves[:, 0], halves[:, 1]).mean(axis=1) / (2*half)
        print(f"{sigma:g} {label:9} {np.median((full > 0).sum(axis=-1)):4g} "
              f"{np.median(entropy):.3f} {np.median(within):.4f} {np.median(between):.4f} "
              f"{np.median(between - within):+.4f}")
        x, h = np.moveaxis(outer[bins], -1, 0)
        if not np.any(x | h):
            continue
        delta = np.abs(full[:, 0] - full[:, 1])
        wide_bins, wide_halves = bins_and_counts(group, wide_edges)
        wide_full = wide_halves.sum(axis=2)
        wide_distance = tv_counts(wide_full[:, 0], wide_full[:, 1])
        coarse_distance = delta.sum(axis=-1)
        assert np.all(wide_distance >= coarse_distance)
        wide_outer = np.any((wide_bins == 0) | (wide_bins == len(wide_edges)), axis=-1)
        share = delta[:, outer_cells].sum() / coarse_distance.sum()
        print("  overflow % (x only, h only, both, any):",
              *(f"{100*v.mean():.3f}" for v in (x & ~h, h & ~x, x & h, x | h)))
        print(f"  overflow TV share {share:.3%}; median TV {np.median(coarse_distance)/(2*n):.4f}"
              f" -> {np.median(wide_distance)/(2*n):.4f}; wide overflow {wide_outer.mean():.5%}")
PY
```

</details>
