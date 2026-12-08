# Yield advantages let directed specialists overtake generalists

The primary 95% specialist yield was selected in development and confirmed on 4,096 new independent groups. Generalists at 75% yield averaged **0.563 jobs per agent-round**. Specialists with directed exchange at 95% yield averaged **0.703**, a gain of **+0.141 [0.094,0.187]**.

At 90% yield, directed specialists averaged **0.634**, a gain of **+0.071 [0.025,0.118]**. This establishes a positive difference while leaving the prespecified practical margin of +0.03 unresolved at that adjacent yield. The intervals are simultaneous 95% bounds over the two frozen comparisons. The confirmation establishes sufficiency at 95% yield under directed exchange. The smallest sufficient yield remains open. Blind routing at the two specialist yields produced 0.398 and 0.438 jobs per agent-round, descriptively.

[Protocol](protocol.md) · [Development](results/development.json) · [Confirmation](results/confirmation.json)

Both stages reproduced byte for byte. Reproduce from the study root with the locked environment using `python -m archetypal_dynamics.specialization_productivity_crossover development --out PATH` followed by `python -m archetypal_dynamics.specialization_productivity_crossover confirmation --development PATH --out NEW_PATH`.
