# Directed exchange made specialists functionally interdependent

In 1,024 fresh independent blocks, directed specialist groups completed **0.429 jobs per agent-round**. The same number and type of transfers routed blindly produced **0.279**. Specialists with blocked exchange could produce only their own resource type and completed zero jobs. All prespecified criteria passed.

| Primary contrast | Estimate | Simultaneous 95% interval |
| --- | ---: | ---: |
| Directed minus blocked, jobs per agent-round | +0.4294 | [0.3810, 0.4777] |
| Directed minus blind routing, jobs per agent-round | +0.1508 | [0.0541, 0.2475] |
| Intact minus silenced, jobs per group-round among other agents | +0.5412 | [0.4445, 0.6379] |

The last contrast excludes the silenced supplier's own jobs. The rest of the group was therefore measurably affected by the missing contribution. Specialists moved about 3.76 units per group-round. Generalists completed **0.563 jobs per agent-round** with the same number of production opportunities and draws. Their resource portfolios supplied both job inputs directly. The experiment establishes functional interdependence under local routing, while generalism was more productive under these equal-yield conditions.

The model fixes production roles and the exchange policy. It measures the consequences of local deficit-directed routing and leaves the emergence of that policy open. Production, intervention assignment and routing draws use distinct draws from one generator per independent block. The block-level pairing and independent stage roots are preserved, although the top-level plan proposed separate purpose tags for these draw types.

[Protocol](protocol.md) · [Development records](results/development.json) · [Confirmation records](results/confirmation.json)

Both stages reproduced byte for byte. From the worktree root with the locked environment, run `python -m archetypal_dynamics.exchange_driven_interdependence development --out PATH` and then `python -m archetypal_dynamics.exchange_driven_interdependence confirmation --development PATH --out NEW_PATH`.
