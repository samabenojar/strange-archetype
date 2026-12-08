# Collective role turnover findings

A stable alternating A/B convention survived replacement of every original learner. Of 384 fresh donor rings, 87 (22.66%) had established a convention under the frozen qualification rule. All 87 preserved their original orientation under gradual turnover, in both copies of each ring bearing opposite starting conventions. Intact rings also retained both conventions in every block. Resetting all learners together erased orientation dependence. Twelve of 87 simultaneous-reset rings independently settled on a late convention; the other 75 remained unclassified. Their common future draws gave the same answer from both mirror labels, matching one original and opposing the other whenever they coordinated. [Protocol](protocol.md) · [Confirmation records](results/confirmation.json)

| Confirmation arm | Original / opposite / unclassified copies | Late successful encounters | Mean share preferring B | Ever qualified after final replacement | Median first qualifying sweep among observed |
| --- | --- | ---: | ---: | ---: | ---: |
| Gradual, one learner every 8 sweeps | 174 / 0 / 0 | 99.963% | 50.000% | 100.00% | 64 |
| Simultaneous, all at final replacement | 12 / 12 / 150 | 93.877% | 50.031% | 13.79% | 300.5 |
| Intact | 174 / 0 / 0 | 99.972% | 50.000% | 100.00% | 64 |

Each pair of mirror copies contributes one independent donor block. All 32 sites were replaced once in gradual turnover. The first and last incoming learners had 1,272 and 1,024 sweeps respectively from introduction to evaluation. Across incoming sites, recorded encounter exposure was 1,931–2,659 in gradual turnover and 1,884–2,201 in simultaneous turnover. All arms experienced the same 1,024-sweep post-turnover horizon. Sweep 64 is the earliest endpoint measurable with the two-window coordination rule. Most simultaneous-reset rings stayed unclassified despite successful production in nearly 94% of their late encounters.

Gradual minus simultaneous original-orientation retention was **+93.10 percentage points** (donor-block percentile 95% interval, +89.08 to +96.55). Gradual retention exceeded its shuffled-label expectation by **50.00 points**; the shuffle mean was 50.007% against the analytical 50%. Both prespecified lower limits cleared the +10-point margin. The signed contrast has a degenerate bootstrap interval [+50, +50] because every gradual block scored the sample maximum. As a supplemental check on finite-sample uncertainty, the exact two-sided 95% interval for both copies retaining the label in a fresh eligible block is 95.85%–100% (87/87). Even assigning the worst possible signed score to all remaining blocks gives a conservative lower limit of +45.85 points for the signed contrast.

The experiment establishes dependence on the founding orientation after complete turnover among donors that had already stabilized. At qualification, 41 natural donors had the first orientation and 46 the second before rotation and mirroring. The majority of attempted donors (297) never met the required stability in the two terminal donor windows. This study does not estimate transmission from those rings. Newcomers could learn while neighbors retained the local alternation, including neighbors who had themselves joined earlier. The data do not identify a unique transmission chain or how much information passed in any particular encounter. They concern a fixed ring, external random replacement order, two available alternating assignments, and a bounded observation horizon.

## Freeze and reproduction

The design, code and tests were committed at `0231de9`. Development qualified 21/96 donors with the first candidate criterion of two 64-sweep half-windows. Both 8- and 32-sweep intervals attained the same smaller co-primary effect of +50 points, and the frozen tie-break selected 8. The development records and selection were committed at `20d7e19` before opening the fresh confirmation seeds. [Development records](results/development.json) · [Configuration](config.json)

From the checkout root use fresh result paths. Both stages record source and protocol digests. The confirmation record binds the supplied development record by SHA-256.

```sh
run_dir=$(mktemp -d /tmp/collective-role-turnover.XXXXXXXX)
uv run python -m archetypal_dynamics.collective_role_turnover development --out "$run_dir/development.json"
uv run python -m archetypal_dynamics.collective_role_turnover confirmation --development "$run_dir/development.json" --out "$run_dir/confirmation.json"
```

The full repository suite passed 342 tests. Validation exercised mirrored action updates, full reset, qualification boundaries, and a scripted independent rediscovery case with a large raw retention contrast and zero label-specific advantage.

A fresh replay reproduced both records byte for byte. The development SHA-256 was `240e3b9e48fcf3c775d65b6dcf8a5b251b7899fd47116d580bf72aa3a1962c47`; confirmation was `b2a42f6d4d4f763733655f272d5b174b607464dd9ace857db3ac43014e62878e`.
