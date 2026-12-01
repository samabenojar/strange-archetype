# Frozen Fourier detector motion-transfer results

**Transfer fails.** The frozen assay calls fast persistent translation and
phase drift genuine absences. Moderate and fast translation also cause it
to accept distinct replacements as returns. Genuine uniform gaps remain
detectable in every primary case. Stationary controls and genuine returns
meet their prespecified count targets.

## Stationary baseline and independent holdout

The historical stationary validation replay regenerated all 384 labelled
blocks and seven paths per block from the archived freeze, development
record and original holdout seed. The uncompressed result matched the
archived JSON byte for byte (SHA-256
`d2e5f6c4b34f24c9e2f2ae2aa8863a171dec5cafd2f60101`). The frozen rule
accepted 379/384 genuine returns, with 29–32/32 in each of the 12 cells,
and zero of 2,304 negative path evaluations. The negative paths shared
draws within blocks. The historical panel and new stationary trajectories
are independent, so their differences are descriptive. [Stationary findings](gap-absence-findings.md)

The [motion benchmark protocol](motion-transfer-protocol.md) and
[freeze](motion-transfer-freeze.json) were committed at `35326fb` before
the new holdout started. The full panel contains 8,832 independently seeded
trajectories, with 32 per case × geometry × renderer × support cell and
no exclusions. The 20 primary in-band cases cover 7,680 trajectories.
Three diagnostic cases use frequencies outside the frozen bank.

## Independent validation by trajectory class

Each cell below gives the number of affirmative calls out of 384 independent
runs and its pointwise 95% Wilson interval in percent. Absence should be
negative for persistence and affirmative for genuine gaps. Identity and
combined calls should be affirmative for genuine returns and negative for
replacements. Persistent identity calls are descriptive. In the nonrigid
drift arms the same plant continues while its closure phase changes. Blank
identity entries omit that ambiguous comparison from the headline table.
The [full summary](motion-transfer-results/summary.json) contains all four
call rates and intervals for each 32-run stratum and direction split.

| Planted case | Absence | Identity | Combined return |
| --- | ---: | ---: | ---: |
| Stationary persistence | 0 [0.0–1.0] | 382 [98.1–99.9] | 0 [0.0–1.0] |
| Slow translating persistence | 0 [0.0–1.0] | 381 [97.7–99.7] | 0 [0.0–1.0] |
| Moderate translating persistence | 0 [0.0–1.0] | 384 [99.0–100] | 0 [0.0–1.0] |
| Fast translating persistence | 146 [33.3–43.0] | 383 [98.5–100] | 146 [33.3–43.0] |
| Slow phase-drifting persistence | 0 [0.0–1.0] | | 0 [0.0–1.0] |
| Moderate phase-drifting persistence | 0 [0.0–1.0] | | 0 [0.0–1.0] |
| Fast phase-drifting persistence | 325 [80.7–87.9] | | 325 [80.7–87.9] |
| Persistence with moderate gap-only motion | 0 [0.0–1.0] | 376 [95.9–98.9] | 0 [0.0–1.0] |
| Stationary genuine return | 384 [99.0–100] | 381 [97.7–99.7] | 381 [97.7–99.7] |
| Slow translating genuine return | 384 [99.0–100] | 382 [98.1–99.9] | 382 [98.1–99.9] |
| Moderate translating genuine return | 384 [99.0–100] | 381 [97.7–99.7] | 381 [97.7–99.7] |
| Fast translating genuine return | 384 [99.0–100] | 383 [98.5–100] | 383 [98.5–100] |
| Genuine return displaced during gap | 384 [99.0–100] | 377 [96.3–99.1] | 377 [96.3–99.1] |
| Stationary 90° replacement | 384 [99.0–100] | 0 [0.0–1.0] | 0 [0.0–1.0] |
| Stationary 180° replacement | 384 [99.0–100] | 0 [0.0–1.0] | 0 [0.0–1.0] |
| Stationary geometry replacement | 384 [99.0–100] | 0 [0.0–1.0] | 0 [0.0–1.0] |
| Slow translating 90° replacement | 384 [99.0–100] | 0 [0.0–1.0] | 0 [0.0–1.0] |
| Moderate translating 90° replacement | 384 [99.0–100] | 191 [44.8–54.7] | 191 [44.8–54.7] |
| Fast translating 90° replacement | 384 [99.0–100] | 296 [72.6–81.0] | 296 [72.6–81.0] |
| Moderate translating geometry replacement | 384 [99.0–100] | 143 [32.6–42.2] | 143 [32.6–42.2] |

All 4,608 primary genuine gaps were detected. Both endpoints passed presence
in all 7,680 primary runs. The 16 genuine-return misses were identity misses.
Every false absence on persistent in-band structure propagated into a false
combined return. Every primary replacement falsely accepted by endpoint
identity also passed the combined rule.

