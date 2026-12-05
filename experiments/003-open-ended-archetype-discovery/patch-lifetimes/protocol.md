# Experiment 003 patch lifetimes

**Frozen before tracking the study cohort.** The question is how long an
individual connected patch remains identifiable in consecutive recorded fields.
The earlier morphology study found multiple patches in every sampled frame and
no patch with a strict majority of active sites. It used indices
`32 + 64*k`, for `k = 0,…,15`. See the protocol and findings at
`research/003-cluster-morphology` commit `03eec6d`, under
`experiments/003-open-ended-archetype-discovery/cluster-morphology/`.

## Archive and observation

Reuse the 64 original full-model confirmation runs retrospectively. Bernoulli
and fixed-count starts each have 32 runs, with seeds 300320000–300320031 and
300321000–300321031. The [original protocol](../protocol.md) and
[configuration](../config.json) record a 48 × 48 periodic lattice, burn-in
1024, and cadence 1. The simulator emits one complete active-site field at
`burn_in + frame * stride`, and the archive writer packs each consecutive
field into a row. The four original analysis windows are adjacent. Track
across all three internal window boundaries.

A pre-analysis audit matched the source, configuration, and original protocol
against the preflight hashes. The decompressed confirmation records matched the
tracked SHA-256
`d0662b5bfa87e294df78617ad1fab4c2cf1fbf28d28298d164ae2f588b1bc115`.
All 64 packed arrays passed their individual SHA-256 and shape checks
(`uint8`, 1024 × 288 packed bytes per run). The observed times are 1024 through
2047 inclusive, one simulation-time unit apart. One unit is the model's
mean active-state holding time at a single site. These archives resolve
persistence at their native one-unit cadence, so this study uses them directly.
Every analysis invocation repeats the audit and stops on invalid inputs.

## Tracking rule

A patch is a maximal set of active sites connected by shared sides, with
wrapping on both axes. A singleton is a patch. Connect patches across a pair
of adjacent recorded frames when they share at least one site. A track
continues only on a one-to-one overlap: its old patch overlaps exactly one new
patch, and that new patch overlaps exactly one old patch. A track may move,
change size, or cross a wrap boundary while maintaining this overlap. A split
or merger ends each involved parent track and starts new tracks for the involved
children. A patch with no overlap ends, and a patch with no eligible parent
starts a new track. There is no gap bridging, nearest-neighbor reassignment,
minimum overlap fraction, or selection of a dominant descendant.

The observed labels cannot distinguish transport without overlap from
disappearance followed by nearby formation. Even one-to-one overlap can arise
from a replacement, a transient split or merger, or a site cycling through
states between frames. The rule gives a reproducible identity at sampled times.
It cannot assign a unique physical lineage to an observed split or merger.
A finer-cadence cohort would be needed for a sub-unit lifetime question.

## Lifetime and inference

The primary population is tracks first observed after frame 0 whose first patch
contains at least two sites. Track them through any later singleton frames
where the same overlap rule still applies. Report tracks born as singletons
separately as a secondary description. Each qualifying track contributes one
lifetime. Its length is the number of consecutive frames in which it appears,
including the first. Length `k` spans `k − 1` simulation-time units from its
first to last observed appearance. A one-frame track spans zero measured time
and supplies no within-frame timing of its start or end. Report thresholds in
frames and their observed spans in simulation time.

Exclude tracks already present at frame 0 from the lifetime distributions
because their birth time is unknown. Count them by family and report how many
also reach the final frame. A new track that reaches the final frame is
right-censored at its observed length. It contributes to transitions observed
before then. For each run, estimate the discrete survival curve
`P(length >= k)` by multiplying the observed continuation fractions through the
transition from length `k − 1` to length `k`. For the transition from `d` to
`d + 1`, the denominator includes tracks ending at `d` and tracks observed for
more than `d` frames. Tracks censored at `d` have no observed outcome for that
transition. If there is no risk set at a duration and survival is still positive,
the tail is unsupported. A curve that has reached zero stays at zero.

Average the per-run curves with equal weight within each family, over durations
supported in all its runs. Report the distributions, the median, 90th and 99th
percentiles where supported, the longest observed length, and the counts of
ends without overlap, ends at ambiguous overlaps, and right censoring. Report
survival at 1, 2, 3, 4, 8, and 16 frames. Use 20,000 independent-run
percentile bootstrap draws within each family, with NumPy PCG64 seed
300350000, for pointwise 95% intervals. In each draw, resample the original
number of runs with replacement and average their curves. Report run-level
ranges and counts so readers can inspect variation. These intervals describe
run-to-run sampling variation under the same model, tracking rule, and cadence.
They rely on the recorded administrative cutoff being uninformative for the
remaining lifetime at a given observed age.

## Examples and checks

For each family use its lowest seed and plot frames 31–34. At frame 32
highlight the largest multi-site patch that continues into frame 33 and the
largest multi-site patch whose track ends there, in separate rows. Break size
ties by the earliest row-major active site at frame 32. Show all active sites
in every panel and mark the ends row's overlapping successors in frame 33.
If one case is absent, leave it unselected. Selection showcases the tracking
rule, and frequencies come from the full cohort.

Before opening lifetime outcomes, test known lifetimes on labelled sequences
with movement across a periodic edge, disappearance and nearby replacement,
splits and mergers, diagonal separation, shrinking, and an observation-window
endpoint. Check the discrete risk sets against a hand-computed example.
