# Measurement coverage on the actual mechanisms

The [labelled assay](../support-calibration/findings.md) passed. Test whether independent runs at the nominal pilot parameters can provide 92 points on schedule and whether their measured frame dependence falls within a matched labelled benchmark. Freeze this protocol, configuration, and runner before generating outcomes.

## Trajectories and count rule

Generate 32 fresh uniform starts per mechanism using the unchanged pilot generators, parameters, population of 461, and 48 × 48 torus. Simulate integer times 0 through 3071. In each of four consecutive 768-unit epochs, sample 64 observations at times `768 * epoch + 256 + 8 * frame`, with both indices zero-based. Retain unit-time counts and use one separate random identity priority per run across all scheduled frames. Every scheduled frame of every trajectory must provide at least 92 native points. Preserve all observations and mark unavailable profiles missing. An incomplete epoch has no dependence estimate.

## Matched dependence and decision

Generate 64 fresh stationary trajectories for each combination of support and validated holdout shape law. Use product-weight lattice turnover or continuous local motion with the existing 92-point schedule and evaluate the three bispectrum coordinates on each trajectory before any averaging. The lattice correction is a positive affine transformation per coordinate and leaves variance inflation invariant. Use raw thinned profiles throughout this study.

For each coordinate, estimate variance inflation as eight-frame batch length times the sample variance of the eight consecutive batch means divided by the sample variance of the 64 frames. Take the maximum across the four epochs for that trajectory and coordinate. For each support and coordinate, use the pooled 90th percentile (linear interpolation) over the 192 labelled trajectory maxima. Archive the individual results and freeze these limits before running the actual mechanisms. Require at least 24 of 32 actual trajectories per support to be at or below each limit. An undefined scheduled coordinate leaves coverage unresolved. This cohort rule permits occasional exceedances of an empirical 90th percentile. Report lag correlations, effective frame counts, epoch means, and their variation descriptively.

Advance to designing a separately frozen comparison protocol only if count and dependence pass. Otherwise return to measurement development and preserve the failed or unresolved runs. Coverage is specific to this schedule and dependence statistic. Support correction on active sites, spontaneous recurrence, and cross-mechanism equivalence remain open.
