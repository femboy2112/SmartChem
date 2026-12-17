# VITRIOL execution ledger

**17 December 2026 • Research preview.** The released package remains **1.6.0**.
No version change, alpha qualification, stable acceptance or package publication
is asserted here. [Current charter](../OPERATION_VITRIOL_2_0.md) ·
[Launch instructions](../OPERATION_VITRIOL_ASTRA_LAUNCH.md) ·
[Compatibility](../../../COMPATIBILITY.md).

## Use the software

The [local laboratory guide](https://github.com/femboy2112/SmartChem/blob/vitriol/lab/experiments/vitriol/README.md)
covers a source checkout, browser, CLI, Python and replay. Use the exact checkout
and numerical environment that created a record. The browser can compare a
model fork, inspect water and gas exchange and explore the alternate paths of
a formal proton transfer. The formal graph supplies no physical rate or process.
There is no physical control channel. The wheel excludes these research modules.

## Baselines and provenance

- Released v1.6.0 at `ac8bdde03893da8522efba04929da3fe29aa62a1`.
  The fetched main baseline at `b4209dd4e2e71fa907e9037be2da56263d3ff11c`
  already includes the acetal demotion. XXVI's explicit-stock reachability
  question is resolved for the three finite witnesses in [REACH](v0/reach.json).
  The [XXVI handoff](../OPERATION_XXVI_HANDOFF.md) and
  [XXV preregistration](../OPERATION_XXV_PREREGISTRATION.md) remain historical records.
- [#185](https://github.com/femboy2112/SmartChem/pull/185) introduced the charter
  at `99ae2e9c567bb7f29e1c52e8e08ff308a03b4161` and launcher at
  `2dc92a849aada783fc09d9bc04a373dd0c9d3e4c`. This ledger follows that charter.
- [#183](https://github.com/femboy2112/SmartChem/pull/183) at
  `68d35dc0f7a13a70a46516d94a8260123aa41f17` is an ancestor of
  [#184](https://github.com/femboy2112/SmartChem/pull/184) at
  `a3cdb09b9f83c7cf1529879c00e2a466428a2030`.
  [Execution record](https://github.com/femboy2112/SmartChem/blob/a3cdb09b9f83c7cf1529879c00e2a466428a2030/docs/research/principia_chemicae/EXECUTION.md).
  The REACH probe and recognition predicate, marked carrier, history and
  inventory algebra, finite observers and Green diagnostics came over in
  separate slices. The production event cache and recursive search changes
  were left for separate comparison. Keep both donors open and preserve
  their original digests and receipts. #116 remains deferred.

## Review coordinates

Each coordinate below is a specific observation. Follow the PR link for newer
heads. A green result on an earlier head cannot qualify a later revision.

| PR and work | Source at first review | Evidence and finding |
|---|---|---|
| [#186](https://github.com/femboy2112/SmartChem/pull/186) V0 | `b15fc1c69b86effa4ccdf31ecce37e07f3515996` | [Recognition and packaging](v0/README.md). 80 focused passes. Six fresh responses, two valid legacy positives and four stale claims rejected. Identical normalized live fingerprints. The archived comparison still has **115** differences on each side. Two trial builds matched and eight fresh installs agreed. Follow-up coordination control reopens qualification. |
| [#187](https://github.com/femboy2112/SmartChem/pull/187) V1 | `34b9ce187df862457a31cbfc7104e5d0b1a81b7d` | [Marked corpus and provider](https://github.com/femboy2112/SmartChem/blob/c1f496beae4336589361ba13d3ebc9b55acced92/docs/research/vitriol/marked.md). One closed provider. 1,273 RDKit pair comparisons, omissions and scope limits recorded there. Source-spelling and conflicting-mark controls required a repair. |
| [#188](https://github.com/femboy2112/SmartChem/pull/188) V3, V4 | `665b7a0df5b37696d3da3f8d0a051f996a675c5f` | [Endpoint derivation and raw tests](https://github.com/femboy2112/SmartChem/blob/665b7a0df5b37696d3da3f8d0a051f996a675c5f/docs/research/vitriol/green.md). 128 focused passes. The finite affine example needed eight steps for the endpoint enclosure despite small residuals throughout. |
| [#189](https://github.com/femboy2112/SmartChem/pull/189) V3 | `c521e519f4a9a7250e865c438eec35e257d54830` | [Registry guards](https://github.com/femboy2112/SmartChem/blob/c521e519f4a9a7250e865c438eec35e257d54830/docs/research/vitriol/science-guard/README.md). Five failures reproduced, 38 targeted passes after repair. [Literature review](empirical/README.md) found no new qualifying holdout. |
| [#190](https://github.com/femboy2112/SmartChem/pull/190) V4 | `b786a0a4573056947da2b590b7694fd28ab762b3` | [Benchmarks and reference](https://github.com/femboy2112/SmartChem/blob/vitriol/economy/docs/research/vitriol/economy.md). First marked benchmark, 9,840 attempts and 463 ordered witnesses. Warm median 731.3 ms direct and 21.6 ms indexed on that revision. Smaller workloads can lose time. Direct stays the default. |
| [#191](https://github.com/femboy2112/SmartChem/pull/191) V2, V5 | `45b3a9b28a641859ae5ab6b78f7e73966a9619c1` | [Workbench tests and real screenshots](https://github.com/femboy2112/SmartChem/tree/vitriol/lab/docs/research/vitriol/lab). Three demonstrations on two audited worlds. Initial fresh-source browser test covered editing, comparison, tampering, cancellation and replay. Follow-up controls distinguish implicit solvent from external flux. |

The V4 and workbench PRs are stacked on the marked carrier. Review the additions
against that parent, then retarget to main after the parent lands. Verify the
resulting diff and all applicable checks again. Avoid folding these changes into V0.

## Regression receipts

[First review](checks/first-review.json) records the job IDs and states including
queued work. The hosted science extracts include GitHub's temporary test merge
SHA, mutation controls, counts and verdicts. A pull-request test merge has its
own coordinate. A production lane marked NOT_EVALUATED cannot qualify a release.
[Local baseline](checks/base/science-receipt.json) ran the pinned solver with
79 designated and 1,562 sandbox passes, zero skips. Both include four SciPy
overflow warnings during the calcite steady-state control. They overlap.
[Baseline](checks/base-designated.txt) and [first V0 head](checks/oracle-designated.txt)
retain the warning text. The local [runner](checks/reproduce.sh) checks pins
before and after tests. The separate GitHub science workflow also exercises
manifest and mutation controls.

The research integration commit `490106bbf841be1e705a6216f79508faa5095c52`
combines the first review code with workbench code at
`6de53167fb51b3885a06f148c9b18734c68630d7`.
The [13 test files](checks/combined-tests.txt) produced [125 passes](checks/combined.txt)
with [batch one](checks/batch_001.xml) and [batch two](checks/batch_002.xml).
The [observer output](checks/combo-observer.json) preserves the witnesses.
These counts overlap the PR runs. Reproduce from that exact revision with
a separate path to the ledger and a fresh 3.12 development environment.

```bash
set -eu
evidence=/absolute/path/to/docs/research/vitriol/checks
python -m pip install --require-hashes --no-deps --only-binary :all: -r experiments/sandbox_foundation/science/requirements-science.txt
PY="$(command -v python)" scripts/run_suite.sh $(awk '{print $4}' "$evidence/combined-tests.txt")
python -m experiments.principia_observer
bash "$evidence/reproduce.sh" "$(mktemp -d)/receipt"
```

## Stable acceptance matrix

All gates below remain open for 2.0. **PARTIAL** records an implemented
discriminator. It grants no wider authority. Freeze new cases and thresholds
before each run and retain every new failure.

| Gate | State | Evidence above and next discriminator |
|---|---|---|
| ID | PARTIAL | #187. Preserve source and withheld-mark controls. Expand independent configuration cases before admitting a second provider. |
| MAP | PARTIAL | #187. Check additional isotope, edit, and stereocenter permutations on independent incoming and outgoing maps. |
| HISTORY | PARTIAL | #187, #190. Compare repeated and competing witnesses under multi-compartment joint stock. |
| COMPAT | PARTIAL | #186. Repeat release-to-wheel verification after every source or version change. Write the simulation compatibility and migration contract. |
| SEARCH | PARTIAL | #187, #190. Check full route order, truncation prefix and work for a second audited provider. |
| MODEL | PARTIAL | #191. Exercise schedule boundaries across every supported regime, including valid and out-of-domain alternatives. |
| NUM | PARTIAL | #188, #191. Freeze intermediate times on a changing topology. The lab's doubled-step estimate supplies no enclosure. |
| BAL | PARTIAL | #188, #191. Separate ledgered species, inferred solvent, charge approximations, projection and numerical corrections. |
| EMP | UNVERIFIED | #189. Guidone 2025 remains tier W. No new measured evaluation. Require independent pressure, uncertainty, replicates, provenance, frozen runner, controls and committed preregistration before evaluation. |
| EVID | PARTIAL | #189, #191. Audit independence and recompute the verdict. A content digest alone cannot authenticate authorship. |
| WORK | PARTIAL | #190. Retain slower cases. Check interrupted checkpoint restoration and memory on target hardware. No cloud dispatcher qualification. |
| UI | PARTIAL | #191. Add full scenario coverage, pause and portable restart, a user study and distribution testing before beta. |
| RELEASE | BLOCKED | V0 and V6. Run complete batched core, optional backend, fresh matrix and science on the final candidate and merged main. Confirm reproducibility again at versioned source. |
| REVIEW | PARTIAL | Recheck all adversarial controls on the final combination. Independent implementations here often share declarations and parsers. |

## Release procedure still outstanding

Inspect branch rules again. Verify both core versions, four wheel versions,
PySCF and both sandbox jobs on the intended PR head. For scientific and production
changes verify the science receipt on the candidate source as well as the PR.
After merge pin the new main SHA, inspect push CI and run the science workflow
on that same main revision. Record executed tests, optional skips and all
failures. Only a qualified maintenance change can proceed to the version,
golden-file, changelog and reproducible release review. Never reuse trial
artifacts stamped 1.6.0. Stable 2.0 additionally requires the full charter
matrix and genuine independent measurements in the claimed regimes.

## Second review · revised branch heads

On the first production candidate the [full local science rerun](checks/oracle/science-receipt.json)
also passed the numerical and live-reference lanes. These runs predate the
following corrections. The [superseded CI list](checks/superseded.txt)
records cancellation requests for obsolete campaign runs after replacement
runs existed. Do not count those old attempts as passes.

- **V0 #186** `e53a3e4c7c01f2d900f6646f562d17fd9e1e36c6`.
  [Review evidence](v0/coordination/summary.json) and [reproduction](v0/README.md).
  Retest on exact source, then on merged main before any versioned release work.
- **V1 #187** `c1f496beae4336589361ba13d3ebc9b55acced92`.
  Reject a water graph bound to a methane spelling, conflicting stereo
  declarations and mistyped maps. The patched cohort passed 115 tests.
  The implementation pin changed. Keep old research records with their source.
- **V4 #190** `ca6cba6859f2ec2bcf4bac90f41dfe3f80122442` includes that V1 repair.
  The observer now rejects a one-shot iterator that otherwise gave inconsistent
  ambiguity witnesses. Independent finite comparisons covered 1,750 snapshots
  and 10,080 state pairs. [Integrated tests](checks/marked-index.txt) passed 78/78.
  The [repeated benchmark](checks/marked-index.json) on this version measured
  737.4 ms direct and 71.7 ms indexed medians on the 9,840-attempt case. Both
  reproduced all 463 ordered witnesses and the same output hash. The timing
  includes the new source checks and concurrent CPU load. Use the commands in
  the linked V4 dossier.
- **V2 and V5 #191** `96b76c70db1cabe996270cbcab87322300ba28a0`.
  [Browser evidence](https://github.com/femboy2112/SmartChem/tree/96b76c70db1cabe996270cbcab87322300ba28a0/docs/research/vitriol/lab/review).
  Corrected underflow at form entry, loss of sub-resolution positive input
  before the first frame and a misleading implicit-water display that could
  lead to counting oxygen exchange twice. The code and browser controls
  passed on the documented revisions. Parameter uncertainty remains unknown.
- **V3 #188 and #189** retain their original heads. The alpha decision remains
  blocked by EMP. Stable, RC and beta remain unqualified.

## Combined source check

Research snapshot `1ead836cf65ee010212900aea7740fb70acf451d` has the six
second-review heads above in its history. This is an integration test tree.
Review and merge individual changes through their own PRs. The only file in
`smartchem/` changed against the original main is the recognition oracle.
The [14 files](checks/joint/joint-tests.txt) passed [144 tests](checks/joint/joint-controls.txt)
with zero skips. Use the earlier combined test commands with this file list.
The [designated science XML](checks/joint/science-junit.xml) records 79 passes,
zero skips with the reference dependency present. The local whole sandbox,
full production runs and hosted checks have separate status.
