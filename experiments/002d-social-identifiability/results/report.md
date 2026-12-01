# Regular helper identifiability

## Known-rate benchmarks

| Actors | Eligible probes per actor | Open at least | False population | Exact identification |
|---:|---:|---:|---:|---:|
| 1 | 47 | 15 | 3.7% | 90.1% |
| 8 | 83 | 27 | 3.9% | 90.3% |

## Best possible exact identity against the random control

An ideal rule knows the opening probabilities and picks one actor with the maximum likelihood ratio. At a 5% false-population limit it may abstain. The forced-guess column always names an actor.

| Design | Total probes per actor | Optimal exact at 5% false | Optimal exact if forced to guess |
|---|---:|---:|---:|
| natural | 64 | 55.6% | 85.4% |
| natural | 128 | 87.8% | 97.3% |
| natural | 192 | 97.5% | 99.5% |
| natural | 256 | 99.5% | 99.9% |
| eligible only | 32 | 53.7% | 84.1% |
| eligible only | 64 | 86.0% | 96.8% |
| eligible only | 96 | 96.9% | 99.4% |
| eligible only | 128 | 99.4% | 99.9% |

## Independent development assessment

All design lengths are per window. Cutoffs were calibrated independently for each row. False range covers the five negative population maxima. The CSV records each condition and its Wilson interval. The last column uses point-estimate criteria.

