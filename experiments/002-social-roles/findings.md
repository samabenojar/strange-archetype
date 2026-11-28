# Experienced helper detector failed fresh validation

With the frozen cutoff of 0.22, the detector identified exactly the planted individual in 3 of 100 populations at the target effect size and 45 of 100 at the stronger effect. The protocol required 90 in each. All five negative conditions met the false-label criterion, with zero to three falsely labelled populations apiece. [Holdout counts and intervals](results/holdout/report.md)

One reason to expect low sensitivity follows from the scoring rule. If a fraction f of the opportunities in the target cell permit costly and effective help, the expected opening-rate interaction for the minimum positive is 0.20 times f. Even at f = 1 its expected interaction falls below the 0.22 cutoff. The two-window requirement further demands a repeat exceedance. This diagnoses a mismatch between the target effect and the calibrated decision threshold. The experiment measured scripted behavior, and the emergence question remains open.

The implementation represents route layouts through matched travel times, resets prior route training between windows, and matches the habitual opener's rate in expectation. The frozen settings and source hashes are in the [development record](results/develop/freeze.json). Both stages reproduced byte for byte on replay. This detector version is closed.
