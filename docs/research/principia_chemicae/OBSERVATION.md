# What can the chemical observer forget?

## Counted branching quotient (PROVED LOCAL)

Fix a finite source, a complete state domain $X$, an ordered list of joint outcome rows for each
state and request, and a task observation $O$. A row at $x$ records a request $a$, an externally
observable effect $e$, an exact nonnegative work cost $c$, and the complete successor $y$.
Each witness occupies one row. The inventory adapter computes rows by subtracting the *entire*
input multiset and then adding the *entire* output multiset, including coproducts. Its effects keep
the event mark, rule fingerprint, provenance and event kind. The aperture stamp binds the positive
selection of event kinds, the projection, the source and the cutoff.

For a partition $P$, define the count

$$
H_P(x)[a,e,c,i,D] =
\#\{\text{rows at }x \text{ with these coordinates and successor in }D\}.
$$

Here $D$ is a block of $P$. The ordered task reads $i$ as the row position for request $a$.
A task that permits row permutations takes $i=0$ for every row. Empty vectors represent a request
without an outcome in the declared model. Unknown observations and a closed aperture have their
own reports. Refusal due to a materialization or refinement budget leaves the verdict unresolved.

Start with the fibers $P_0$ of $O$. Refine $P_j$ by equality of $H_{P_j}$ within each current
block. Each strict refinement increases the number of blocks. The fixed point $P_*$ therefore
exists after at most $|X|-|P_0|$ strict refinements.

**Soundness.** For $x,x'$ in the same fixed-point block, the equality of counts gives a bijection
between the outcome rows with each signature. In the ordered task, matching equal positions gives
the exact outcome order for that request. Corresponding successors lie in the same block.
Induct on continuation depth. At depth zero the observations agree. At the next depth, pair the
rows and apply the induction at their successors. Their labelled branching report trees agree,
with their exact costs and multiplicities. An explicit witness can be reconstructed by reapplying
the paired row to the original representative. A report-level quotient that omits source marks
has no authority to return literal source witnesses from the quotient alone.

**Coarseness.** Let $Q$ be any partition preserving immediate observations and all its own row
counts. It refines $P_0$. If it refines $P_j$, sums of its counts over the constituent $Q$-blocks
give the counts to each $P_j$-block. Thus $Q$ also refines $P_{j+1}$. It refines $P_*$ by induction.
The independent certificate checker compares complete block-level response vectors. It certifies
any stable partition under the pinned source and model, including safe finer partitions.

**Shortest obstruction.** If two states first split at depth $d>0$, a request, effect, cost and
count to one preceding block separates them. That block denotes an observation test of depth
$d-1$, constructed by the preceding refinements. Every test of smaller nesting depth agrees by
construction. At depth zero the witness is the two immediate observations. This is a branching
test. Two machines can have identical counts for all request words while one hidden successor
offers both $b$ and $c$ and a second offers neither, and the other machine offers $b$ and $c$
on separate successors. The regression includes both versions and a depth-two separator.

The same law rules out an independent-leg quotient of hyperedges. Two units of one material can
meet a joint demand of two, while a mixture of two individually aliased materials can fail that
demand. The instrument compares complete inventory states. To extend this particular result to
composable library rules under arbitrary stock, enumerate the admitted joint contexts or prove
congruence under each context constructor. A bounded aperture only proves statements for its
declared rows, source, task and horizon.

The finite reference test exhausts all block assignments on four states across order, work-cost and
multiplicity mutations. The SmartChem control projects two distinct $C_6H_{10}$ structures to the
same report. The recognized hydrogenation request separates their ordered witness rows at depth
one. Both controls are OBSERVED. Production quotient reuse requires a complete key and an
independent output-and-work comparison on the actual compiler.

## Ordered witness capsules (PROVED LOCAL and OBSERVED)

