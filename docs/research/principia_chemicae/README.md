# PRINCIPIA CHEMICAE — SmartChem × SUCC

**Research charter and audit · 2026-12-16 · not a release or promotion.**

The [execution ledger](EXECUTION.md) records the implemented work, measured results, verification
commands and remaining research obligations. This charter retains the original audit coordinates.

## Coordinates and evidentiary boundary

| Source | Pinned state |
|---|---|
| SmartChem main | [b4209dd4e2e71fa907e9037be2da56263d3ff11c](https://github.com/femboy2112/SmartChem/commit/b4209dd4e2e71fa907e9037be2da56263d3ff11c) |
| SmartChem latest released line | v1.6.0; release source ac8bdde03893da8522efba04929da3fe29aa62a1 |
| SUCC main | [58fc90ef24ef75d0dd070b023979db06a1524b5d](https://github.com/femboy2112/SUCC/commit/58fc90ef24ef75d0dd070b023979db06a1524b5d), Main XXXI |
| Science reproduction | [2026-12-14 run 49412443116](https://github.com/femboy2112/SmartChem/actions/runs/49412443116), success on pinned SmartChem main |
| Core CI | [run 42630815130](https://github.com/femboy2112/SmartChem/actions/runs/42630815130), recorded successful checks on pinned main |

Repository source, issue state, release records and hosted check outcomes were read via GitHub. No authenticated direct clone was available during the audit; no local SmartChem full suite or fresh performance benchmark ran. This packet contributes original research specifications and two independently executed synthetic fixtures against pinned SUCC source blobs. It does not vendor SUCC code or assert chemical validation, performance improvement, release readiness, or resolution of Collatz, RH, pi normality or physical ER=EPR.

## Executive verdict

SmartChem is a released bounded chemical compilation system with a strongly designed epistemic boundary, not a general validated chemical simulator. Its existing forward/reverse routes, evidence ladder, and budgeted independent verification give a natural host for source-relative CUCC. Attack representation and observation loss first; retain the current stable compiler while building an opt-in research carrier. A stronger carrier and certified task-relative compression can improve robustness and efficiency together.

## Existing system

The 1.x compiler accepts a typed identity and inventory; calls closed transform providers; enumerates bounded linear or DAG candidates; records explicit stop/exhaustion status; builds ChemicalCompilationIR and a ranked readiness dossier; projects typed capability requirements to an independently declared bench; transports exact-key versioned JSON; and re-derives verdict-bearing claims on load under a deterministic work budget. No amount of cached work licenses skipping checks.

Read [CURRENT.md](../../../CURRENT.md), [ARCHITECTURE](../../ARCHITECTURE.md), [COMPATIBILITY](../../../COMPATIBILITY.md), [XXVI handoff](../OPERATION_XXVI_HANDOFF.md), [XXVI next round](../OPERATION_XXVI_NEXT_ROUND.md), and [XXV handoff](../OPERATION_XXV_HANDOFF.md), in that order. Architecture/current-state links in this packet refer to the repository tree, not a new API.

| Lane | Audit status |
|---|---|
| 1.6.0 release | 25 recognizer classes; Python 3.10–3.13; GitHub wheel/sdist, no PyPI |
| main after XXVI | Oracle false-VOUCH fix, new regression pins, doctor/examples, coproduct provider registry, preserved frozen wire/default contracts |
| v1.6.1 | HELD per user 2026-11-09; REACH probe first, no release without the previously specified gate or explicit authorization |
| v1.7.0 | DEFERRED after blind adversarial failures; do not merge the deferred branch wholesale |
| 2.0-alpha | NOT MET; experimental source excluded from installed API |
| 3.0 spatial | Prototype, not accepted |
| LibGibson explorer | Planned post-3.0; compiler remains authority |

At audit time there were 18 open non-PR issues and 3 open dependency-update PRs. The seven required CI checks gate core suites, four wheel environments and optional QC smoke; sandbox tests and science reproduction are separate. Recorded pass counts are historical receipts, not independent reruns.

### Load-bearing issue map

- #109: formula-conserving candidates need not be chemically realizable. XXVI found classification confusion and corrected it on main; reachability from the released frontier remains untested. The sampled R58 result does not prove universal oracle soundness.
- #130: constitution-only terminal and stock keys collapse configuration and isotope distinctions already partly perceived. Unperceived stereochemistry is UNKNOWN, not achiral. Regression pins do not fix the model. V2 identity policy is a major-version/opt-in migration, not a silent patch.
- #168: distinct nonaromatic bond-placement structures can collapse during parsing, even before key generation. Preserve raw explicit bond order and constrain canonical resonance equivalence.
- #105: represent local charge as a new rail; the existing total-charge identity is not broken within declared scope. Do not conflate a representability gap with a defect.
- #104/#125: strict W1 atom descent and scission arity limit the transform grammar. Typed event search already provides bounded lateral and intramolecular-coproduct lanes with a lexicographic termination argument. Build on this, not around it.
- #103/#116/#117/#118/#120/#121/#122/#113/#111/#108: expand coverage only through admitted, independently witnessed rule families and representability gates, not a universal positive classifier.
- #165/#166: typed standard-state and science reproduction infrastructure improved, but source and domain authority remain separate from solver agreement.
- The XXV coverage ledger defines seven distinct gap categories: unrepresentable, representable-not-generated, generated-not-recognized, recognized-not-feasible, supported-not-sourced, budget-truncated, and internal error. Do not collapse them.

### Existing performance evidence

Historical October 1, 2026 v0.9.5 benchmark (tree 037a9fa, Python 3.12.3, cold n=3/warm n=5, shared host): median verification seconds cold/warm: tiny linear 0.41/0.12; 27-route dossier 23.94/5.68; same with capability profile 27.48/8.82; larger convergent DAG 45.85/27.18. A hostile 45-heavy-atom fixture refused with VerificationBudgetExceeded. These numbers are not current-main measurements. Source [verification performance](../../../experiments/RESULTS_v0_9_5_verification_performance_AFTER.md).

Existing VerificationContext reconstruction memo, full-value registry-bound enumeration cache and work-transparent accounting are intentional. Route and DAG recursion still expose possible shared subproblem work; a cache may never change output inventory, completeness, accepted work budget, relative ranking or deterministic replay without an explicit versioned contract.

### Physics lane

The experimental kernel declares reaction networks and typed compartments, transport, boundary feeds, and equilibrium operators; element/charge conservation, execution, and empirical validation are different claims. XXV documents corrected molal/molar standard-state comparison against PHREEQC (~0.007% vs ~0.30% before), a measured calcite holdout agreeing to 1.3% conditional on assumed atmospheric pCO2 (tier-W weak corroboration, unmeasured pCO2 and unstated replicates), and synthetic noncommuting Lie/Strang global splitting orders 1.08/1.97. No 2.0-alpha promotion. Spatial particle inventory is exact Fraction accounting plus illustrative granular dynamics, not calibrated granular physics. See the XXV handoff and sandbox modules.

## Packet map

- [CONTRACTS.md](CONTRACTS.md): formal transfer contracts, proofs, hostile controls and open obligations.
- [CAMPAIGN.md](CAMPAIGN.md): executable prioritized engineering and research roadmap.
- [CLOUD_LAUNCHER.md](CLOUD_LAUNCHER.md): paste into a Sol 6.2 Ultra cloud coding session.
- [probe_succ.py](probe_succ.py) and [probe_receipt.json](probe_receipt.json): original synthetic controls against exact donor blobs. Read and execute the donor in its own authorized checkout; no source copied into SmartChem.

The goal is a chemical compiler with a lawful causal carrier, not a dependency on unsolved SUCC arithmetic. See SUCC's [canonical CUCC contract](https://github.com/femboy2112/SUCC/blob/58fc90ef24ef75d0dd070b023979db06a1524b5d/docs/CUCC.md) and [Main XXXI frontier](https://github.com/femboy2112/SUCC/blob/58fc90ef24ef75d0dd070b023979db06a1524b5d/docs/integration/main_xxxi/FRONTIER.md).
