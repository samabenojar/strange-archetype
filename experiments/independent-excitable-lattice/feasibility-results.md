# Candidate feasibility and serial-dependence results

Neither [frozen configuration](bispectrum-frozen.json) advanced through the
[prespecified checkpoint](feasibility-protocol.md). The 184-point setting lacked
complete lattice windows. The 92-point setting passed count feasibility and failed
the labelled dependence stress screen. The full comparison did not run.

| Fixed points | Mechanism | Native count range in scheduled windows | Eligible frames | Complete windows | Median effective frames per complete-window profile coordinate |
| ---: | --- | ---: | ---: | ---: | ---: |
| 184 | Lattice | 141–368 | 4,471/4,608 | 3/36 | 80.4 |
| 184 | Movers | 461 | 4,608/4,608 | 36/36 | 7.1 |
| 92 | Lattice | 140–368 | 6,144/6,144 | 24/24 | 202.9 |
| 92 | Movers | 461 | 6,144/6,144 | 24/24 | 9.1 |

Lattice native counts had a median of 236 over the 92-point schedule's window medians.
At 92 points, median lag-one shape-profile correlation was 0.111 on the lattice and
0.963 for movers. The independent half-step diagnostic gave 0.956 and 9.9 effective
frames for movers. These are coordinatewise autocorrelation estimates on observations
with identity-priority thinning. At 184 points the lattice estimate covers the three
complete windows only. [Pilot data](feasibility-results/pilot.json)

The 92-point screen used surrogate autocorrelation times of 2 frames for lattice and
45 frames for movers, derived from the pilot. The frozen threshold was
0.0031464126262909595. Accepted comparisons are out of 32 per cell.

| Stratum | Lattice matches | Continuous matches | Cross-support matches | 90° nonmatches accepted | 180° nonmatches accepted |
| --- | ---: | ---: | ---: | ---: | ---: |
| Axial | 31 | 5 | 7 | 7 | 0 |
| Diagonal | 30 | 8 | 13 | 2 | 0 |
| Two-dimensional | 30 | 6 | 10 | 4 | 0 |

The required minima were 29 for matches and maxima were 3 for nonmatches. Most
true continuous and cross-support matches were rejected. The calibrated surrogate models
whole-cloud retention. Its acceptance rates apply to that stress test. Actual trajectories
can mix partial turnover and migration differently, and disks, larger systems, varying
detector counts and the spatial-change assay remain unvalidated. [92-point screen](feasibility-results/dependent-92.json)
[184-point eligibility](feasibility-results/dependent-184.json)

## Reproduction

Run from the repository root with the locked Python environment and a C++20 compiler.
The recorded run used GCC 15.2.0, Python 3.12.13 and NumPy 2.5.5. Supply a fresh output
directory that does not yet exist.

```sh
c++ -std=c++20 -O3 -Wall -Wextra -Wpedantic archetypal_dynamics/lattice_pilot.cpp -o /tmp/lattice-pilot
uv run python -m archetypal_dynamics.lattice_feasibility \
  --config experiments/independent-excitable-lattice/bispectrum-frozen.json \
  --simulator /tmp/lattice-pilot --out /tmp/lattice-feasibility-run
```