| Design | Probes/window | Median total eligible | Score | Cutoff | Regular exact | Stronger exact | False range | Meets regular + controls |
|---|---:|---:|---|---:|---:|---:|---:|---|
| natural | 32 | 33 | target_only | 0.818 | 0.0% | 41.9% | 0.0%–3.1% | no |
| natural | 32 | 33 | matched_both_windows | 0.333 | 6.7% | 80.2% | 1.2%–2.3% | no |
| natural | 32 | 33 | matched_pooled | 0.407 | 8.0% | 92.2% | 1.1%–4.1% | no |
| natural | 32 | 33 | two_contrasts_pooled | 0.310 | 8.2% | 99.6% | 0.1%–4.3% | no |
| natural | 64 | 67 | target_only | 0.757 | 0.0% | 81.4% | 0.0%–2.6% | no |
| natural | 64 | 67 | matched_both_windows | 0.231 | 17.2% | 97.4% | 1.1%–4.8% | no |
| natural | 64 | 67 | matched_pooled | 0.297 | 17.4% | 98.9% | 0.9%–3.0% | no |
| natural | 64 | 67 | two_contrasts_pooled | 0.222 | 24.7% | 99.9% | 0.0%–3.7% | no |
| natural | 96 | 101 | target_only | 0.723 | 0.0% | 96.3% | 0.0%–3.8% | no |
| natural | 96 | 101 | matched_both_windows | 0.186 | 29.5% | 98.9% | 2.2%–4.5% | no |
| natural | 96 | 101 | matched_pooled | 0.235 | 32.3% | 99.0% | 1.2%–3.9% | no |
| natural | 96 | 101 | two_contrasts_pooled | 0.177 | 51.8% | 99.9% | 0.0%–3.7% | no |
| natural | 128 | 134 | target_only | 0.707 | 0.0% | 99.5% | 0.0%–3.1% | no |
| natural | 128 | 134 | matched_both_windows | 0.164 | 40.4% | 98.8% | 1.7%–4.3% | no |
| natural | 128 | 134 | matched_pooled | 0.199 | 49.3% | 99.0% | 1.5%–4.6% | no |
| natural | 128 | 134 | two_contrasts_pooled | 0.160 | 67.3% | 100.0% | 0.0%–2.8% | no |
| natural | 160 | 168 | target_only | 0.699 | 0.0% | 99.9% | 0.0%–2.0% | no |
| natural | 160 | 168 | matched_both_windows | 0.146 | 52.6% | 98.7% | 1.4%–3.7% | no |
| natural | 160 | 168 | matched_pooled | 0.178 | 62.6% | 98.9% | 1.1%–4.2% | no |
| natural | 160 | 168 | two_contrasts_pooled | 0.140 | 83.1% | 100.0% | 0.0%–3.4% | no |
| natural | 192 | 202 | target_only | 0.689 | 0.0% | 100.0% | 0.0%–2.7% | no |
| natural | 192 | 202 | matched_both_windows | 0.133 | 61.6% | 98.3% | 1.7%–3.7% | no |
| natural | 192 | 202 | matched_pooled | 0.167 | 69.5% | 98.8% | 0.9%–3.1% | no |
| natural | 192 | 202 | two_contrasts_pooled | 0.130 | 90.7% | 100.0% | 0.0%–2.8% | yes |
| natural | 256 | 268 | target_only | 0.678 | 0.0% | 100.0% | 0.0%–2.4% | no |
| natural | 256 | 268 | matched_both_windows | 0.114 | 75.8% | 98.3% | 1.6%–4.1% | no |
| natural | 256 | 268 | matched_pooled | 0.143 | 85.2% | 99.1% | 1.3%–3.8% | no |
| natural | 256 | 268 | two_contrasts_pooled | 0.112 | 98.2% | 100.0% | 0.0%–3.1% | yes |
| natural | 384 | 403 | target_only | 0.663 | 0.0% | 100.0% | 0.0%–2.6% | no |
| natural | 384 | 403 | matched_both_windows | 0.098 | 90.8% | 99.2% | 1.0%–2.9% | yes |
| natural | 384 | 403 | matched_pooled | 0.120 | 97.0% | 99.2% | 1.0%–2.7% | yes |
| natural | 384 | 403 | two_contrasts_pooled | 0.092 | 99.9% | 100.0% | 0.0%–3.1% | yes |
| enriched | 16 | 32 | target_only | 0.812 | 0.0% | 35.0% | 0.0%–1.9% | no |
| enriched | 16 | 32 | matched_both_windows | 0.312 | 6.7% | 79.7% | 1.1%–2.4% | no |
| enriched | 16 | 32 | matched_pooled | 0.406 | 8.1% | 88.1% | 0.7%–2.9% | no |
| enriched | 16 | 32 | two_contrasts_pooled | 0.312 | 7.0% | 99.2% | 0.0%–2.9% | no |
| enriched | 32 | 64 | target_only | 0.750 | 0.0% | 78.8% | 0.0%–3.7% | no |
| enriched | 32 | 64 | matched_both_windows | 0.250 | 10.7% | 97.4% | 0.7%–1.4% | no |
| enriched | 32 | 64 | matched_pooled | 0.297 | 16.1% | 98.6% | 0.5%–2.2% | no |
| enriched | 32 | 64 | two_contrasts_pooled | 0.234 | 17.9% | 100.0% | 0.0%–2.5% | no |
| enriched | 48 | 96 | target_only | 0.729 | 0.0% | 92.7% | 0.0%–2.2% | no |
| enriched | 48 | 96 | matched_both_windows | 0.188 | 26.8% | 98.0% | 0.9%–2.5% | no |
| enriched | 48 | 96 | matched_pooled | 0.240 | 35.3% | 98.1% | 1.0%–2.9% | no |
| enriched | 48 | 96 | two_contrasts_pooled | 0.177 | 48.0% | 100.0% | 0.0%–3.3% | no |
| enriched | 64 | 128 | target_only | 0.711 | 0.0% | 98.7% | 0.0%–2.9% | no |
| enriched | 64 | 128 | matched_both_windows | 0.156 | 40.5% | 98.3% | 1.3%–3.7% | no |
| enriched | 64 | 128 | matched_pooled | 0.203 | 48.5% | 98.3% | 1.1%–3.1% | no |
| enriched | 64 | 128 | two_contrasts_pooled | 0.156 | 67.5% | 100.0% | 0.0%–3.8% | no |
| enriched | 80 | 160 | target_only | 0.700 | 0.0% | 99.7% | 0.0%–3.1% | no |
| enriched | 80 | 160 | matched_both_windows | 0.150 | 46.6% | 98.8% | 1.1%–2.0% | no |
| enriched | 80 | 160 | matched_pooled | 0.181 | 60.5% | 98.7% | 1.2%–3.7% | no |
| enriched | 80 | 160 | two_contrasts_pooled | 0.138 | 81.6% | 99.9% | 0.0%–4.9% | no |
| enriched | 96 | 192 | target_only | 0.693 | 0.0% | 99.9% | 0.0%–2.6% | no |
| enriched | 96 | 192 | matched_both_windows | 0.135 | 57.1% | 98.9% | 1.3%–2.3% | no |
| enriched | 96 | 192 | matched_pooled | 0.167 | 73.3% | 98.2% | 1.7%–4.4% | no |
| enriched | 96 | 192 | two_contrasts_pooled | 0.130 | 89.1% | 99.9% | 0.0%–3.3% | no |
| enriched | 128 | 256 | target_only | 0.680 | 0.0% | 100.0% | 0.0%–3.5% | no |
| enriched | 128 | 256 | matched_both_windows | 0.117 | 74.9% | 98.8% | 1.2%–3.1% | no |
| enriched | 128 | 256 | matched_pooled | 0.145 | 85.9% | 99.2% | 1.1%–4.1% | no |
| enriched | 128 | 256 | two_contrasts_pooled | 0.113 | 96.9% | 100.0% | 0.0%–3.6% | yes |
| enriched | 192 | 384 | target_only | 0.664 | 0.0% | 100.0% | 0.0%–3.9% | no |
| enriched | 192 | 384 | matched_both_windows | 0.099 | 90.1% | 98.7% | 0.9%–2.3% | yes |
| enriched | 192 | 384 | matched_pooled | 0.120 | 95.4% | 98.9% | 1.1%–3.1% | yes |
| enriched | 192 | 384 | two_contrasts_pooled | 0.091 | 100.0% | 99.9% | 0.0%–4.9% | yes |
