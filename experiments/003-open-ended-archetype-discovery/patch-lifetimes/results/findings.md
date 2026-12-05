# Experiment 003 patch lifetime findings

**A typical multi-site patch could be followed for two consecutive frames,
spanning one simulation-time unit.** About 54% reached a second frame in either
start family, about 25% reached a third, and fewer than 1% reached eight. The
longest observed tracks spanned 17 units in Bernoulli starts and 18 units in
fixed-count starts. Patches first seen as singletons had a one-frame median.

This retrospective analysis uses the original full-model confirmation cohort.
The records and all 64 field hashes passed verification. Each run contains 1,024
consecutive frames, one simulation-time unit apart, from time 1024 to 2047.

A track continues when its side-connected patch shares at least one active site
with exactly one patch in the next frame and that patch overlaps only this parent.
Splits and mergers end the involved tracks. The primary estimates cover patches
first seen after frame 0 with at least two sites at their first appearance.

![Run-weighted lifetime distributions with pointwise 95% bootstrap intervals](survival.png)

Each cell gives the run-weighted survival percentage and its pointwise 95%
bootstrap interval. The 32 runs in each family receive equal weight.

| At least this many frames | Observed span | Bernoulli, multi-site | Fixed count, multi-site | Bernoulli, singleton | Fixed count, singleton |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0 | 100.00% [100.00%, 100.00%] | 100.00% [100.00%, 100.00%] | 100.00% [100.00%, 100.00%] | 100.00% [100.00%, 100.00%] |
| 2 | 1 | 53.80% [53.70%, 53.90%] | 53.77% [53.65%, 53.88%] | 32.90% [32.80%, 33.00%] | 32.89% [32.80%, 32.99%] |
| 3 | 2 | 24.99% [24.92%, 25.07%] | 24.91% [24.79%, 25.03%] | 14.14% [14.06%, 14.21%] | 14.15% [14.09%, 14.21%] |
| 4 | 3 | 11.35% [11.29%, 11.41%] | 11.38% [11.31%, 11.45%] | 6.32% [6.27%, 6.37%] | 6.34% [6.30%, 6.39%] |
| 8 | 7 | 0.47% [0.46%, 0.49%] | 0.48% [0.47%, 0.49%] | 0.27% [0.26%, 0.29%] | 0.27% [0.26%, 0.28%] |
| 16 | 15 | 0.00124% [0.000565%, 0.00191%] | 0.000795% [0.000338%, 0.00136%] | 0.000389% [9.7e-05%, 0.000778%] | 0.000878% [0.000388%, 0.00147%] |

| Start | First patch | Median | 90th percentile | 99th percentile | Longest seen |
| --- | --- | ---: | ---: | ---: | ---: |
| Bernoulli | Multi-site | 2 (1) | 4 (3) | 7 (6) | 18 (17) |
| Bernoulli | Singleton | 1 (0) | 3 (2) | 6 (5) | 16 (15) |
| Fixed count | Multi-site | 2 (1) | 4 (3) | 7 (6) | 19 (18) |
| Fixed count | Singleton | 1 (0) | 3 (2) | 6 (5) | 20 (19) |

Lengths are given in frames, with the observed simulation-time span in parentheses.

| Start | First patch | Ends without overlap | Ends at ambiguous overlap | Right-censored | Excluded at frame 0 | Present throughout |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Bernoulli | Multi-site | 595,792 | 296,322 | 1,728 | 1,549 | 0 |
| Bernoulli | Singleton | 930,974 | 99,990 | 1,682 | 1,791 | 0 |
| Fixed count | Multi-site | 593,687 | 298,115 | 1,787 | 1,585 | 0 |
| Fixed count | Singleton | 931,637 | 99,988 | 1,629 | 1,694 | 0 |

![Selected consecutive patch examples, aligned on frame 32](examples.png)

Each row follows the patch selected at frame 32 by the frozen size and tie rule.
Teal follows its track ID. Orange in frame 33 marks any new patches that share
sites with a selected patch whose track ended. Gray shows the other active sites.

A track that ends after one frame has no unambiguous continuation into the next
recorded frame. Tracks still present in the final frame have an unknown end.
Events within a one-unit interval are unresolved.
Fast transport with no shared site and a nearby replacement receive the same
treatment. A one-to-one overlap can also hide a replacement, a site turning
off and on, or a split followed by a reunion between observations. The estimate
describes identifiable patch tracks in these fields under the frozen rule.

[Frozen protocol](../protocol.md) · [Per-run counts and full survival curves](measurements.json)

## Reproduce

The tracking rule and analysis plan were frozen in commit `8abcfc8`. Run from
the repository root with the archived confirmation directory as `--fields`
and choose a fresh output path.

```sh
uv run python -m archetypal_dynamics.lattice_patch_lifetime_study \
  --fields /path/to/archived/003/confirmation \
  --out /tmp/003-patch-lifetimes-new
```
