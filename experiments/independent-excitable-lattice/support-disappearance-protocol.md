# Observation support and disappearance followed by shape return

Study the observation process with known planted density fields on the 48 × 48 torus.
Use 92 observed points, the previous 256-observation budget and the same three
bispectrum coordinates. Keep the [earlier criteria and results](recurrence-validation-results.md)
as a separate record. All labelled records are synthetic. Neither candidate mechanism
is used as ground truth for known same or different shapes.

## Why the same shape can score differently

Generate 32 independent blocks for each of the axial, diagonal and two-dimensional
laws. Each block contains two independent records of the same law under each of
five rendering conditions. Pair the random shape orientation and origin across
rendering conditions within a record. The block is the unit of replication.

- Continuous independent draws.
- The same continuous draws rounded to the nearest lattice site, allowing collisions.
- Independent draws with replacement from the intensity evaluated at lattice sites.
- Random-order systematic PPS sampling without replacement, with the same intensity
  and prescribed first-order inclusion probabilities.
- Independent draws from the node intensity conditioned on distinct sites.

Rounded coordinates add cell averaging. Conditional-distinct and PPS draws can
also differ in marginal site inclusion and joint point sampling. The independent
node draws separate grid support from distinct-site sampling at the same node
weights. For all planted frequencies, the grid exactly recovers the continuous
Fourier coefficients in the population, because the trigonometric modes do not
alias. Rounding the continuous draws multiplies each coefficient by the sinc
factors for the two cell dimensions.

Compute paired signed bispectrum shifts from the renderer contrasts and report the
active coordinate and power shift by stratum. Compare independent records using
the old maximum absolute profile distance. The main temporal contrast is two
independent frame streams versus unequal serial dependence, with all rendering laws
held fixed. Simulate dependence by repeating whole frames. Use the previous 128T
retentions, 0.0080 on lattice support and 0.3532 on continuous support, at full
precision. Also apply the mover retention to both sides to show the effect of
matching at the higher dependence. Compare the median paired differences and the
match rejections at the previously frozen cross-support distance of
0.0032994135540713905, with the exact cutoff read from the previous freeze. This cutoff is
a descriptive reference. It cannot pass or rescue the old experiment. Use separate
blockwise uncertainty summaries for signed renderer effects and serial changes in
distance. These contrasts isolate observation effects under the planted laws.

## Disappearance with return

Use 96 early, 64 middle and 96 late frames. Estimate power in each epoch using
the sum of the distinct-point Fourier pair products at (2,0), (0,2), (2,2) and
(2,−2), one representative of each inverse pair. Use the same fractional-power
units across supports. Power is invariant to translations and square symmetries.
In the population it vanishes for a uniform field and is positive when at least
one targeted fundamental is present. The output can be slightly negative at
finite count; keep the signed values during averaging.

Call disappearance and return if both endpoint powers are above the presence
floor, middle power is below the absence ceiling, and the early-to-late bispectrum
distance is at or below the shape ceiling. A moving or rigidly translating persistent
shape retains power. The absence criterion detects disappearance at the measured
frequencies over the middle epoch. Structure at other frequencies or below the
sensitivity floor remains unresolved.

Use A0A as the positive, with independently sampled same-shape endpoints and a
uniform middle. Negative controls are AAA (persistent shape with sample turnover),
AWA (same shape weakens to half its modulation amplitude and then strengthens),
A0B and A0C (a different shape appears, with a 90° or 180° relative phase change),
A00 (no shape reappears), and 000 (uniform throughout). Unchanged parts of a
persistent path use the same trace. Different regimes are planted at epoch
boundaries. Continuous phase changes across a boundary and literal track continuity
through a disappearance are outside this test.

Render both support and dependence regimes from the previous study. Use the
same 128T persistence inputs. The renewal regime repeats whole clouds, with
PPS lattice and continuous independent refreshes. The partial regime independently
retains or refreshes each identity. The lattice kernel conditions refreshed positions
on distinct sites, and the mover kernel also makes wrapped Metropolis moves with
0.5-spacing Gaussian proposals. This preserves the respective labelled sampling
laws and provides two different patterns of dependence.

Fit common power limits and separate shape ceilings by support on 16 seeded
development blocks per renderer and pattern. Use the midpoint of the pooled lower
95th percentile and smallest upper 10th percentile across relevant cells. For
presence, lower is uniform endpoint power and upper is the minimum A0A endpoint
power. For absence, lower is A0A gap power and upper is AWA gap power. The
shape ceiling contrasts same-shape and replacement endpoints. Freeze all limits
before generating the fresh holdout, retaining any overlap as a calibration result.

Use 32 fresh blocks per renderer × pattern with new intensities and seeds. Require
at least 29 of 32 A0A accepts and at most 3 of 32 accepts for every negative path
in every cell and support. Inspect the power and shape decisions separately to
attribute failed decisions. A negative path that passes the power gates and fails
only the shape gate records disappearance with some reappearance, without a
validated return of the same shape.
