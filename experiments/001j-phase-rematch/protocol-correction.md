# 001J protocol correction

Non-scientific correction made before any confirmation trajectories: Australian English spelling only (`artefacts`, `standardised`, `normalised`/`Normalise`, `synchronisation`, `behaviour`). Reversing these substitutions reproduced the original protocol byte for byte. The confirmation JSON, numerical settings, thresholds, seeds, decision rules and calibration archive are unchanged. In new reporting, the candidate natural RMS error is displayed as `0.00% (reference)`; the archived numerical value was already zero.

| SHA-256 | Value |
|---|---|
| `protocol.md` before correction | `65fa6f8382792afb3512f42fbefdfa00083ddfdb5986c4160d6ec1d7a021512a` |
| `protocol.md` after correction | `66a02d6e467a370dacf4002c68f9ddcde2aadbe0641b1ff20630d6d9b43b7061` |
| `confirmation.json` (unchanged) | `4c8cb6a5aec595f031afcfcd8a96f92bde66ecb6855fb020cad17413e90afbc4` |

No existing manifest pinned the earlier confirmation protocol. The confirmation archive records the corrected protocol hash. The calibration manifest pins a separate calibration protocol and was not changed.
