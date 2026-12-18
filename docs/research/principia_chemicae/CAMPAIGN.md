# Campaign — engineering plan and acceptance matrix

Goal: strengthen the causal carrier, retain exactly the information a question needs, and reduce redundant work without sacrificing SmartChem's truth boundaries. Keep 1.x stable while separate experimental tracks work towards versioned adoption. No merge to main, tag, release, PyPI publish, or LibGibson merge under this research charter.

## Bootstrap / P0: reproduce before redesign

Read AGENTS.md where present, actual README/CURRENT/COMPATIBILITY, XXVI handoff and next-round record, issue state, exact current refs, CI and closed runtime registries. Record discrepancies against this dated audit. Establish branch/worktree, environment, dependencies, source import origins. Read SUCC docs/CUCC.md, Main XXXI frontier, donor source plus provenance/IMPORT_MANIFEST.json; inspect actual tests rather than copying abstractions from chat.

Run the synthetic donor fixture against the pinned source and record bytes/stdout; if newer donor main moved, use pinned checkout first, then an explicitly separate comparison. Do not vendor SUCC source or introduce a heavy required SUCC dependency. Replay a minimal SmartChem baseline; use scripts/run_suite.sh for batched pytest (no parallel full pytest jobs or destructive process killing). Preserve historical release artifacts.

Freeze a workload matrix from existing benign audited fixtures: small linear and convergent route, high symmetry, lateral/coproduct event, identity-sensitive/UNKNOWN cases, truncated search, hostile input and mutated wire, physical synthetic grid, cache cold/warm/off. Record output contract, request/digest, status, emitted and admitted candidates, route order and witnesses, logical work, elapsed time, peak RSS, Python/deps, machine and input hashes. Separate search from verification. No invented timings or missing tests described as pass.

## P1: secure the existing 1.x frontier

- Carry XXVI REACH forward before reopening the v1.6.1 decision. Compare released and current classifier behavior on the existing benign targeted corpus via the public bounded frontier. Record live reachability, bounded absence, or unresolved/truncation separately. Never tag/release here.
- Adversarial coverage of current weakest recognizer re-derivations, including mixed negative, positive and null controls. A single false VOUCH is a defect in scope; finite zero failures do not prove all chemistry.
- Salvage only qualified infrastructure from deferred 1.7 branch; do not merge it wholesale. Respect frozen verifier and exact wire contracts. Independent classification and generator witnesses must not share a common blind spot.

Acceptance: RED/GREEN defect traces where observed, unchanged compatibility goldens for semantic-preserving changes, no new positive chemical claims without witness/qualification, release decision still held pending maintainer.

## P2: versioned chemical carrier / future-safe policy (#130/#168/#105)

Construct raw-marked parse carrier before normalization. Declare independent electronic/configuration/isotope/material/operation dimensions, absence vs unknown vs contradictory values, and schema/digest domain separation. Define an opt-in IdentityPolicy V2 under research, with explicit downgrade loss and V1 unchanged. Make terminal, stock, demand and intermediate keys use one policy authority. Represent per-atom charge and rule transport without changing released carrier silently.

Implement an original small finite observational congruence instrument or adapter; verify against SUCC's pinned donor externally. Generate shortest separating requests and independent exhaustive finite controls. Test relabeling, genuine resonance, enantiomer/isotope distinctions, COT bond-shift fixtures, unmarked configuration, context/cost mutations and budgets. No chemical classification by coarse digest match.

Acceptance: every legacy fixture remains unchanged in V1; V2 rejects known aliases when relevant and refuses insufficient resolution; migration receipts pin schema/algebra/context; zero common-mode checker successes on mutation controls. Explicit nondeterministic/hyperedge contract, not just deterministic Moore/Mealy minimization.

## P3: source-preserving route gluing and efficient search

First use a synthetic finite hypergraph with inventory and distinct intermediate presentations; compare a reference exhaustive enumerator to a source-preserving lift/cut checker. Ensure projected pairwise compatible but globally unrealizable route is rejected, genuine lift accepted, mismatched source/version and forged cut refused. Extend to narrow actual route fixtures only after this.

Introduce literal full-key memoization and shared subproblem/witness DAGs before attempting any quotient optimization. Keep prior termination/ancestor/stock, event-type and registry policy. Introduce certified equivalence only after independent finite law and holdout, and preserve route counts, marks, ordering, receipts and work limits. Bound memory and allow checkpoint/refusal. Keep capability projection noninterference. Do not drop alternative witnesses when exhaustive contract requests them.

Acceptance: reference/optimized byte identity where contract frozen, same semantic result and receipt law for explicitly versioned modes, no changed behavior on cache warm vs cold or off/on, no phantom self-supplying DAG, deterministic repeatability, measured expansion/latency/RSS deltas across held-out workload and hostile regime. No speedup mandate if overhead exceeds benefit: publish negative result.

## P4: source-bound physical solver, residual geometry and validation

Start research-only manufactured examples against known solution. Derive local species/element/charge balance with actual oriented interface flows and sources, graph Green diagnostic and independent check, nullspace/component-range and cycle controls. Retain all residual terms and units. Introduce conservative adaptive timestep/mesh only with valid error certificate and matched output tolerance. Compare sparse and dense/independent references; Schur eliminate only a mathematically admitted block, recover required hidden observations and source terms.

Resolve a qualified independent measured-data holdout with controlled or measured pCO2 and replicates following existing preregistration discipline; use sourced data if available, never claim absent measurement. If not accessible, label ACCESS GAP and keep gate NOT MET. Reproduce published source-convention math and model-model comparisons separately. No new practical lab procedure is part of this software task.

Acceptance: conservation, positivity, initial/boundary replay, model/source domain, common-basis residual, reference discrepancy, convergence, and independent measurement all separately labeled. Mutated ledger/units/orientation/source/cycle tested. Omit claims of physical Hamiltonian or unbounded general validity.

## P5: multiscale spatial research and eventual explorer

Retain exact grain ledger, typed interface and phase constraints; prove conservation across coupled updates; discriminate noncommuting operator regimes and synthetic vs calibrated physics. Apply compression only where observable/error contract survives. Preserve independent measured validation as distinct. 3.0 must actually pass its existing acceptance gates before a post-3.0 LibGibson explorer becomes a deliverable. Headless typed frame, read-only observer, no new route authority from graphics; coordinate wire issue separately without modifying LibGibson main.

## Ordered campaign checkpoints and deliverables

P0/P1 -> P2 -> P3 -> P4 -> P5. P4 manufactured math can start independently in research while carrier work progresses; no integrated promotion past an unresolved prerequisite. The starting campaign should prioritize P0 through P3; complete substantive work within available compute, and leave reproducible handoffs when blocked. Do not promise unattended future work.

Each packet: pinned base SHA, problem/domain/quantifiers, claim ledger (PROVED LOCAL, OBSERVED, REFUTED, OPEN etc.), source/provenance independence, actual code/tests, preregistered discriminating controls, commands/raw output and failure receipts, performance/compatibility comparison and next verdict-changing test. Independent implementation/holdout required for substantive status promotion; no authority by agent name. Keep docs and tests in the owning tree and commits small/coherent.

Baseline decision: minimal useful solution = reproducible identity-loss and history-lift fixtures on a research branch plus safe literal-key sharing benchmark, or a counterexample explaining why these cannot yet transfer. No new chemical class, release, 2.0-alpha attainment, or universal model claim is required.

Review and draft PR against main with precise statuses, changed files, gate results, remaining blockers and no merges. Keep existing user v1.6.1 HOLD. Preserve compatibility and source artifacts. User decides promotion.