A witness node holds the exact inventory, source event mark, and reference to an earlier node.
A terminal holds its exact final inventory. Pack from the end of each lifted history and intern
only identical triples within the same pinned source. By induction on suffix length, equal
triples expand to equal inventories and marks. The ordered root list retains duplicate routes.
Unpacking follows the strictly decreasing indices, checks the requested length and independently
replays each expanded route against its original request. A stale source, altered inventory, mark,
cycle or root order is rejected by structural or replay checks. The position limit bounds expanded
output, which can be much larger than the shared representation.

The audited route control stores 5 nodes for 8 expanded positions. A second fixture stores 4 nodes
for 9 positions because two distinct prefixes share a suffix and one route repeats. These are
materialization counts. Data-dependent latency and memory for production reuse remain open.

## A bounded active observer (PROVED LOCAL)

Let $S$ be the surviving finite set of rivals for one fixed snapshot, each with a task verdict
$t(s)$. A probe $p$ has a declared cost $c_p>0$ and a nonempty set $A_p(s)$ of allowed outcomes
under each rival. A missing prediction admits the whole declared outcome domain. A witnessed absence
can be a specific outcome. These are different inputs to the partition.

After reading outcome $o$, replace $S$ with $S_{p,o}=\{s\in S:o\in A_p(s)\}$. Allied probes must
be jointly admissible on the same snapshot. The model permits any sequence of outcomes consistent
with one rival's per-probe outcome sets. If a calibration predicts cross-probe constraints, put the
relevant shared latent state in the rival or supply a richer relation. A caller-controlled reading
pin binds the reading, probe and source family. External evidence acquisition and trust in that pin
remain caller obligations. One named probe refers to one outcome on that snapshot. Identical
duplicates are idempotent and conflicting readings on the same probe are refused. A repeat
acquisition can have its own name and calibrated outcome support. The method uses no probability
updates.

For homogeneous task sets $V(S)=0$. Otherwise
$$
V(S)=\min_{p\text{ shrinking on every possible result}}
\left(c_p + \max_{o:S_{p,o}\ne\varnothing} V(S_{p,o})\right).
$$
In a guaranteed minimax plan, a first probe with a possible outcome that leaves $S$ intact can
be bypassed by choosing the continuation for that outcome. This reduces cost because the probe is
positively priced and the modeled future capability depends on $S$. Every retained branch strictly
shrinks $S$. Evaluation in increasing cardinality therefore gives the exact minimum worst-case
cost and its adaptive policy, conditional on the declared probe access and outcome sets.

For any two rivals with different task verdicts and a shared outcome for each available probe, an
adversary can retain both regardless of order. Conversely, if every cross-task pair has a probe with
disjoint outcomes, performing every probe separates every cross-task pair. This proves the completeness
of the returned pair obstructions for the declared outcome model. A capped optimization returns a
typed budget failure instead of a verdict or a cost bound. The checked reference exhausts probe
orders on an independent three-rival fixture.

The actual marked-SMILES control picks the configuration probe at cost 2 over a cheaper constitution
probe. Admitting an unmarked rival produces two explicit unresolved pairs. Each needs configuration
authority for that rival to settle the outstanding terminal-supply question. These costs are modeled
acquisition units for computational probes.

Local sensitivity and global identification ask different questions. The scalar response
(f(	heta)=	heta^2) has nonzero derivative at both $1$ and $-1$, yet gives the same observation
at those points. A sign-sensitive measurement would separate them. The existing aqueous sensitivity
study estimates a local Jacobian at selected operating points, so it cannot certify that a real
parameter pair has a unique preimage across a global parameter domain.

Replay from the repository root with `python -m experiments.principia_observer` and
`scripts/run_suite.sh tests/test_principia_observation.py tests/test_principia_history_capsule.py`.
Source transfer and scope are given in the [SUCC canonical CUCC contract](https://github.com/femboy2112/SUCC/blob/58fc90ef24ef75d0dd070b023979db06a1524b5d/docs/CUCC.md) and the [history contract](CONTRACTS.md#c-03--lawful-history-lift-proved-local-in-finite-declared-transition-system).
