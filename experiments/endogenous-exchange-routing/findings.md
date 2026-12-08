# Specialists learned whom to send to

Across 2,048 fresh groups, frozen learned routing completed **0.783 jobs per transfer**, versus **0.503** under random routing at equal transfer volume. The difference was **+0.280** with a 95% bounded interval of **[0.220, 0.340]**, clearing the frozen 0.05 margin. Late production was 0.441 jobs per agent-round under learned routing versus 0.283 under random routing.

The immediate-job greedy benchmark averaged 0.775 jobs per transfer. That benchmark provides context; it does not optimize across the sequence of transfers. Agents learned from observed neighbor success after their own offers. The experiment supports endogenous choice between fixed neighboring partners. Production roles and the requirement to offer a surplus unit were imposed, and transfer to new partners was not tested.

[Protocol](protocol.md) · [Development](results/development.json) · [Confirmation](results/confirmation.json)

Both stages reproduced byte for byte. Reproduce from the study root with the locked environment using `python -m archetypal_dynamics.endogenous_exchange_routing development --out PATH` followed by `python -m archetypal_dynamics.endogenous_exchange_routing confirmation --development PATH --out NEW_PATH`.
