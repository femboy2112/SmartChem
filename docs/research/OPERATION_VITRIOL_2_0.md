# OPERATION VITRIOL — SmartChem 2.0 execution charter

**Date:** 2026-12-17  
**Status:** proposed maintainer-requested delivery plan; not a release qualification, not a claim of implemented capability.  
**North star:** a reality-respecting, locally usable virtual chemistry laboratory and general, evidence-bound chemical compiler/decompiler.  

## 0. Source coordinates and scope

| Source | Frozen coordinate |
|---|---|
| SmartChem main at charter preparation | `b4209dd4e2e71fa907e9037be2da56263d3ff11c` |
| v1.6.0 release | `ac8bdde03893da8522efba04929da3fe29aa62a1` |
| Principia Chemicae dossier | PR [#183](https://github.com/femboy2112/SmartChem/pull/183), `68d35dc0f7a13a70a46516d94a8260123aa41f17` |
| Principia execution | PR [#184](https://github.com/femboy2112/SmartChem/pull/184), `a3cdb09b9f83c7cf1529879c00e2a466428a2030` |
| SUCC donor (read only) | `58fc90ef24ef75d0dd070b023979db06a1524b5d`, as pinned by Principia |

Read the current `CURRENT.md`, `ROADMAP.md`, `COMPATIBILITY.md`, `docs/ARCHITECTURE.md`, the XXV/XXVI handoffs and preregistration, and the [Principia execution ledger](https://github.com/femboy2112/SmartChem/blob/a3cdb09b9f83c7cf1529879c00e2a466428a2030/docs/research/principia_chemicae/EXECUTION.md) and its linked receipts. Re-fetch all refs before work. This document is not authority to bypass branch protections, release approvals or existing scientific gates. Once the maintainer adopts the charter, update the roadmap coherently; never rewrite historical claims as if newly defined goals were previously attained.

### Product decision

Bring a genuinely usable nonspatial/compartmental virtual laboratory into 2.0. Retain fully spatial, interactive multiphase chemistry and LibGibson rendering as 3.0 research; neither is on the 2.0 critical path. This is a proposed scope change relative to earlier roadmap sequencing, not a relaxation of any empirical gate.

The user should be able to describe, explore, decompose, recompose, simulate, fork and compare ordinary chemical systems entirely on a computer, without buying laboratory equipment or conducting physical experiments. General representability and extensible model selection are goals; universal prediction, mechanism inference, synthesis feasibility and safety certification are not. Arbitrarily complex or unsupported systems must be representable where possible, with explicit unsupported-model/identity/evidence boundaries. No silent invented chemistry.

Keep the workbench purely computational; never control physical hardware or convert simulated outputs into practical authorization. Support ordinary benign chemistry and non-operational scientific understanding of hazardous phenomena, with enforceable restrictions against actionable harmful synthesis or optimization in query, provider, CLI, notebook, UI and export paths. Treat user-provided models/data as untrusted and never grant authority by registration alone.

## 1. Scientific constitution

The existing OutputContract and compatibility promises remain load-bearing:

1. Freeze support, identity resolution, output membership/order, numeric precision, diagnostics, claimed uncertainty, artifacts and evidence before choosing an optimized execution. A cheaper solver is acceptable only under the same requested contract; a changed contract requires explicit approval.
2. Separate exact accounting, structural recognition, source provenance, model applicability, numerical accuracy, parameter uncertainty, empirical validation, process capability and bounded completeness. No aggregate truth/confidence score; no VOUCH merely because an event conserves atoms or matches a pattern. FORMAL_CANDIDATE is not a procedure.
3. Represent ABSENT, UNKNOWN, DECLARED and CONTRADICTORY separately. Refuse invalid/unsupported input and resource-exhausted verification; INCOMPLETE is never IMPOSSIBLE.
4. Exact discrete claims require exact proof/checks. Float values require declared units and scale-aware tolerances, diagnostics and justified error bounds or explicitly labelled estimates. Do not invent significant digits or assign an arbitrary epsilon after seeing a result.
5. A reference solver agreeing with a model establishes model-relative numerical corroboration, not empirical validation. Calibration, test, holdout and source families are distinct. Do not launder weak, synthetic or contaminated evidence into a qualifying measurement.
6. Producers generate candidates, independently derived verification confers stated authority. GUI/LLM/database/backends are not oracle authorities. Preserve content-addressed raw inputs/results, provenance and independent verification receipts, and fail closed on version skew/tampering.
7. Use bounded deterministic work accounting, cancellation and resumable checkpoints. Resource modes change scheduling, not scientific precision. Avoid unlimited CPU/RAM, especially on CPU-only, swap-constrained hardware.

Claim ledger: DISCLOSED/PROVED LOCAL (bounded proof or decisive measurement); CORROBORATED (independent routes and provenance checks); OBSERVED; CONJECTURED; UNVERIFIED; DARK (with named next discriminator); REFUTED. Keep implementation verification, model-versus-model, measured qualification, and known limitations in separate lanes; same-model reviews are not independent empirical evidence. Every new claim has scope, assumptions, exact pin, runnable probe, positive/negative/null/mutation controls, receipt and next discriminator where relevant.

## 2. Architecture

One canonical chemical intermediate representation, not separate chemistry implementations in the compiler, simulation and GUI. Extend existing ChemicalCompilationIR and Physical IR through reviewed versioned bridges instead of broad rewrites:

```
human experiment / identity / output contract
  -> canonical marked chemical IR and material/event algebra
  -> exact decompile/recompile + authenticated histories
  -> versioned experiment IR + model/solver admission
  -> bounded execution and model-specific numerical diagnostics
  -> independent re-derivation / receipt / refusal
  -> notebook, CLI, API, local UI (projections of verified output)
```

### 2.1 Marked carrier and formal route algebra

Distinguish elemental composition, molecular graph, bond localization, local/total charge, isotopes, declared/unknown stereo, electronic state, material phase, mixture and purity, lot/source, and material accessibility. Constitution is not composition, molecule is not material, material is not experiment. Preserve V1 via an explicit loss receipt; never silently change a 1.x digest or existing verdict word. V2 reaction maps, not just terminal identity, must retain each declared mark through lawful event transformations or explicitly fail to resolve it. Scope stereo/aromatic/charged recognition honestly; independent controls must include omitted marks and joint configuration collisions (#130/#168/#105).

Use event input/production multisets and atom maps. On marked inventory basis, S_e|x> = |x-r_e+p_e> for x >= r_e; reciprocal F_e|y> = |y-p_e+r_e> on its domain. These partial inverse incidence maps are not physical reversibility. A formal decompile/recompile round trip preserves the demanded marked output when the history is admitted; it neither establishes physical yield nor grants bench readiness. Complete histories must jointly lift; compatible isolated reports do not guarantee their splice lifts.

Carry source-bound history cuts and proof capsules. For ordered inventory interfaces (r,d), compose
```
(r_A,d_A) then (r_B,d_B) = (max(r_A, r_B-d_A), d_A+d_B)
```
coordinatewise. This is the exact minimum-input/net-displacement summary in the declared inventory model; other obligations need independent sufficient summaries. Identical d does not establish identical history or r. Counted branching quotients preserve declared task-relevant futures, costs, ordering and multiplicity; equality of word counts alone is insufficient.

Provider registry: closed/reviewed implementations, typed domains and exclusions, atom-map evidence, applicability, exhaustive/truncated disposition, work caps, provenance, independent controls, and replay. Coverage is measured in a capability matrix and supported benchmark corpus, not arbitrary reaction-class counts. Do not admit the deferred #116 class on a new heuristic without paying its existing common-mode scientific debt.

### 2.2 Experiment representation and physical kernel

A world contains marked identities, species inventories n, declared phases and physical state, material/energy/environment boundaries, lawful events, model parameters Lambda with units and uncertainty, and evidence. The common compartmental material equation is

```
dn/dt = N v(n,theta,Lambda) + B j(n,theta,Lambda) + q(t)
```

N is the stoichiometric matrix, B the compartment incidence, v the admitted reaction/resolution law, j exchange, q declared sources/sinks. This is a representation, not a predictive law for arbitrary chemistry. Atom/charge conservation, nonnegative inventory and dimensional consistency are explicit constraints. A defined compartment must not silently exchange charge or material with an absent neighbor. Existing electroneutral exchange, rate-law identity, temperature tags and standard-state guards remain mandatory.

Objects for the versioned experiment contract: Material, Vessel, ReactionNetwork, Boundary, Schedule, Model, Instrument/Observation, OutputContract, ExperimentRecord, VerificationReceipt. Canonically encode unit quantities, phase/compartment/context, source digests, solver/build/options/tolerances, boundary histories, sampled frames, termination/completeness disposition and all omissions. Code names are suggestions; reuse repository names where appropriate. Untrusted input must not execute arbitrary code.

Numerical obligations: exact E N = 0 for represented conserved elemental/charge rows when applicable, signed ledger of modeled reaction extents, oriented transfers, sources and sinks, scaling-aware residuals, positivity at declared tolerances (no clipping that conceals failures), state-error criterion and source/standard-state checks. For each output use a predeclared scale-aware metric, e.g. |y_hat - y_ref|/(atol+rtol|y_ref|) <= 1 against an appropriate independent reference. Zero denominator needs a declared exact rule. Distinguish certified bounds/enclosures from empirical estimators, and numerical convergence from physical applicability.

Green/Hodge diagnostic from Principia: delta = n1-n0-N xi-B j-q. Separate harmonic component h from centered d. With L = BB^T, check component range h=0 separately; z*=B^T L^+ d is minimum norm flow correction, J=d^T L^+ d. Zero centered stress can coexist with nonzero h. Divergence-free cycles may evade node balance; independently replay signed source histories. Exact Schur/source reduction retains boundary map and requested interior reconstruction. Variational stress intervals are diagnostic; state error remains separate. The affine split control already refutes conservation => accuracy. Do not equate exact finite Green algebra with physical validation or nonlinear accuracy.

### 2.3 Model selection and domain scope

Mandatory **computational** capabilities for 2.0 (with explicit admitted subdomains and honest model-relative outputs):
- exact chemical identity, material and event accounting;
- dilute aqueous speciation, supported acid-base equilibrium and solubility/phase equilibrium;
- declared kinetic networks, simple compartmental exchange, bounded source-bound gas-liquid models;
- reproducible experiment records, independent diagnostics, uncertainty and refusal boundary;
- everyday benign virtual experiments exercising compiler-to-physics-to-observer without CLI-only workarounds.

Empirical qualification is per model/domain, not inherited from the list. Non-isothermal, electrochemical and electronic-structure work can be distinctly scoped experimental extensions if their gates are unmet; optional QC is not a release dependency. General mechanism inference, arbitrary nonideal mixtures/phase behavior, reactive spatial dynamics and full molecular dynamics are not required for stable 2.0. Reuse existing audited reference solver integrations and pinned data sources rather than reinventing all of physical chemistry. Each adapter has unit, standard-state, provenance, licensing, domain, numerical and failure checks. Model hierarchy is not an accuracy ranking; choose the cheapest eligible model meeting the frozen contract.

### 2.4 Active observer and computational economy

Task-relative probes with admissible joint access, explicit costs and outcome sets. For surviving rivals S, V(S)=min_p[c_p+max_o V(S_p,o)], under the declared finite strict-shrink protocol, homogeneous task leaf cost zero. Preserve ambiguity witnesses, UNKNOWN outcomes, source families and fixed snapshots; distinguish a computational discriminating prediction from empirical evidence. No inference that a synthetic measurement settles reality.

Optimization options: bounded literal producer reuse (already demonstrated in #184), sufficient-context recursive memoization, lossless witness DAG, counted quotients, exact compositional interfaces, sparse solvers, Schur and adaptive resolution, checkpointed workloads. For logical enumeration/verification require exact output/order/work/truncation parity, including tiny caps, positional permutations and stock/history/condition/registry mutations. For numerical acceleration require equivalent OutputContract and declared error bounds/estimators. Cache hits do not grant trust. No claims of universal speedup: #184's warm gains coexist with cold penalties and full recursive route memoization remains refuted for producer-only keys.

Set CPU, memory, wall/work and disk budgets, progress/cancel/checkpoint/resume; choose interactive, deep-research, or cloud-batch execution scheduling with identical scientific contracts. Benchmark cold/warm/p95 latency, RSS, cache retention, determinism and canonical work on defined fixtures; record hardware/configuration and sample counts. Resource exhaustion is explicit incomplete/refused, not reduced precision/coverage. No unsafe thermal assumptions or forced swap.

## 3. Work packages and gates

Each package is a reviewable, rebaseable PR or series of coherent small PRs, with a state and evidence ledger. Dependency graph: V0 -> V1 and V2; V2 -> V3; V1 + V2 enable V4; V1 + V3 + applicable V4 -> V5; V5 -> V6. Empirical source reconnaissance begins at V0, not at the end. UI prototypes may proceed against frozen contracts but must not be called supported until the gates pass. Packages can merge incrementally as explicitly research-only if compatible and properly labeled. No requirement to wait for unrelated research to merge a safe fix.

| ID | Milestone | Mandatory exit conditions |
|---|---|---|
| V0 | 1.6.1 stabilization | Recover current main/PRs, reproduce original released REACH wrong verdicts and newly discovered oracle defect against pinned baseline; narrowly extract fixes and mutation/positive controls; preserve documented V1 wire/replay/digests except justified verdict corrections; compare live baseline with 115 known historical differences disclosed, no new unexplained drift; full CI/science on exact head; reproducible build and actual post-merge qualification. Release only when existing hold/stopping rule is explicitly satisfied under maintainer scope. |
| V1 | 1.7-compatible compiler advancement | Integrate reviewed research pieces of #184, versioned V2 marked identity and V1 loss projection; one real provider carrying V2 through incoming/outgoing maps before widening; then admitted scope round-trip and multi-step public history/inventory checks with independent reference and hostile controls; public compatibility documented; separately address #130/#168/#105. No version bump merely to land research. |
| V2 | Unified experiment IR | Contract stable enough for implementation; typed materials/vessels/phases/schedules/boundaries/solver/provenance/outputs; checked round-trip, deterministic replay, malformed/tampered input, units/temperature and charge/phase guards, source-bound event and result authority; closed registry. |
| V3 | Empirical 2.0-alpha | Complete existing alpha gate unchanged: versioned research API, closed audited authority, exact structural conservation, error-bounded numerical conservation and typed per-component verdicts, at least one *qualifying independent measured* bounded physical domain, fail closed outside domain. Add state-error estimator/reference and noncommuting source-bound controls. Keep alpha experimental source-only per existing roadmap, even if code is merged. No alpha label without actual measured pass and evidence record. |
| V4 | Certified acceleration and observer | Compare optimized vs reference execution across frozen and fresh hostile cap/key/multiplicity workloads; independently test exact quotient/histories and finite observer; state-error and conservation separate; record cold/warm time/RSS/work and cancellation/resume. Where no gain or correctness not proven, retain safe direct path, optionally disabled experimental optimization. |
| V5 | 2.0-beta local virtual lab | Stable intended simulation wire/API compatibility draft; CLI/Python/local browser UI and model selection over same IR; virtual vessels/graphs/world-state/history plots, identity and ambiguity, provenance and units, save/fork/compare/replay/export, resource controls. At least one end-to-end benign scenario in each mandatory computational domain; simulated vs qualified labels explicit, no visual invention; include offline demo data with licenses. Beta is not stable. |
| V6 | 2.0-rc and stable | Full acceptance matrix below, independent measured qualification supporting stated regime(s), written simulation compatibility policy/migration, hostile review with no known false certification, fresh installation and wheel/source reproducibility, no designated science skips, exact-head and post-merge CI/science receipts, human-use end-to-end test. Stable label only when every mandatory gate is met. Publish release evidence and known limits, not a universal capability claim. |

If a proposed minor requires a breaking change to the 1.x machine contract, make it opt-in under a versioned experimental or 2.x interface instead. Existing alpha research source-only rules are retained until a separately qualified packaging change for beta/stable. Version sequence is a plan, not a promise of every numbered minor or a reason to fabricate a release. Current #116 deferral is independent of the VITRIOL 1.7-compatible work: do not imply an unqualified #116 release or close it as fixed. Resolve PR #183/#184 in a traceable way; mark subsumed only after checking full changes and preserving donor refs/receipts. Do not merge unrelated stale dependency PRs just to clear the board.

## 4. Independent measurement campaign (critical path)

Current calcite Guidone 2025 comparison is tier W / weak corroboration, not qualifying: pCO2 unmeasured, replicates unstated. Retain that verdict. Search published measurement sources with documented provenance, access/licensing, actual boundary variables, units, model domain, replicate count and uncertainty. Keep calibration sources separate; disclose shared source families, prior exploratory looks and contamination. This charter does not identify a newly qualified dataset.

1. Inventory candidate source families and reject incomplete/common-mode candidates without laundering them.
2. Preregister eligibility, admissible model, source/dataset digest, out-of-domain conditions, error metric/tolerance, controls and interpretation **before** evaluating locked holdout outputs. Follow existing registry/git ancestry and byte verification rules.
3. Freeze model/runner/dependencies/data; run positive, negative, null and deliberately mutated controls first, then the holdout. Preserve raw results and script.
4. PASS only if an eligible independent measured holdout satisfies the preregistered rule. Tier W, missing data, skipped reference, failed controls or post hoc threshold changes never pass. FAIL/UNVERIFIED remain explicit; if genuinely blocked, record exact source/instrument gap and next evidence needed. Continue other work without labeling alpha/stable qualified.
5. Stable release supports the measured domain/range explicitly: assess independent repeat/holdout conditions and regime limits; do not infer universal validity or require the maintainer to run dangerous/physical tests. Use existing scientific literature for validation.

Source discovery and model-versus-model reference runs are useful but not the empirical gate. Never invent dataset values or retroactively label a fitted example as validation.

## 5. Usable local workbench acceptance

Three views, one scientific authority: compiler (identity/AND-OR/event and candidate graph, inspect evidence/unknowns), experiment (virtual materials, vessels, boundaries, schedules, execute known model, pause/cancel/save/fork/replay), observer (time-series, speciation, phase amounts, model comparison, uncertainty, signed conservation and state-error diagnostics).

Proposed benign demos: carbonate equilibria, supported acid-base speciation, ideal/nonideal model comparison in admitted regime, solubility/phase calculations, declared kinetic network and compartment transport comparisons, stereochemical identity exploration. No speculative animation presented as measured physics. The UI must render the verified result and use distinct visual labels for formal, modeled, estimated, validated-within-regime, incomplete, unknown and refused. Include fully reproducible portable experiment files and explicit receipt downloads; offline demos, optional backends, supervised worker processes, local-first UI, safe-input limits and local-only network defaults unless user configures otherwise. Do not invent benchmark output, generic scores or pretend unsupported chemistry is solved.

Acceptance: a fresh installation can start the workbench; user can construct/import a benign experiment, inspect identity/assumptions, compile and verify it, select an applicable model, run and inspect plots with units and source/evidence labels, compare a fork, export/reload, and obtain matching receipts under same pins; cancellation and unsupported inputs produce correct outcomes. No unexplained in-UI result drift. End-to-end browser test and manual/recorded usability checks with screenshots only if actually captured.

## 6. Stable acceptance matrix (all mandatory; evidence locators required)

| Gate | Expected result |
|---|---|
| ID | Independent marked identity and withheld-mark adversaries pass; explicit distinction vs ambiguity. |
| MAP | Atom-mapped accounting roundtrip, local charge/isotope/stereo declared scope, exact conservation and real provider coverage controls. |
| HISTORY | Joint stock/history cut, source-binding and spoof/mutation rejection; ordered duplicate witness replay. |
| COMPAT | V1 immutable scope/digest vocabulary and legacy replay preserved or explicit 2.x migration; compatibility contract and release notes. |
| SEARCH | Exhausted vs budget-truncated vs refused separated; exact reference/optimized output order, stop prefix and logical work. |
| MODEL | Closed model identity/applicability; units, phase, temperature, standard state, charge/boundary constraints, unsafe-misuse/unsupported refusal tested. |
| NUM | Independent reference, predeclared scale-aware tolerances and state-error checks with noncommuting/mutation controls; numerical bounds vs estimates differentiated. |
| BAL | Exact structure, local ledger, harmonic component, cycle source replay and centered Green stress separately; no hidden clipping. |
| EMP | Existing alpha gate and stable independent measured coverage/range requirements passed and independently checked; no downgrade to tier W or model-vs-model. |
| EVID | Provenance, source-family independence, known gaps, falsifiers and per-claim status in portable receipts. |
| WORK | Bench reproducible cold/warm/RSS, deterministic ordering, cancellation/checkpoint restoration; safe fallback if optimization rejected. |
| UI | End-to-end supported API/CLI/notebook/workbench; rendering of verified fields only, units/unknowns/errors; export/reload and no hardware execution. |
| RELEASE | Exact candidate and merged-main CI/science, no required skips; full suite using repository OOM-safe runner, optional stacks present in designated jobs, mutation guards; fresh matrix installs; reproducible wheel/sdist and SHA256 manifest, version single source, changelog/current/roadmap aligned, branch protection honored and release authorization checked. |
| REVIEW | Hostile spec-first review, no known accepted false certification; record residual risk, independent reference vs same-source reviews, all required gate evidence. |

Pass thresholds and corpus membership must be fixed before the tested run. New hostile failures reset affected gates, do not disappear by narrowing the corpus after the fact. Maintain separate historical drift and current baseline receipts. All gates remain PENDING/UNVERIFIED until actual execution; no test runs or version changes are created by this charter.

## 7. Operating procedure for autonomous cloud work

- Start from fresh fetched main and task branches; inspect repository instructions, status, worktrees, tags, PRs, release scripts and GH permissions. Record full SHA and environment. No force-push, history rewrite, branch-protection bypass, unrelated merges, destructive cleanup or secrets.
- Use reviewable topic PRs. First write failing discriminating controls, then minimal fix, independent comparison and full impacted regression. Use existing scripts/run_suite.sh and science workflow; inspect exact required-job outcomes and required skip guards on the precise SHA. Preserve raw machine receipts. A green check from another SHA is not evidence.
- Make real progress autonomously under the maintainer's scope. Resolve merge conflicts carefully, re-run affected gates and inspect latest main before merging. Recheck post-merge exact SHA, rollback/revert cleanly if needed; don't claim a closed issue until its acceptance is satisfied.
- Only bump/tag/publish the highest version actually qualified, and only under explicit maintainer release authority and repo governance. For prerelease/stable distinguish artifact scope, experimental exclusion and migration. Do not publish PyPI unless separately authorized. If release authority, tools, CI, data or a gate is missing, stage the candidate and stop that release lane while advancing independent safe lanes.
- Maintain a durable live ledger (suggested: docs/research/vitriol/STATUS.md plus machine-readable gate receipts) with gate ID, status, exact source/head, command, input/fixture hashes, observed output, omissions, artifact links, dependencies, next discriminating probe. Keep proposed vs implemented vs tested vs merged vs released distinct. Small commits + checkpoint handoff as context/time limits approach; report actual work and blockers rather than promising background execution.

**Definition of done:** an independent user can describe, compile, explore, simulate and compare everyday chemically meaningful virtual experiments in the supported nonspatial workbench, recover reproducible and independently verified results within stated model and empirical boundaries, and receive explicit unresolved/refused outcomes beyond those boundaries. The release is finite. No new grand theorem, arbitrary class-count target or unvalidated spatial moonshot can move it indefinitely.
