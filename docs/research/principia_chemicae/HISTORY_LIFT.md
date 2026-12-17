# Source-preserving reaction histories

**Scope** · the optional finite-horizon SmartChem research model. The source tables declare which modeled events are available. Physical feasibility, selectivity, empirical realization and the 2.0-alpha evidence gate remain independent obligations.

## Marked reciprocal incidence

Let $D$ be the finite set of material coordinates. Each coordinate records the selected molecular identity, phase and compartment. A stock vector $x\in\mathbb N^D$ counts material tokens, with all declared coefficients integral in one inventory convention. A marked hyperedge $m$ carries a source-local identifier, action, rule version, step provenance, realization class, reactant vector $r_m$ and product vector $p_m$. Conditions and model boundary are fixed by the source declaration. Thus, for a fixed mark, the transition and its reciprocal are

$$
T_m(x)=x-r_m+p_m\quad\text{when }x\ge r_m,
\qquad T_m^{\dagger}(y)=y-p_m+r_m\quad\text{when }y\ge p_m.
$$

**Proved.** If $x\ge r_m$, then $y=x-r_m+p_m\ge p_m$. Substitution into the reciprocal returns $x$. The same substitution in reverse proves the converse. The statement uses the pre-event stock for every input simultaneously, even when an event returns its input as a coproduct or catalyst token. It also retains unaffected stock. A unit spent on one branch can serve another branch only after a declared event produces another corresponding unit. The marks for two events with the same start and end remain distinct.

On the counting basis of inventories, define $A_m|x\rangle=|T_m(x)\rangle$ when the event is available and zero otherwise. Each $A_m$ is a partial permutation, so $A_m^*|y\rangle$ is the reciprocal above on its range. For a declared action $a$, $A_a=\sum_{m:\operatorname{action}(m)=a}A_m$ has matrix entry $\langle y|A_a|x\rangle$ equal to the number of admitted marks joining $x$ to $y$. The marked CUCC record pairs $(x,m,y)$ with $(y,m,x)$ under the same source and rule. For a record of realized events the source must authenticate that realization. A modeled mark certifies this incidence relation only. The adjoint describes preimages in that relation. It supplies no kinetics or thermodynamic reversibility. [SUCC canonical CUCC.](https://github.com/femboy2112/SUCC/blob/58fc90ef24ef75d0dd070b023979db06a1524b5d/docs/CUCC.md)

`SourceRelation` commits its initial inventories, event table, boundary declaration and version using SmartChem's canonical digest. The request digest additionally binds the material-to-report projection, exact ordered reports and actions, and the admissible realization classes. `verify_history` compares the source table with a caller-supplied trusted digest. Source strings and digests obtained from the same untrusted packet provide integrity labels without independent authentication. The bounded probe is intentionally local and pins its generated source relation for replay. `modeled_step_event` builds an event from a conserving `ExperimentStep` that passes the production reaction-type oracle. Its material assignment is a caller declaration committed by the event record.

## Exact finite history lift and inductive cut

The projection $\pi$ sums token counts within observer classes. Let $q_0,a_0,q_1,\ldots,a_{k-1},q_k$ denote a request. For fixed admitted kinds and a single pinned source, define

$$
S_0=I\cap\pi^{-1}(q_0),\qquad
S_{i+1}=\{T_m(x):x\in S_i,\ m\text{ admitted for }a_i,\ x\ge r_m,\ \pi(T_m(x))=q_{i+1}\}.
$$

**Proved.** $S_i$ is exactly the set of stocks at the ends of lawful matching prefixes of length $i$. For $i=0$ this is the initial-stock requirement. The recurrence takes one legal marked extension of each reachable private stock and checks the next report. Conversely, every legal longer matching prefix has a reachable shorter prefix and ends with one of those marked extensions. A stored predecessor stock and mark for every retained support member suffice to recover a witness by walking those links backward from a final stock. Membership of a stock in $S_i$ and a claimed predecessor mark are distinct assertions. The checker confirms each ordered mark and the associated pre-event and post-event inventory balances independently.

For impossibility, an inductive cover $C_i$ with $S_0\subseteq C_0$ and all matching outgoing images contained in $C_{i+1}$ satisfies $S_i\subseteq C_i$ by the same induction. If $C_j=\varnothing$ at any requested index $j$, the full requested history is impossible in that declared relation. The verifier reconstructs image vectors using direct integer balance, independently of the lifter's multiset exchange, and checks closure. Exact producer supports are one way to obtain this certificate. The checker also accepts larger closed covers ending empty. Work or retention exhaustion yields `UNRESOLVED` without either certificate. [SUCC lawful history gluing.](https://github.com/femboy2112/SUCC/blob/58fc90ef24ef75d0dd070b023979db06a1524b5d/observational_succ/lawful_history_gluing.py)

The implementation answers an existential query. It can merge repeated occurrences of the same private inventory at one request index because future event availability is defined completely by that inventory and the fixed source context. It retains the selected marked order in the path. To preserve all routes or path counts, the predecessor representation must retain every distinct inventory-and-mark predecessor, including distinct parallel marks. If legality depends on a catalyst state, an earlier event or a source change, that coordinate must be part of the private state before this support recurrence can justify forgetting a history prefix. The present whole-stock relation deliberately does not infer such hidden transitions.

## Executed controls

The SmartChem fixture uses the marked constitution policy for all material identities and creates three conserving steps that the production oracle recognizes. The two hydrogenation reactants cyclohexene and methylcyclopentene both report `C6H10`. The first modeled event produces the cyclohexene constitution. The projected splice incorrectly continues the methylcyclopentene incidence to methylcyclopentane. Each edge separately admits a private witness from the declared initial stock alternatives. Composing them requires the same private stock at the shared interface and fails. The genuine second event continues from cyclohexene to cyclohexane. The virtual model leaves physical phases and conditions unknown.

| Query | Verdict | Checked witness | Lifter work |
|---|---|---|---:|
| First edge alone | LIFTED | `join` | 3 |
| Alias edge alone | LIFTED | `reduce-five` | 4 |
| Genuine history | LIFTED | `join`, `reduce-six` | 5 |
| Projected splice | IMPOSSIBLE | Cut supports `(1, 1, 0)` | 5 |

An independent reference enumerates ordered mark words and removes individual tokens in all 292 requested words of lengths zero through two of a second finite model. It checks both positive and empty supports under two event actions and four possible reports. Mutation controls change a private inventory, mark, provenance, source name and version, boundary, rule version, observation map and cut closure. Synthetic cases exercise repeated reactants, compartment mismatch, parallel marks, retained coproducts, declared boundary sources, event realization class and budget refusal.

The generator counts initial-stock inspections and attempted hyperedge applications after source and query preparation. The retention budget counts stored private inventories across all layers. Each stored inventory has at most $|D|$ entries, and the event index is linear in the declared source table. The verifier also accounts for supplied certificate inventory checks. Static source-table construction, identity parsing, request binding and certificate construction costs are outside the logical exploration ledger. This instrument accepts typed in-process source objects. A serialized untrusted ingress would need its own bounded decoder.

```sh
python -m experiments.principia_history
PY="$PWD/.venv/bin/python" scripts/run_suite.sh tests/test_principia_history.py
```

The next obligation is to carry rule-specific atom mappings and changing process context into the inventory relation, then rerun the quotient test with observations that depend on those coordinates. The frozen 1.x release verifier and public compiler use their existing independent contracts.
