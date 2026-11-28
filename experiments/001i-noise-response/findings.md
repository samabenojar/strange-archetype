# Milestone 1I findings

**The original-circle gap replicated; the matched-circle comparison was inconclusive.** The frozen 128-block trial ran for 1,024 transitions with fresh shared innovations. No threshold, coefficient-selection rule, or prior result was changed. See the [full report](results/report.md), [frozen protocol](protocol.md), and [manifest](results/manifest.json).

| Window | Control | Candidate minus control signed alignment (adjusted interval) | Frozen decision |
|---|---|---|---|
| 65–128 | Original circle | −.0082 [−.0403, +.0243] | Equivalent |
| 65–128 | Matched circle | +.0127 [−.0155, +.0392] | Inconclusive: validity |
| 769–1,024 | Original circle | −.3652 [−.4353, −.2947] | Candidate lower |
| 769–1,024 | Matched circle | +.0670 [+.0073, +.1289] | Inconclusive: validity |

The fitted circle passed held-out angular and radial input-response gates (4.20% and 3.62% relative error), but its unforced amplitude-to-phase coupling (twist) error was **25.91% versus the 15% limit**. The natural-run clamp gate also failed: 4/64 runs exceeded .50%, with a maximum of 25/4,096 transitions (.6104%). All natural-run clamp events were from offset clipping, not the radius floor. Both circles met RMS and amplitude-band support requirements, all primary-window phase observations were eligible, and all kick, precision and challenge-clamp checks passed. The original contrast was not invalidated by either fitted-circle failure.

Late signed alignment was .396 for the candidate, .762 for the original circle, and .329 for the fitted circle. Unsigned circular separation was .0493, .0588 and .0537, respectively; principal-angle reversal fractions were 2.04%, .51% and 2.07%. Lower signed alignment does not imply faster synchronization. The smaller fitted-circle contrast is descriptive: the failed gates prevent concluding the gap closed or persisted after a valid match. No claim about the necessity of the original feedback mechanism follows.

**Verification:** Four targeted tests passed. A fresh-directory CLI replay reproduced nine artifacts and the manifest byte-for-byte, including 116 saved arrays bit-for-bit. This is computational reproduction with the frozen seed, not a new scientific replicate.
