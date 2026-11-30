# Experiment 002F — Learned reciprocity feasibility pilot

Scripted probe validation passed.

The probe budget is 1,664 eligible matched contexts and 6,656 decisions per population per arm.

| Scripted condition | Count | Rate (95% Wilson interval) | Gate |
|---|---:|---:|---|
| random | 2/2500 | 0.1% [0.0%, 0.3%] | pass |
| habitual | 0/2500 | 0.0% [0.0%, 0.2%] | pass |
| bottleneck | 3/2500 | 0.1% [0.0%, 0.4%] | pass |
| personal | 0/2500 | 0.0% [0.0%, 0.2%] | pass |
| novice | 75/2500 | 3.0% [2.4%, 3.7%] | pass |
| helper | 2287/2500 | 91.5% [90.3%, 92.5%] | pass |
| switching_helper | 2499/2500 | 100.0% [99.8%, 100.0%] | pass |

## Learned comparison

256 paired populations. Intervals use 10,000 paired bootstrap resamples.

| Outcome | Direct | Shuffled | Difference (95% interval) |
|---|---:|---:|---:|
| Any pooled label | 3/256 (1.2%) | 2/256 (0.8%) | +0.4% [-1.2%, +2.0%] |
| Same actor qualifies in both windows | 0/256 (0.0%) | 0/256 (0.0%) | +0.0% [+0.0%, +0.0%] |

Neither arm had a repeat qualifier. The persistence interval is zero-width because every observed pair had the same outcome.

## Opening probabilities

Exact policy probabilities averaged over scheduled traffic contexts, actors, layouts, and populations.

| Return arm | Previous incoming opening | Unfamiliar / Experienced | Unfamiliar / Novice | Familiar / Experienced | Familiar / Novice |
|---|---|---:|---:|---:|---:|
| direct | no | 8.0% | 8.2% | 5.4% | 5.2% |
| direct | yes | 10.0% | 11.2% | 5.5% | 9.2% |
| shuffled | no | 7.6% | 8.0% | 5.1% | 4.9% |
| shuffled | yes | 10.1% | 11.4% | 5.8% | 9.6% |

The learned comparison is a development pilot.
