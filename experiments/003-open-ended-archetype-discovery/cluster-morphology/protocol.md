# Experiment 003: cluster morphology

**Readout frozen before opening the archived fields.** Nearest-neighbour co-activation recurred in 32/32 runs from each full-model start and 0/32 under each activity-matched uncoupled start. This establishes local clustering but does not tell us whether one connected patch usually holds most of the activity or whether activity is split among patches.

Use only the 64 original full-model confirmation runs, 32 Bernoulli and 32 fixed-count starts. Verify the decompressed records against the tracked confirmation digest, exact cohort membership against `config.json`, and each field archive against its record. A missing or invalid input blocks the readout; do not replace it or simulate anything new.

Sample zero-based frame indices `32 + 64*k` for `k = 0,…,15`, one midpoint per 64 recorded frames. Join active sites sharing a side, wrapping both lattice axes. Score the largest component size divided by the active count; score empty frames as zero and count them separately. A majority requires a share strictly greater than 0.5. A run is majority-dominated when at least 9 of 16 frames have a majority; call this outcome usual in an archived family only if at least 17 of its 32 runs qualify.

Report all sampled measurements and the run-level distribution by family, with the median and range of majority-frame counts and empty-frame totals. Show frame 32 of run index zero for each family on the same binary scale. This is a retrospective description of the 003 cohort at fixed sampled times, not an independent confirmation or evidence for a particular shape, persistent object identity, or psychology.
