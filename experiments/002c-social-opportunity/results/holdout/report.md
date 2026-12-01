# Helping when help is possible — holdout

## Opportunity frequency

| Condition | Eligible / matched indices across all actors | Planted actor eligible per window, p10 / median / p90 |
|---|---:|---:|
| random | 26,977 / 51,200 (52.7%) | — |
| habitual | 26,888 / 51,200 (52.5%) | — |
| bottleneck | 26,848 / 51,200 (52.4%) | — |
| personal | 26,835 / 51,200 (52.4%) | — |
| novice | 27,016 / 51,200 (52.8%) | — |
| helper | 26,784 / 51,200 (52.3%) | 13.000 / 17.000 / 20.000 |
| switching_helper | 26,824 / 51,200 (52.4%) | 14.000 / 17.000 / 20.000 |

## current

Cutoff 0.47

Positive distributions use the planted actor. Negative distributions use the highest actor score per population. Peer-gate failures retain a score of −∞. Unscorable populations count against validation.

| Condition | Score p10 / median / p90 | Exact identifications or false/unscorable / 100 | 95% Wilson interval |
|---|---:|---:|---:|
| random | -0.077 / 0.155 / 0.333 | 2 | 0.006–0.070 |
| habitual | -0.073 / 0.125 / 0.333 | 3 | 0.010–0.085 |
| bottleneck | -0.090 / 0.133 / 0.341 | 3 | 0.010–0.085 |
| personal | -0.067 / 0.103 / 0.312 | 2 | 0.006–0.070 |
| novice | -0.045 / 0.188 / 0.420 | 4 | 0.016–0.098 |
| helper | -0.317 / -0.032 / 0.266 | 1 | 0.002–0.054 |
| switching_helper | 0.160 / 0.500 / 0.722 | 57 | 0.472–0.663 |

AUC against pooled negative population maxima (ties count as half): helper 0.278, switching_helper 0.885.

## eligible_per_window

Cutoff 0.32

Positive distributions use the planted actor. Negative distributions use the highest actor score per population. Peer-gate failures retain a score of −∞. Unscorable populations count against validation.

| Condition | Score p10 / median / p90 | Exact identifications or false/unscorable / 100 | 95% Wilson interval |
|---|---:|---:|---:|
| random | 0.000 / 0.105 / 0.231 | 4 | 0.016–0.098 |
| habitual | 0.000 / 0.125 / 0.235 | 2 | 0.006–0.070 |
| bottleneck | -0.056 / 0.077 / 0.238 | 3 | 0.010–0.085 |
| personal | -0.056 / 0.105 / 0.250 | 2 | 0.006–0.070 |
| novice | 0.000 / 0.118 / 0.250 | 2 | 0.006–0.070 |
| helper | -0.176 / 0.000 / 0.278 | 5 | 0.022–0.112 |
| switching_helper | 0.333 / 0.500 / 0.688 | 91 | 0.838–0.952 |

AUC against pooled negative population maxima (ties count as half): helper 0.372, switching_helper 0.977.

## eligible_pooled

Cutoff 0.38

Positive distributions use the planted actor. Negative distributions use the highest actor score per population. Peer-gate failures retain a score of −∞. Unscorable populations count against validation.

| Condition | Score p10 / median / p90 | Exact identifications or false/unscorable / 100 | 95% Wilson interval |
|---|---:|---:|---:|
| random | 0.071 / 0.167 / 0.296 | 3 | 0.010–0.085 |
| habitual | 0.086 / 0.184 / 0.310 | 2 | 0.006–0.070 |
| bottleneck | 0.057 / 0.175 / 0.306 | 2 | 0.006–0.070 |
| personal | 0.061 / 0.172 / 0.297 | 1 | 0.002–0.054 |
| novice | 0.103 / 0.212 / 0.324 | 3 | 0.010–0.085 |
| helper | -0.062 / 0.182 / 0.355 | 7 | 0.034–0.137 |
| switching_helper | 0.464 / 0.594 / 0.750 | 95 | 0.888–0.978 |

AUC against pooled negative population maxima (ties count as half): helper 0.468, switching_helper 0.996.

## Two-window score requirement

The cutoff is fixed within each row. Both comparisons retain the requirement for effective help to two distinct novice peers in each window. Exact labels require the planted actor alone.

| Method | Positive | Planted actor qualifies in either window | Planted actor qualifies in both | Exact labels, either / both | False or unscorable range per control, either / both |
|---|---|---:|---:|---:|---:|
| current recalibrated (0.47) | helper | 23 | 1 | 16 / 1 | 49–70 / 2–4 |
| current recalibrated (0.47) | switching_helper | 91 | 57 | 56 / 57 | 49–70 / 2–4 |
| current published (0.44) | helper | 29 | 1 | 19 / 1 | 56–80 / 2–6 |
| current published (0.44) | switching_helper | 94 | 62 | 52 / 60 | 56–80 / 2–6 |
| eligible per window (0.32) | helper | 50 | 5 | 29 / 5 | 38–73 / 2–4 |
| eligible per window (0.32) | switching_helper | 100 | 93 | 56 / 91 | 38–73 / 2–4 |

Frozen detector failed all comparison criteria.