Of the prespecified primary cell tests, 21 absence, 36 identity and 57
combined tests missed the empirical 29/32 target. Their confirmed-violation
counts, using the prespecified one-sided binomial rule at
(0.05/624 = 0.0000801), were 19, 26 and 45, respectively. Every diagonal
fast-drift cell called 32/32 persistent trajectories absent, and every
two-dimensional fast 90° replacement cell accepted 32/32 identities.
Each such 0/32 correctness result has a lower-tail probability of
1.27 × 10⁻³³ at the target correctness rate. Either component
failure is sufficient for the transfer decision.

The following excerpts show calls per 32-run cell. The absence columns are
false calls. The genuine-return columns are correct combined calls. Identity
columns for replacements are false accepts.

| Geometry / renderer / support | Fast translating absence | Fast drifting absence | Stationary return | Fast translating return | Stationary 90° identity | Fast translating 90° identity |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| axial/renewal/lattice | 12 | 27 | 32 | 32 | 0 | 24 |
| axial/renewal/movers | 13 | 28 | 30 | 32 | 0 | 18 |
| axial/partial/lattice | 13 | 30 | 32 | 32 | 0 | 23 |
| axial/partial/movers | 11 | 30 | 32 | 31 | 0 | 20 |
| diagonal/renewal/lattice | 19 | 32 | 32 | 32 | 0 | 16 |
| diagonal/renewal/movers | 28 | 32 | 31 | 32 | 0 | 19 |
| diagonal/partial/lattice | 18 | 32 | 32 | 32 | 0 | 21 |
| diagonal/partial/movers | 23 | 32 | 32 | 32 | 0 | 27 |
| two_dimensional/renewal/lattice | 4 | 21 | 32 | 32 | 0 | 32 |
| two_dimensional/renewal/movers | 3 | 22 | 32 | 32 | 0 | 32 |
| two_dimensional/partial/lattice | 2 | 16 | 32 | 32 | 0 | 32 |
| two_dimensional/partial/movers | 0 | 23 | 32 | 32 | 0 | 32 |

## Failure mechanisms and diagnostics

![Lagged power, false absence and endpoint identity versus phase excursion](motion-transfer-results/phase-excursion.png)

The plots show axial and diagonal waves, for which the first fundamental
specifies the projected motion. Rate bars use pointwise 95% Wilson intervals
across the plotted runs. They describe the motion bins. The primary tests
use the original 32-run strata.

- **Lagged Fourier cancellation.** In fast phase drift, median measured
  within-frame gap power was 0.0614 and median lagged power was −0.0102. The
  planted target gives 0.0605 and −0.0104, respectively. Of 325 observed false
  absences, 317 also crossed the frozen ceiling in the analytical target.
  For fast rigid translation, the corresponding agreement was 144/146.
  In the 1-D target, a gap phase excursion of about 0.56 cycles first pushes
  ideal lagged power below the frozen ceiling. The cosine cross-products
  shrink and can change sign at fixed spatial amplitude. All observed gaps
  contain 64 samples at their declared times, so this cancellation is
  distinguishable from misplaced onset or offset.
- **Direction and geometry.** Among fast rigid trajectories, axial
  parallel/oblique waves had 33/37 and 16/48 false absences. Diagonal
  parallel/oblique waves had 46/46 and 42/44. Transverse motion gave 0/81
  false absences across both 1-D geometries because it leaves their intensity
  unchanged. In 2-D, oblique motion moves both fundamentals and gave 9/51
  false absences. Parallel and transverse gave 0/77, with a stationary
  fundamental still contributing coherent power. Fast nonrigid drift gave
  115/128, 128/128 and 82/128 false absences in axial, diagonal and
  two-dimensional plants. Both drift signs produced failures.
- **Loss of shape contrast within an endpoint.** The median analytical
  instantaneous closure distance for a rigid 90° replacement was 0.00518
  at each speed. Coherent averaging reduced the median analytical distance to
  0.00409 at slow speed, 0.00171 at moderate speed and about 0.00001 at fast
  speed. At fast speed all 296 observed false identity calls also occurred
  in the analytical target. The other 88 fast replacements were transverse
  1-D controls, and all were rejected. For a 1-D 90° replacement with equal
  endpoint speeds, the analytical contrast first crosses the identity ceiling
  after about 0.34 cycles within the endpoint for the mover cutoff and
  0.36 for the lattice cutoff. Taking closure products after averaging
  loses contrast when the underlying coefficients average toward zero. The resulting high identity call rate on fast same-template returns
  offers little evidence of discrimination.
