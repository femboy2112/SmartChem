# Chemical CUCC: formal transfer contracts

Status vocabulary: PROVED LOCAL = mathematical result within the stated assumptions; OBSERVED = executed scoped fixture; PROPOSED = unimplemented design; OPEN = missing proof/measurement. All results below are relative to the declared model, not universal chemistry.

## C-01 — Marked chemical carrier and reciprocal incidence (PROVED LOCAL / PROPOSED integration)

Let X be a declared state domain carrying graph, explicit bond order, isotopes, local/total charge, configuration, material inventory, phase/compartment, model and boundary contracts, and relevant marked history. Not every query must materialize all coordinates. Let R be the marked event relation (x,e,y), with e containing rule version, mapping, legality information and boundary/condition/source identifiers. Distinguish realized, proposed, model-simulated and counterfactual events.

For finite X and finite marks use counting-basis Hilbert spaces. A_e sends |x> to the sum of declared endpoint basis vectors (or zero if unavailable); if deterministic the sum has at most one term. The adjoint A_e* gives the reciprocal preimage relation, not a kinetic inverse or a new physical observation. Multiplicity/weights must be explicit. The joint CUCC record is the realized image of the paired marked reports, not their unrestricted Cartesian product or merely an endpoint match. Marks must be recovered or retained before a reverse lift inherits authority.

Countermodel: two different private precursors reach one endpoint; the unmarked transpose sums them, so A*A is not identity on the merged fiber. No quantum amplitudes, unitary reaction law, physical entanglement or thermodynamic reversibility follow from incidence algebra.

## C-02 — Future-safe compression (PROVED LOCAL, deterministic version)

For a finite deterministic partial machine X, actions a, required outputs O, exact costs c and candidate quotient pi, require for every pi(x)=pi(y):

1. O(x)=O(y), including every declared verdict-bearing/report/provenance coordinate;
2. action availability agrees;
3. available action cost agrees;
4. pi(T_a(x))=pi(T_a(y)).

Proof: length-zero traces agree by (1). Induct on the request word; if the next action is unavailable both traces stop identically by (2); else (3) gives equal step outputs and (4) makes the suffix induction applicable. Thus every finite legal word yields the same required trace. Finite partition refinement stabilizes, and a separating word disproves a proposed merge.

Nondeterministic/hypergraph extension (OPEN engineering / local sufficient law): require labelled successor *relations* to match under the quotient (including inventory, event labels, costs, arity and compatible joint witnesses). Bisimulation preserves modal feasibility of finite traces; exact route enumeration requires multiplicities, distinct marks, ordered witnesses and output reconstruction, not only bisimulation. Use full state keys until a tested reduction is certified. Unavailability, UNKNOWN, refusal and budget exhaustion are not interchangeable.

Design: retain versioned raw representation and finer MatchLayer; separate identity (intrinsic) from material/operational assertions (context). Fine-layer UNPERCEIVED refuses finer matching. Preserve legacy constitution identity by explicit V1 policy; V2 has separate digest domain, wire version and migrations. #168 needs raw parsing before quotient; #130 needs terminal/stock/demand agreement. Test atom reordering and true allowed resonance equivalence as positive controls, opposite configuration and isotopes and nonaromatic bond placement as negative controls, ambiguous missing fields as UNKNOWN. Test action menus, costs, source/version changes and bounded worker limits. The complete search receipt is part of required output if promised.

Donor: SUCC observational_succ/future_safe_quotient.py (exact finite deterministic partition refinement, not a chemistry implementation). The original synthetic probe here merges two presentation aliases, splits a configuration-sensitive request and rejects a forged certificate. OBSERVED on pinned donor; chemical integration UNVERIFIED.

## C-03 — Lawful history lift (PROVED LOCAL in finite declared transition system)

