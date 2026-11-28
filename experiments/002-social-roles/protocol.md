# Experiment 2 — Experienced helper calibration

Scripted populations test recognition of costly assistance. Eight actors encounter two mirrored routes in each of two independently drawn layouts. Three prior solo successes give familiarity and zero gives inexperience. The second layout reverses prior solo training by route. Experience is fixed before the window. Each encounter is a fresh probe following that history. The actor, distance, traffic, shortcut and detour are matched across all four experience cells at each of 32 indices. Physical route identity changes with actor familiarity within a window and is counterbalanced across windows. Geometry here is represented by travel times.

Opening takes one turn and can remove a detour for the peer. Both counterfactuals share all travel conditions. Effective help requires peer arrival within five turns only when opened and an increase in the actor's own travel time. The score uses all opening opportunities. For each actor compute its novice-minus-experienced peer opening rate on its familiar route minus the same preference on its unfamiliar route. Require the score strictly above the cutoff and effective help to two distinct novice peers on its familiar route in each window.

The focal actor in the minimum positive opens with probability .40 on effective familiar-route novice-peer opportunities and .20 elsewhere. The easier switching positive uses .80 and also changes route with its training. Negative conditions use random .20 opening, a habitual opener matched in expected overall rate, a familiar-route bottleneck opener, own-travel-time savings, or a general novice preference. Actor identity is randomized. Store truth separately from detector scores.

Use 100 independent populations per condition per split. Select the lowest cutoff from .00 through 1.00 by .01 with at most five falsely labelled populations in each development negative. Freeze the cutoff, source and protocol hashes, and seeds before holdout. On fresh holdout require exactly the planted actor in at least 90 populations per positive and any false label in at most five populations per negative. Count incomplete populations against each criterion. Report two-sided 95% Wilson intervals separately. A failed version closes after the holdout. The scientific endpoint is detector performance on these scripted examples.

From the repository root run the following in order, using a new output directory for each independent replay.

    python -m archetypal_dynamics.social_calibration develop --out /tmp/social-run
    python -m archetypal_dynamics.social_calibration holdout --out /tmp/social-run
