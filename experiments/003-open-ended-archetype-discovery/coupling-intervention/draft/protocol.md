# Lattice coupling intervention

**Status: planned; calibration and evaluation unopened.** Does neighbor coupling contribute to Experiment 003's recurring local clustering when overall activity is comparable? This is a separate intervention, not a new discovery search. The frozen candidate is positive `spatial:1` from Experiment 003's `results/candidate.json`; apply its unchanged nearest-neighbor covariance and conditional spatial-null recognition rule, including the strict cutoff, to each evaluation run. The candidate recognizes clustering, not a unique morphology.

## Model and cohorts

Use `archetypal_dynamics/lattice_pilot.cpp` discovery mode: 48 × 48 periodic square, four neighbors, Q → A rate h + coupling × k/4, A → R rate 1, R → Q rate 0.2. Start families are independently active Bernoulli(0.2) and exactly 461 active sites sampled uniformly without replacement. Observe every unit from time 1024 through 2047 inclusive, in four consecutive 256-frame windows. The late active fraction for a run is the mean across all 1024 frames and sites.

The full arm uses h = 0.02 and coupling = 6. The original-rate control uses h = 0.02 and coupling = 0. The matched control uses coupling = 0 and the calibrated h below. Each evaluation arm has 32 independent runs per family. Record run-level activity, four window scores, recognition, fields and provenance. Quiet valid runs remain in the denominator.

Run 16 independent full-lattice calibration runs per family. Pool the 32 run-level late active fractions equally to obtain p. If p < 1/6, set h = p / (1 − 6p); otherwise stop and report unresolved. Invalid or incomplete calibration blocks evaluation. This formula follows the independent site's stationary active fraction h/(1 + 6h); the evaluation must still verify the match. Before opening evaluation, record p, h, calibration records and hashes, simulator and detector hashes, configuration, and all fresh evaluation seeds in a frozen artifact. No recalibration or seed substitution after evaluation opens.

Use seed bases 300410000 for calibration, and 300420000, 300430000, 300440000 respectively for full, original-rate control, and matched evaluation. For family index 0 (Bernoulli) or 1 (fixed count), run index i, use s = base + 1000 × family index + i. As in Experiment 003, initialization and dynamics use 4s and 4s+1; reserve 4s+2 for analysis randomness. All cohorts and arms have disjoint seeds. A failed run is not silently replaced; technical failures block assessment and require an audit before a fresh independent cohort.

## Inference and decision

For each family calculate the difference in mean run-level late active fraction, matched minus full. Use an independent-samples two-sided Welch t interval with 97.5% confidence: difference ± t(0.9875, ν) × sqrt(s²_matched/32 + s²_full/32), with sample variances and Welch–Satterthwaite degrees of freedom. If both variances are zero, use the point difference as the interval. Bonferroni gives at least 95% simultaneous coverage across the two families subject to the Welch approximation. Require each interval to be entirely within [−0.005, 0.005].

For each family calculate full minus matched recurrence. For x recognized in n runs, use one-sided 98.75% Clopper–Pearson bounds: lower Beta quantile 0.0125 with parameters (x, n−x+1), or 0 when x=0; upper Beta quantile 0.9875 with parameters (x+1, n−x), or 1 when x=n. Subtract the matched upper bound from the full lower bound. Bonferroni over these four bounds yields at least 95% simultaneous coverage across both family differences. Require both lower bounds strictly above 0.10, as well as both activity matches, to support a contribution of coupling under this intervention. A failed activity match or a recurrence comparison that does not meet this bound is unresolved; do not infer absence of an effect.

Report recurrence counts, run-level activity and score distributions, and the original-rate control comparison alongside the primary matched comparison. For the original-rate recurrence contrast report analogous bounds, separately labeled descriptive; report its activity difference and Welch interval as well. A reduction only against that control cannot separate coupling from changed activity. No minimal mechanism or individual object identity is established.

## Implementation needed before runs

Discovery mode already accepts all four rate overrides, including zero coupling; `lattice_discovery.simulate` passes them through. The existing runner is hard-coded to Experiment 003 and its preflight/discovery/confirmation stages. Implement a separate intervention workflow for calibration, provenance and freeze enforcement, independent arm-specific cohorts, the frozen detector, activity and exact recurrence intervals, and failure auditing. Validate rate propagation, seed disjointness, freeze ordering, detector equivalence, interval boundary cases, and cohort accounting before collecting trajectories.
