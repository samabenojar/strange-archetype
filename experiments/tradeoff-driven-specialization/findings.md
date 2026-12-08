# Charging for broad production produced complementary specialization

At the prespecified 0.75 cost on mixed AB production, all 2,048 pairs in 1,024 fresh independent blocks settled into persistent AA/BB assignments. Matched specialization was 53.47% at zero cost and 49.27% when all actions carried a flat 0.25 cost. Partners crossed within blocks were complementary in 50.49% of pairs at the 0.75 cost.

| Primary contrast | Difference (pp) | Simultaneous 95% interval (pp) |
| --- | ---: | ---: |
| Individual specialization, versus no charge | +46.53 | [36.86, 56.20] |
| Individual specialization, versus flat charge | +50.73 | [41.06, 60.40] |
| Complementary pairing, versus crossed second partners | +49.51 | [39.84, 59.18] |

All lower bounds exceed the frozen +10-point margin. The share of broad bundles in the last 200 rounds fell from 46.48% under zero cost to 0.08% under the primary cost. Finished goods averaged 1.992 versus 1.996 out of two, respectively. Broad production can already achieve high throughput in this task; the principal effect was on how production was organized. The 0.25 selective charge produced 68.07% specialization and the 1.25 charge produced 100%, descriptively.

The payoff explicitly rewards matching total A and B supplies. Agents share action options and costs, and choose their own specialty. The result identifies a role-selection effect under this production task, with no direct test of other forms of generalism cost.

[Protocol](protocol.md) · [Development records](results/development.json) · [Confirmation records](results/confirmation.json)

Both stages reproduced byte for byte. From the worktree root with the locked environment, run `python -m archetypal_dynamics.tradeoff_driven_specialization development --out PATH` and then `python -m archetypal_dynamics.tradeoff_driven_specialization confirmation --development PATH --out NEW_PATH`.
