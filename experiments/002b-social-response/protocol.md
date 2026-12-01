# Experiment 2b — Response to meaningful help opportunities

This study uses the [scripted populations from Experiment 2](../002-social-roles/protocol.md). The encounter generator, 32 matched encounter indices per cell, two independent layout windows, and distinct-peer requirement carry over. The new score asks whether an actor changes its opening behavior when opening would provide costly, effective help. Determine eligibility by replaying the open and closed counterfactuals before examining the observed opening. At each matched index, eligibility is shared across the four experience cells.

For each actor and window, calculate the novice-minus-experienced peer opening preference on the familiar route, then subtract the same preference on the unfamiliar route. Compute this interaction separately for eligible and ineligible indices. The window score is the eligible interaction minus the ineligible interaction, in opening probability units. Each interaction uses the number of indices in its own group as the denominator. A context preference present equally in both groups cancels. The scripted regular and stronger helpers have population-level response contrasts of 0.20 and 0.60 respectively.

The same actor must strictly exceed the cutoff and provide effective help for at least two distinct novice peers on the familiar route in each window. An incomplete match, inconsistent eligibility across matched cells, or a missing eligibility group for any actor in either window makes the population unscorable. The detector receives encounters only. Store planted identities separately from scores.

Use 100 independent populations per evaluated condition. Use development seed 27121 to choose the lowest cutoff from 0.00 through 4.00 by 0.01 that allows at most five false or unscorable populations in each negative control. Freeze the cutoff, seeds, source hashes, and protocol hash before generating holdout. Use fresh holdout seed 27122. Require exactly the planted actor in at least 90 of 100 populations in each positive and at most five false or unscorable populations in each negative. Report two-sided 95% Wilson intervals. A failed version closes after holdout.

Run from the repository root using a fresh output path. Run development first and use the same path for holdout. An exit code of 2 with a completed report denotes a failed calibration criterion.

    python -m archetypal_dynamics.social_response develop --out /tmp/social-response-run
    python -m archetypal_dynamics.social_response holdout --out /tmp/social-response-run
