# Research resume

Checkpointed 2026-11-28. Branches are saved locally. This repository has no configured remote. The verified Git bundle and a separate archive of local scientific results and setup records are in `.research/checkpoints/2026-11-28/` under the main checkout. Bulk outputs and historical raw holdout files stay outside Git. No experiments were run during checkpointing.

| Worktree | Branch | Checkpoint |
| --- | --- | --- |
| `/home/samabenojar/projects/strange-archetypes` | `main` | Commit containing this file |
| `/home/samabenojar/projects/strange-archetypes-002-social-roles` | `research/002-social-roles` | `0848732` |
| `/home/samabenojar/projects/strange-archetypes-independent-excitable-lattice` | `research/independent-excitable-lattice` | `c7a3c83` |
| `/home/samabenojar/projects/strange-archetypes-spatial-mechanism-feasibility` | `research/spatial-mechanism-feasibility` | `dc230af` |

## Social Roles

- **002, 002B, 002C closed with failed detector criteria.** Early variants missed the regular helper. 002C's eligible-only score improved detection of the stronger switching helper, while the regular helper remained poorly identified.
- **002D complete as development evidence.** The known-rate eight-actor benchmark first met both targets at 83 eligible target probes per actor. Against all scripted controls, the enriched two-contrast score first met the exploratory point-estimate criteria at 256 total probes per actor in the tested grid. See `experiments/002d-social-identifiability/results/report.md`.
- **002E passed the frozen synthetic holdout.** With 208 eligible probes per actor and cutoff 0.125 for the two-contrast rule, exact identification was 92.0% for the regular helper and 100.0% for the stronger helper. All five controls met the upper-bound criterion. The result establishes performance on scripted helpers. Independent role emergence remains open. See `experiments/002e-social-observation-validation/results/holdout/report.md`.
- **002F and 002G closed.** Scripted probe validation passed. Effective help increased next-round return opportunities, but the expected payoff stayed below the opening cost. Reward centering reduced variance and all four development conditions had zero repeat qualifiers in 256 populations each. Reopen only with a specific cost or feedback change backed by a calculation or prior evidence that helping could pay. See the [002G closeout](experiments/002g-social-feedback/findings.md).

## Independent Excitable Lattice

- **Feasibility and cadence work complete with failed gates.** The 184-point budget lacked enough complete lattice windows. At 92 points, dependence defeated the labelled screen. Wider spacing improved information per mover frame, and the frozen shape and recurrence candidate failed fresh validation.
- **Support and disappearance study complete with a failed combined rule.** Conditional-distinct sampling accounted for more of the signed shift than grid placement in controlled renders. The Fourier power gate rejected all 384 continuous-persistence controls. Endpoint shape identity still missed returns and accepted a 90° two-dimensional replacement in 12/32 mover trials under both renderers.
- **Next.** Review the recorded attribution and replacement failures in `experiments/independent-excitable-lattice/support-disappearance-results.md`. Keep the proposed mechanism comparison pending a separately frozen endpoint-identity assay and fresh labelled validation.

## Spatial Mechanism Feasibility

- **Pilot and measurement revision complete with failed gates.** The 184-point budget was incomplete on lattice paths. The 92-point budget was count-feasible, with mover dependence outside the stress panel's coverage. The revised shape detector failed development separation and passed only the diagonal fresh stratum. Scheduled recurrence accepted 32/32 lattice positives and 28/32 continuous positives against a 29/32 requirement. All negative controls were rejected.
- **Support calibration.** The fitted support gains passed their bounds and improved the development separation gap. Fresh shape holdout passed its frozen gate. Connected recurrence passed its frozen gate. The full mechanism comparison remains pending.
- **Measurement coverage.** Both mechanisms met the 92-point count rule. Adaptive movers failed dependence coverage, and the isolated cadence pilot found no qualifying schedule. See the [coverage results](experiments/spatial-mechanism-feasibility/measurement-coverage/findings.md).
- **Closed with failed benchmark validation.** The revised benchmark covered both archived mover cohorts, then missed the fresh labelled gates for axial shape matching and continuous connected recurrence. The fresh 32-trajectory-per-mechanism cohort stayed unopened. The spatial mechanism comparison remains unresolved and requires a separate protocol. See the [closeout](experiments/spatial-mechanism-feasibility/connected-stress/findings.md).

## Completed work on main

001K is closed at `9c68aa6`. Revised noise reduced late signed alignment with twist off by 0.278, with adjusted interval [−0.332, −0.227]. The other simple effects, the interaction, and the 001J candidate comparison remain unresolved. See the [001K closeout](experiments/001k-circle-factorial/review.md). Earlier archived 001 studies remain on `main`.

## Resume safely

```sh
cd /home/samabenojar/projects/strange-archetypes
git worktree list
git status --short --branch
codex -C /home/samabenojar/projects/strange-archetypes-002-social-roles
codex -C /home/samabenojar/projects/strange-archetypes-independent-excitable-lattice
codex -C /home/samabenojar/projects/strange-archetypes-spatial-mechanism-feasibility
```

In the selected worktree, check `git status --short --branch` and `git log -1 --oneline` before editing. If dependencies need refreshing, use `uv sync --locked --link-mode copy`. Read the relevant protocol and reproduction notes before running anything. Reserve a fresh local run parent with `mkdir -p .research/runs && mktemp -d .research/runs/run.XXXXXXXX` and use a fresh child path when the runner requires a nonexistent destination. Keep frozen inputs, seeds, and prior output paths intact.

To recover elsewhere, use `git clone -b main /path/to/repository.bundle recovered-research` and inspect its branch refs with `git branch -a`. Inspect `local-research.tar` with `tar -tf` and extract it into a separate empty directory before restoring selected files. It contains historical holdout data.
