# Experiment 002G — Feedback and credit

## Original learner

Open and close are exact next-round return opening probabilities under intervention.

| Returns | State | Open | Close | Arrival gain | Net payoff | Stored gap | Reward variance reduction |
|---|---|---:|---:|---:|---:|---:|---:|
| direct | all | 11.08% | 6.86% | +2.45% | -0.877 | -1.517 | 83.5% |
| direct | familiar/novice | 13.08% | 8.67% | +2.24% | -0.888 | -1.851 | 83.0% |
| direct | familiar/novice, effective giving | 13.09% | 9.01% | +2.08% | -0.896 | -1.856 | 82.2% |
| shuffled | all | 8.70% | 6.73% | +1.15% | -0.942 | -1.555 | 84.3% |
| shuffled | familiar/novice | 9.96% | 8.34% | +0.85% | -0.957 | -1.868 | 83.8% |
| shuffled | familiar/novice, effective giving | 10.18% | 8.65% | +0.80% | -0.960 | -1.876 | 83.1% |

| Learner | Returns | Pooled labels | Repeat qualifiers | Mean exact repeat gap |
|---|---|---:|---:|---:|
| original | direct | 4/256 | 1/256 | -0.007 |
| original | shuffled | 6/256 | 1/256 | -0.008 |

## Centered arrival development comparison

| Learner | Returns | Pooled labels | Repeat qualifiers | Mean exact repeat gap |
|---|---|---:|---:|---:|
| original | direct | 5/256 | 0/256 | -0.004 |
| original | shuffled | 3/256 | 0/256 | -0.005 |
| centered_arrival | direct | 1/256 | 0/256 | +0.012 |
| centered_arrival | shuffled | 0/256 | 0/256 | +0.013 |

| Candidate direct advantage over | Repeat difference | Conservative lower bound | Exact gap improvement |
|---|---:|---:|---:|
| candidate shuffled | +0.00% | -1.92% | -0.001 |
| original direct | +0.00% | -1.92% | +0.016 |

Decision **stop**.
Confirmation was not opened in development.