Given projection pi and candidate q_0,a_0,q_1,..., define compatible support S_0 = X_initial intersect pi^-1(q_0); S_(k+1) = T_(a_k)(S_k) intersect pi^-1(q_(k+1)). Here T maps a set to all its possible marked successors, retaining same source. By induction S_k is precisely the set of endpoints of matching private prefixes. Empty S_k refutes that candidate within the domain and bound; nonempty final support yields a witness through stored predecessor marks. An independently checked inductive overapproximation with empty terminal set is also a cut certificate.

Local compatibility is insufficient: A -> B1 and B2 -> C may each be valid with pi(B1)=pi(B2)=B and no legal shared history. The packet's synthetic control has support sizes [1,1,0]; adding the missing connecting edge yields a genuine witness; stale cut and path are refused. Donor: SUCC observational_succ/lawful_history_gluing.py.

For chemical DAGs, lift along hyperedges with all inputs jointly available (inventory multiplicities, phase, stock and byproducts preserved); independent per-branch existence is not joint realizability. A projected source label is not external authentication. Exhausted support budgets are UNRESOLVED, not impossibility. Avoid exponential whole-fiber expansion by cheap lawful necessary filters and sparse support; benchmark hostile cases. No proof of chemical feasibility follows from a formal lift.

## C-04 — Search reuse and ordinal routing (PROPOSED integrations)

The current event-search lexicographic triple (coproduct events remaining, atom count, lateral hops remaining) realizes a finite-rank well-founded order. An equivalent ordinal assignment is omega^2 c + omega n + l. Lexicographic decrease gives termination of every branch; finite enumeration/branching is additionally needed for finite search exhaustion. Do not claim chemical termination of actual reaction dynamics.

Provider contracts declare allowed rank changes, legality, cost and budget, and provide complete enumeration or explicit truncation. Build subproblem sharing initially on literal full-state key: target, stock/obligations and multiplicity, registry/content digest, remaining resources, relevant ancestors and cycle policy, identity mode, topology, conditions and version. Context-free enumeration and context-dependent proof search have different cache keys. The readiness/profile layer must retain existing search noninterference.

If N expansions collapse to M identical full obligations, expensive expansions can be bounded by M provided the cache is capacity-sufficient and each obligation is evaluated once. Neither this conditional count nor a benchmark predicts universal speedup: witness enumeration may be intrinsically exponential, keys can cost more than saved work, and strict bounded output order may matter. Share proof DAGs with multiplicity and route reconstruction, never silently drop complete candidates. For an explicitly top-k contract only, admissible lower bounds with tie handling can permit branch-and-bound; do not substitute top-k for exhaustive enumeration. Existing budget semantics and receipt counters must remain byte-compatible or explicitly versioned. Check cold/warm and cache-on/off equality. Hierarchical route capsules carry typed boundary requirements, marks, inventory balance, uncertainty and proof provenance; compose only when interfaces and dependency constraints agree. Exact doubling/composition of such blocks is an engineering hypothesis, not guaranteed logarithmic chemistry planning.

## C-05 — Local conservation residual and Green diagnostic (PROVED LOCAL)

For compartments with inventory n, stoichiometric operator N, oriented incidence B for intercompartment transfer, accumulated reaction extents xi, transfer j and external source q, form the discrete local residual

  delta = n1 - n0 - N xi - B j - q.

Each quantity uses a common species/unit/time/basis convention. The declared element-charge projection E must annihilate internal reactions and internal transfers globally. This global law alone cannot detect opposite errors in different cells.

For one scalar inventory coordinate, define L=BB^T and J=delta^T L^+ delta. If delta is in range(B), then J=min_{Bz=delta} ||z||^2. Proof: z*=B^T L^+ delta solves the constraint and is orthogonal to ker B; all other solutions are z*+z0 with z0 in ker B, giving a Pythagorean norm identity. Direct multiplication yields J=||z*||^2. For a connected unit-weight path graph opposite unit residuals d edges apart have J=d. The residuals sum to zero globally. For disconnected graphs separately check component totals/range; pseudoinverse projects away uncorrectable null components. Never declare such residuals harmless. Units/scaling or a declared positive edge metric must be explicit.

