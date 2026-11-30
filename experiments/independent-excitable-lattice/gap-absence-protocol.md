# Gap absence with 192-frame endpoints

Replay the paired development blocks from the [endpoint window pilot](endpoint-window-protocol.md)
at its 192-frame setting. Fix its support-specific shape ceilings and the
historical endpoint-presence floor and gap-absence ceiling. Keep the same
point clouds, early and late windows, all seven paths, three patterns, two
supports, and two renderers. The block remains the unit of replication.

Compare two estimators of power at the four historical fundamental modes.
The baseline averages 64 within-frame distinct-point power scores. The
alternative averages the real cross-products of the empirical complex Fourier
coefficients over all unordered frame pairs separated by at least eight
observations, summing across the four modes. It uses all 64 gap frames.
Under independent stationary draws, the expected cross-product is squared
population Fourier magnitude. The lag reduces contributions from nearby
dependent clouds. In the renewal mover renderer, whole-frame survival at
lag eight is approximately 0.024% under the historical retention parameter.
The partial renderer is evaluated empirically. Endpoint presence still uses
within-frame power. Both gap estimators use the same frozen absence ceiling.

Both designs measure low power during the original 64-observation scheduled
gap in stationary planted fields. The alternative measures coherent power
and can miss structure that changes position or phase within the window.
The persistent and half-amplitude controls have a fixed origin within each
trace. No claim about gaps on drifting or connected trajectories follows.

Use the pilot's 32 blocks per pattern and renderer and its development seed
28201801. Preserve per-block early power, late power, shape distance, and
both gap scores. Report exclusive shape-only and power-only misses, failures
of both component rules, and all joint-rule misses on positive blocks, with
presence and absence misses counted separately. Report each gate's accepts
for every path. Require at least 29 of 32 A0A matches and at most 3 of 32
A0B or A0C matches under endpoint identity alone in each cell. The joint rule
requires at least 29 A0A accepts and at most 3 for each other path in every
cell. Prefer the baseline if both qualify. A failed development comparison
stops without opening the holdout.

Freeze the qualifying design, input and code hashes, thresholds, and
development digest before generating a fresh synthetic holdout. Use seed
28201902 with the pilot's unused fresh field definitions. Use 32 blocks per
cell and the same endpoint and combined gates. Report both estimators on
the paired holdout as diagnostics and apply advancement only to the frozen
one. Leave the proposed mechanism comparison pending.
