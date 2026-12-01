# Registered closure development results

**No candidate qualified for confirmation.** All 8,928 prespecified trajectories completed. The 2-, 4- and 8-frame candidates missed 33, 26 and 24 required cell-by-metric checks respectively, each requiring at least 22/24 correct. The freeze command rejected the record. The confirmation seed remains unopened. These are development results with fitted thresholds, not independent estimates of detector performance.

The [protocol](registered-closure-protocol.md) and code were committed at `691440e` before the panel. A preliminary smoke check accidentally used the originally proposed development root before that commit; both roots were replaced before the committed protocol, and the smoke observation was excluded. The development root was `2026120401` and the reserved confirmation root is `2026120402`.

| Block size | Lattice gap margin | Mover gap margin | Lattice identity margin | Mover identity margin | Missed checks |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2 | 0.000644 | -0.001827 | 0.000822 | -0.000620 | 33 |
| 4 | 0.000644 | -0.001827 | 0.000727 | -0.000504 | 26 |
| 8 | 0.000644 | -0.001827 | 0.000890 | -0.000172 | 24 |

Margins are the smallest high-class 10th percentile minus the largest low-class 95th percentile across required cells. The gap margin is shared because all candidates use the same gap statistic. On movers, the limiting low gap cell was a moderate translating geometry replacement with diagonal geometry and renewal; the limiting high cell was weak moderate phase-drifting diagonal persistence with renewal. For eight-frame closure, the limiting identity cells were fast translating axial returns and stationary two-dimensional 90° replacements, both with renewal movers. In the latter cell, the eight-frame candidate correctly rejected 20/24 for identity and the combined rule, below 22/24. The full [summary](registered-closure-results/development/summary.json) records thresholds, limiting cells and every miss.

The [paired comparison](registered-closure-results/comparison.json) scores the previous motion-aware candidate with its earlier development thresholds and the new candidates with thresholds fitted on this panel. Across all 8,928 trajectories, the previous and eight-frame rules classified absence correctly 6,368 and 8,521 times respectively; the new calibration includes weak persistence, whereas the earlier one did not. Identity counts include persistent paths where endpoint identity is descriptive, and combined counts include many negative controls; they do not replace the required cell gates. Registration and pooling did not resolve the limiting mover separation under these synthetic observation processes. No conclusion about physical disappearance or cross-mechanism equivalence follows.

The compressed [score archive](registered-closure-results/development/runs.jsonl.gz) has SHA-256 `e735762aac4d5e88c0f557bf9639b08510fa41b475f98c011a63bc2c0461cd78`. Its metadata records the protocol and code hashes. The development decision was regenerated from the archive, and an attempted freeze correctly rejected it. The separate known-translation and allocation tests and the full unittest suite passed. Interrupted output is incomplete and cannot qualify; this run completed normally.