Controls: global imbalance, opposite local defects, disconnected components, wrong direction/unit, forged continuation, divergence-free cycle (undetectable by node divergence) and genuine zero residual. Cycle/edge history requires a separate witness and audit. J is diagnostic minimum flow-correction norm, not chemical free energy or proof of physical error model. Adapt timestep/mesh only under a valid solver-specific error and positivity/conservation law.

Donor analogy: SUCC carry_defect_energy.py and boundary-sensitive Green/cycle instruments. No arithmetic kernel is directly licensed as a chemical Hamiltonian.

## C-06 — Schur compression and operator splitting (PROVED LOCAL / OPEN application)

For a symmetric positive-definite finite block linear system [A B; B^T C][x;y]=[f;g], C is invertible and elimination gives (A-BC^-1 B^T)x=f-BC^-1g. The Schur complement is SPD (minimize the block quadratic in y); reconstruct y if required. Carry the source term, interface, condition number and error bound. Do not eliminate hidden state simply because an observation does not show it. General nonlinear, stiff/singular or nonsymmetric systems need separate legitimate solver analyses.

Reaction R and transport T generally do not commute. Existing synthetic grids recover Lie/Strang convergence under stated controls. General splitting with fast-equilibrium projection or discontinuous granular moves does not inherit second order without proof. Verify against independent assembled reference where appropriate, refine temporal and spatial scales separately, test noncommuting/commuting controls and conservation/positivity. Preserve operator order and boundary ledger.

Donors: SUCC observer_schur.py, precision_transport.py (arithmetic, not a numerical-solver theorem), source-sensitive operator gluing. Proposed sparse/Schur and adaptive mesh experiments only.

## C-07 — Probe-directed observer (PROPOSED)

Declare rivals M_i and predicted observations with tolerance/noise and task-relative equivalence; for exact finite predictions count unresolved unordered pairs within observation fibers. Choose a probe reducing unresolved pairs relative to acquisition cost; no truth probability is inferred. Distinguish observational rank from model validity. For continuous parameters use dimensionless or noise-whitened Jacobians and singular values, robustness across regimes, and out-of-fit holdout data; distinguish local identifiability from global.

Current sandbox identifiability study: local two-parameter rank deficiency for a scalar pH observer versus rank two for richer speciation observations. Correlated observables, shared source family, or repeated same-model runs are not independent evidence. Keep complete factorial cells, provenance/leave-one-source-family-out and source-aware coupling; don't infer independent likelihoods from two marginal reports.

A 2.0-alpha holdout needs independently measured boundary variables and replicates per existing acceptance rules. A tier-W interval overlap or PHREEQC agreement remains useful model evidence, not promotion. No laboratory instructions or unapproved experimental acquisition are required by this packet.

## Claim ledger

| Claim | State | Next decisive test |
|---|---|---|
| Finite deterministic quotient law | PROVED LOCAL | Independent exhaustive words / nondeterministic extension on finite route models |
| Quotient synthetic case | OBSERVED | SmartChem real identity and stock holdout, source-aware cache mutation |
| Finite lift/cut law | PROVED LOCAL | Hyperedge inventory-gluing fixture + independent exhaustive reference |
| Gluing synthetic case | OBSERVED | Actual projected route fixture with compatible/incompatible intermediate states |
| Safe search reuse improves performance | CONJECTURED | Frozen on/off corpus, same outputs/budgets, RSS and latency |
| Green minimum-correction theorem | PROVED LOCAL | Manufactured graph residual and cycle controls |
| Residual diagnostic improves physical solver efficiency | CONJECTURED | Error-controlled holdout with same tolerance/support |
| Physical 2.0-alpha | OPEN | Qualified independent measured holdout |
| Production promotion | NOT AUTHORIZED by this dossier | Separate explicit decision, CI and scientific qualification |

Source passport: SUCC Main XXXI pinned in README; direct donor names and two blob hashes in probe receipt. Relevant other modules are design leads, not independently executed. Do not import or redistribute upstream code absent explicit rights/authorization; prefer original adapter and implementation with attribution.
