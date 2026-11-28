# Observation support and disappearance results

In the controlled renders, the conditional-distinct sampling rule accounted for
much more of the signed score shift than placing points on a grid. Serial dependence
also made some genuinely matched records appear different. On the fresh holdout,
adding a power gate eliminated false calls of continuous persistence. Identifying
the shape after a verified gap remained unreliable. [Protocol](support-disappearance-protocol.md)
[Freeze](support-disappearance-frozen.json)

## Why a shared shape can look different

The table gives paired mean shifts in the active bispectrum coordinate. Values
are (10^{-3}) times the displayed numbers. All renderers observed the same planted
density law at 92 points per frame.

| Renderer change | Axial | Diagonal | Two-dimensional |
| --- | ---: | ---: | ---: |
| Round the same continuous draws to grid cells | −0.149 | −0.349 | −0.055 |
| Draw independently from intensity at nodes, versus continuous | +0.059 | +0.098 | +0.014 |
| PPS without replacement, versus independent node draws | −0.211 | −0.422 | −0.212 |
| Condition on distinct sites, versus independent node draws | −1.623 | −1.690 | −1.099 |
| Predicted shift from distinct-site marginal occupancy alone | −1.429 | −1.429 | −0.950 |

Paired block-bootstrap intervals for the independent-node contrast span zero in
all three strata. The grid exactly recovers the continuous Fourier moments at
these frequencies in the population. Rounding attenuates the underlying modes by
cell averaging. Unlike systematic PPS, conditioning weighted draws on distinct sites
changes the marginal sampling weights. Repeated draws occur more often at high
intensity sites. Conditioning on distinctness reduces their marginal representation,
flattening the sampled density contrast.

An additional calculation conditioned independent Bernoulli occupancies on exactly
92 selected sites. Evaluating the bispectrum of the resulting one-point marginals
accounted for 85–88% of the observed mean conditional-distinct score shift
across the three laws. The residual includes joint sampling effects and Monte Carlo
error. This decomposition applies to the specified renderer. It does not imply the
same marginal change in a dynamical lattice with site exclusion.
[Signed effects and intervals](support-disappearance-results/attribution-summary.json)
[Exact marginal calculation](support-disappearance-results/marginals.json)

Temporal dependence also moved true matches across the previous distance cutoff.
For two continuous observations, 1/96 independent matches and 11/96 matches with
mover-like renewal retention exceeded the cutoff. With conditional-distinct lattice
and continuous observations, 7/96 independent matches and 11/96 matches with
support-specific retention exceeded it. Assigning mover-like retention to both
raised this to 15/96. The paired difference between independent and
support-specific retention for the conditional-distinct comparison had a descriptive
95% bootstrap interval of −2.1 to 10.4 percentage points. The continuous-only
control shows a dependence effect even with identical support. The support-specific
counts show how that effect can coexist with the signed sampling-rule shift.
[Attribution data](support-disappearance-results/attribution.json.gz)

## When a shape disappears and comes back

The frozen rule used Fourier power to check for an observable gap and the original
bispectrum to check whether the endpoint shapes matched. Each range below is over
the six pattern × renderer holdout cells, with 32 trials per cell. A true return
required at least 29 accepts. A negative path allowed at most 3.

| Holdout case | Lattice power gates | Movers power gates | Lattice full rule | Movers full rule |
| --- | ---: | ---: | ---: | ---: |
| Disappears and same shape returns | 31–32 | 28–32 | 28–32 | 24–32 |
| Persists continuously | 0 | 0 | 0 | 0 |
| Weakens to half amplitude then strengthens | 0–3 | 0 | 0–3 | 0 |
| Disappears then a 90° phase-shifted shape appears | 31–32 | 28–32 | 0–7 | 0–12 |
| Disappears then a 180° phase-shifted shape appears | 31–32 | 28–32 | 0 | 0–1 |
| Disappears and stays absent, or uniform throughout | 0 | 0 | 0 | 0 |

The power gates rejected all 384 continuously persistent controls and accepted
all but one cell at the required rate on true gaps followed by reappearance. They
also correctly mark that a shape has reappeared in the replacement controls.
The endpoint identity check accounts for the worst false accepts. The strongest
failure was a two-dimensional 90° replacement, accepted in 12/32 mover holdout
blocks under both renderers. The combined rule failed both sensitivity and
specificity requirements. Disappearance here refers to a drop in the measured
Fourier modes during the middle epoch. These controlled observations do not
calibrate disappearance of arbitrary structure on actual mechanism trajectories.
[Holdout counts](support-disappearance-results/holdout-summary.json)
[Raw holdout](support-disappearance-results/holdout.json.gz)

## Reproduction

Run from the repository root in the locked Python environment, with fresh paths.
The recorded runs used Python 3.12.13 and NumPy 2.5.5. The compressed development
data and the freeze preserve the inputs used for the holdout.

```sh
uv run python -m archetypal_dynamics.lattice_support attribution --out /tmp/support-attribution.json
uv run python -m archetypal_dynamics.lattice_support_marginals --out /tmp/support-marginals.json
uv run python -m archetypal_dynamics.lattice_support development --out /tmp/support-development.json
uv run python -m archetypal_dynamics.lattice_support holdout \
  --freeze experiments/independent-excitable-lattice/support-disappearance-frozen.json \
  --out /tmp/support-holdout.json
```
