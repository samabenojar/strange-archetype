# Milestone 1F findings

**Frozen decision: unresolved, not inconclusive.** The full weak-forcing trial used 128 independent blocks and all 16 anchor phases per block. Both RMS matches and all primary quality gates passed. The candidate recovered in both directions, but did not meet the joint distinctiveness rule, and neither matched control met the equivalence rule. See the [frozen protocol](protocol.md), [report and figures](publication/report.md), [numerical summary](results/summary.json), and [replay manifest](results/manifest.json). Earlier milestones are unchanged.

## Validity and amplitude

On held-out calibration, relative RMS error was 0.37% for stable gain (matched σ=.35) and 1.46% for the resonator (matched σ≈.1627), below the 5% limit. Validation band occupancy was 96.6% for the candidate, 45.3% for stable gain and 35.5% for the resonator (minimum 10%). In the primary challenge 99.0% of the candidate shadow arrivals stayed in the amplitude band (minimum 75%). All five model precision audits passed; maxima across models were 1.70e−15 for physical state and 1.26e−14 for the recovery score. Zero-kick and innovation checks passed. Archived trajectories were checked against every prescribed update and their saved inputs. All 27 gain/noise sweep cells completed; phase metrics with no eligible sample are undefined, not zero.

Intervals below are from the frozen eight-endpoint family. Higher recovery score means less radial separation from the same-drive shadow in that direction, not return to a common time-indexed path.

| Primary result, steps 4–12 | Estimate [adjusted interval] |
|---|---:|
| Candidate inward recovery | .462 [.456, .467] |
| Candidate outward recovery | .547 [.542, .551] |
| Candidate minus matched stable gain: outward-minus-inward contrast | +.094 [.092, .097] |
| Candidate minus matched resonator: outward-minus-inward contrast | +.122 [.118, .125] |

The matched resonator contrast cleared +.10 and both recovery-component guardrails. Stable gain did not: the directional contrast fell short of +.10 and the candidate recovered materially less in both directions (candidate minus stable gain −.429 inward and −.335 outward). No matched control had all three intervals strictly inside ±.05. This is neither a demonstration of candidate-specific amplitude restoration across the controls nor an equivalence result. The controls are matched in typical output RMS, not in full state distribution or forcing magnitude.

## Phase, separately

During steps 65–128, candidate radial recovery scores averaged 1.001 in both directions. Over the same interval, mean circular separation `1−cos(Δφ)` after the **radial** kicks was .00496 inward and .00301 outward, with all phase comparisons eligible. RMS-matched stable gain was below 2e−10 in both directions, and the matched resonator was about 3.5e−6 in both; both retained at least 98.9% of comparisons. These are time averages of eligible per-arrival summaries, not phase angles or inferential limits. The phase result suggests that close radial recovery and persistent timing differences can coexist through the observed window. It is descriptive; radial kicks start with zero phase displacement, so the diagnostic measures phase separation generated after a radial kick, not retention of a deliberately applied phase offset. It does not establish phase neutrality at long times or uniqueness to self-sustained oscillators.

## Proposed independent phase-retention confirmation (draft, not frozen)

The late phase difference motivates an independent experiment with a **direct phase kick**. At fixed anchor phases apply equal and opposite phase shifts along the archived radial graph, keeping initial normalized amplitude at one. Run a separate radial-kick arm and an unperturbed shadow. Use identical future innovations within each comparison, fresh calibration and challenge seeds, and common physical starts across models. Revalidate amplitude matching without changing poles. Include the existing stable-gain and resonator controls and a damped resonator with poles just inside the unit circle, hence a longer transient. The added control challenges the possibility that a finite retention window merely favors whichever system forgets initial conditions more slowly.

Candidate design: compare mean `1−cos(Δφ)` in a fixed late window (e.g. steps 65–128, with initial offset ±0.20 rad) as a fraction of the known initial circular separation; use the fixed nonzero initial value as the denominator, **not a measured amplitude-decay rate**. Require small absolute phase-adjusted amplitude error in that same window as a separate gate. Compare candidate retention against the matched controls using paired inference with blocks as the units. Before simulation, freeze the late window, phase floor and minimum phase eligibility, amplitude-error gate, minimum retention advantage, equivalence margin, slow-resonator poles, sample size, and rules for missing phase values. Archive full-state separations as a check: for a linear control under shared forcing, they follow `Δ_t=A^tΔ_0`, even though radial and angular projections need not decay at the same rate. This draft is informed by 1F and must not reuse 1F draws as confirmation.

## Replay and publication

`uv run --locked python -m archetypal_dynamics.discrimination --config experiments/001f-discrimination/config.json --out NEW_DIR`

The [corrected presentation](publication/report.md) was rendered from the archived summary without rerunning the experiment. Its [publication manifest](publication/manifest.json) links it to the original numerical summary. The initial report and figures are preserved in `results/`; the presentation corrections fix a CLI link, distinguish unresolved from invalid, and remove normalized amplitude-band lines from a plot of raw modal radius. No numerical archives or decisions were replaced.