- **Endpoint offset and window placement.** In the gap-only displacement
  arm both endpoint windows are stationary. The oracle distance is zero on
  all 384 genuine returns, and observed identity passed 377/384. The
  identity calls in absolute first-mode phase-offset bins below 0.25,
  0.25–0.75, 0.75–1.5 and at least 1.5 radians were 124/128, 125/128,
  127/127 and 1/1. These descriptive bins show that a fixed offset can
  coexist with strong identity retention. The failures above track phase
  evolution within a window. Every genuine gap exactly coincides with the
  scheduled window. Sensitivity to onset or offset timing error remains
  unmeasured.
- **Observation precision and support.** In the moderate 90° replacement
  arm, 31/384 empirical identity calls differed from the call on the ideal
  coherent closure. The analytical target falsely accepted 204/384, compared
  with 191/384 observed. The four support × renderer groups falsely accepted
  41–56/96. Fast-drift false absence occurred on both supports and renderers
  (78–85/96 in each group). In fast translating persistence the mean
  sampled-minus-target within-frame power was −0.00729 for partial lattice,
  −0.00257 for renewal lattice, −0.00021 for partial movers and +0.00203 for
  renewal movers. The partial-lattice attenuation is consistent with the
  earlier conditional-distinct control. Sampling noise, conditioning and
  renderer retention can all contribute to residual disagreement here.
  Lattice retention keeps sites fixed, while rigid mover retention advects
  the points. The analytical comparison isolates cancellation in the target
  intensity, and the current design cannot separately estimate every
  observation-process contribution. [Support controls](support-disappearance-results.md)

### Out-of-band wavelength diagnostics

These preregistered diagnostics characterize the fixed frequency bank.
The stationary shortened-wave persistence control was called absent in
384/384 runs, and 0/384 passed endpoint presence or combined return.
A wavelength replacement after a true gap gave 384/384 correct absence
calls in both stationary and moderate translation arms. Identity falsely
accepted 0/384 stationary replacements (95% Wilson 0.0–1.0%) and 205/384
moderately translating replacements (48.4–58.3%). The shorter late
wavelength failed presence in both arms, so the combined rule accepted
0/384 in each. These controls expose a spatial-band limitation separate
from the in-band motion transfer failure.

### Interpretation

The benchmark validates the negative transfer decision for the prespecified
synthetic distributions. Its pilot rates are indicative projections, and
the faster tests include synthetic stress conditions. Moderate translating
replacements already violate the identity criterion in the pilot-informed
range. The panel uses fixed observation counts, a small torus and known
gap timing. It leaves actual trajectory observability and larger sizes and
other boundaries open.

No motion-aware candidate was developed or validated. The next experiment
should compare motion-aware gap and identity estimates with the frozen
baseline on separate development seeds, retaining both physical windows
and the hard phase and geometry replacements. An invariant gap statistic
needs its own precision calibration under temporal dependence and support
conditioning. Confirm any frozen replacement assay on new independent
runs before proceeding to a mechanism comparison.

## Reproduction and verification

Use Python 3.12.13, NumPy 2.5.5, Matplotlib 3.11.2 and one OpenBLAS thread
for the recorded outputs. From the repository root, run the holdout command
in the protocol with a fresh path, then render the figure.

```sh
uv run --locked python -m archetypal_dynamics.lattice_motion_report \
  --runs "$run/holdout/runs.jsonl.gz" --freeze "$study/motion-transfer-freeze.json" \
  --out "$run/phase-excursion.png"
uv run --locked python -m unittest discover -s tests
```

[Per-run scores, calls, planted labels and seed keys](motion-transfer-results/runs.jsonl.gz) ·
[Per-stratum counts, intervals and decision tests](motion-transfer-results/summary.json) ·
[Original stationary freeze](gap-absence-results/freeze.json)

The full test suite passed all 240 tests. All 8,832 trajectories scored
identically through the frozen `score_path` gates when their saved scores
were rescored. The benchmark summary regenerated from the archived raw
runs, and the archived detector configuration and hashes matched the
original freeze. The historical stationary data were used for reproduction
and reference, and the nominal pilot supplied the motion ranges.

The six-worker holdout and four-worker replay produced byte-identical
`runs.jsonl.gz` and `summary.json`. Regenerating the freeze and the figure
also produced byte-identical artifacts.

### Standards review

The review found no documented repository standards violations. It flagged
duplicate gate
predicates, path semantics distributed across string checks, and a transitive
renderer import. Every saved trajectory passed the frozen-gate parity check.
A hard kill can truncate the gzip trailer, so completion is verified by the
summary and gzip integrity.

### Spec review

The review confirmed the frozen scoring, independent seed allocations and
prespecified decision gates. Three interpretation limits remain.
The true gap timing is supplied. Nonrigid persistence carries a continuing
plant label even when endpoint closure phase changes. Renderer support
and precision contribute jointly to residual oracle disagreement.
