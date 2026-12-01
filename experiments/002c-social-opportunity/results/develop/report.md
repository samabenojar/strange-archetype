# Helping when help is possible — develop

## Opportunity frequency

| Condition | Eligible / matched indices across all actors | Planted actor eligible per window, p10 / median / p90 |
|---|---:|---:|
| random | 26,828 / 51,200 (52.4%) | — |
| habitual | 26,563 / 51,200 (51.9%) | — |
| bottleneck | 26,892 / 51,200 (52.5%) | — |
| personal | 26,830 / 51,200 (52.4%) | — |
| novice | 26,955 / 51,200 (52.6%) | — |
| helper | 26,978 / 51,200 (52.7%) | 13.000 / 17.000 / 21.000 |
| switching_helper | 26,917 / 51,200 (52.6%) | 13.000 / 17.000 / 21.000 |

## current

Cutoff 0.47

Positive distributions use the planted actor. Negative distributions use the highest actor score per population. Peer-gate failures retain a score of −∞. Unscorable populations count against validation.

| Condition | Score p10 / median / p90 | Exact identifications or false/unscorable / 100 | 95% Wilson interval |
|---|---:|---:|---:|
| random | -0.125 / 0.125 / 0.389 | 5 | 0.022–0.112 |
| habitual | -0.125 / 0.125 / 0.349 | 2 | 0.006–0.070 |
| bottleneck | -0.048 / 0.111 / 0.361 | 3 | 0.010–0.085 |
| personal | -0.005 / 0.130 / 0.310 | 1 | 0.002–0.054 |
| novice | 0.033 / 0.198 / 0.385 | 5 | 0.022–0.112 |
| helper | -0.382 / 0.062 / 0.287 | 2 | 0.006–0.070 |
| switching_helper | 0.175 / 0.449 / 0.765 | 47 | 0.375–0.567 |

AUC against pooled negative population maxima (ties count as half): helper 0.353, switching_helper 0.878.

## eligible_per_window

Cutoff 0.32

Positive distributions use the planted actor. Negative distributions use the highest actor score per population. Peer-gate failures retain a score of −∞. Unscorable populations count against validation.

| Condition | Score p10 / median / p90 | Exact identifications or false/unscorable / 100 | 95% Wilson interval |
|---|---:|---:|---:|
| random | 0.000 / 0.118 / 0.235 | 2 | 0.006–0.070 |
| habitual | -0.059 / 0.077 / 0.188 | 2 | 0.006–0.070 |
| bottleneck | -0.053 / 0.080 / 0.214 | 2 | 0.006–0.070 |
| personal | -0.050 / 0.071 / 0.250 | 1 | 0.002–0.054 |
| novice | 0.000 / 0.133 / 0.273 | 4 | 0.016–0.098 |
| helper | -0.167 / 0.077 / 0.312 | 9 | 0.048–0.162 |
| switching_helper | 0.267 / 0.500 / 0.688 | 87 | 0.790–0.922 |

AUC against pooled negative population maxima (ties count as half): helper 0.492, switching_helper 0.982.

## eligible_pooled

Cutoff 0.38

Positive distributions use the planted actor. Negative distributions use the highest actor score per population. Peer-gate failures retain a score of −∞. Unscorable populations count against validation.

| Condition | Score p10 / median / p90 | Exact identifications or false/unscorable / 100 | 95% Wilson interval |
|---|---:|---:|---:|
| random | 0.031 / 0.176 / 0.320 | 1 | 0.002–0.054 |
| habitual | 0.034 / 0.167 / 0.295 | 2 | 0.006–0.070 |
| bottleneck | 0.062 / 0.161 / 0.292 | 2 | 0.006–0.070 |
| personal | 0.056 / 0.171 / 0.286 | 2 | 0.006–0.070 |
| novice | 0.103 / 0.219 / 0.333 | 3 | 0.010–0.085 |
| helper | 0.000 / 0.194 / 0.400 | 12 | 0.070–0.198 |
| switching_helper | 0.455 / 0.610 / 0.771 | 94 | 0.875–0.972 |

AUC against pooled negative population maxima (ties count as half): helper 0.536, switching_helper 0.996.

## Two-window score requirement

The cutoff is fixed within each row. Both comparisons retain the requirement for effective help to two distinct novice peers in each window. Exact labels require the planted actor alone.

| Method | Positive | Planted actor qualifies in either window | Planted actor qualifies in both | Exact labels, either / both | False or unscorable range per control, either / both |
|---|---|---:|---:|---:|---:|
| current recalibrated (0.47) | helper | 27 | 2 | 17 / 2 | 35–59 / 1–5 |
| current recalibrated (0.47) | switching_helper | 90 | 47 | 52 / 47 | 35–59 / 1–5 |
| current published (0.44) | helper | 29 | 3 | 15 / 3 | 41–67 / 2–7 |
| current published (0.44) | switching_helper | 93 | 52 | 45 / 52 | 41–67 / 2–7 |
| eligible per window (0.32) | helper | 47 | 9 | 28 / 9 | 42–67 / 1–4 |
| eligible per window (0.32) | switching_helper | 100 | 87 | 64 / 87 | 42–67 / 1–4 |

Development cutoffs use negative controls only.
