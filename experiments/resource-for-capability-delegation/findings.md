# Requesters learned to spend on capabilities they lacked

In 2,048 fresh requester histories, paid delegation completed **37.40% of foreign tasks**, versus **18.80%** if the same purchases were routed to random providers and zero for self-only. The gain above blind routing was **18.60 percentage points [12.06,25.15]**. The self-only contrast was **37.40 points [34.13,40.68]**. Both simultaneous 95% bounds cleared the frozen 10-point margin.

Requests cost an average **0.250 tokens per round** and yielded **0.637 units of net reward per round** at the declared token penalty. The capability was exercised by the selected provider. The requester retained its original skill. The test establishes learned allocation of a limited budget in this fixed-provider setting. Provider capability, pricing, and execution rules were given exogenously.

[Protocol](protocol.md) · [Development](results/development.json) · [Confirmation](results/confirmation.json)

Both stages reproduced byte for byte. Reproduce from the study root with the locked environment using `python -m archetypal_dynamics.resource_for_capability_delegation development --out PATH` followed by `python -m archetypal_dynamics.resource_for_capability_delegation confirmation --development PATH --out NEW_PATH`.
