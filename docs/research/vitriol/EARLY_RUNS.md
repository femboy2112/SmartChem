# Earlier VITRIOL checks

This is the pre-1.6.1 verification history through the first integrated
preview. [Read the current ledger](STATUS.md) for current gate and branch
status. Commands, links and verdicts below refer to the named snapshots.

**17 December 2026 • Research preview.** The released package remains **1.6.0**.
No version change, alpha qualification, stable acceptance or package publication
is asserted here. [Current charter](../OPERATION_VITRIOL_2_0.md) ·
[Launch instructions](../OPERATION_VITRIOL_ASTRA_LAUNCH.md) ·
[Compatibility](../../../COMPATIBILITY.md).

## Integration checkpoint

[Charter push CI](checks/charter-main.json) passed on 3244262.
**Recognition correction merged.** [#186](https://github.com/femboy2112/SmartChem/pull/186)
landed at `779337cc65cc06e22c1f51daa4df72d40d72c51f` after all nine CI
jobs and PR science passed. [Tree equality, counts, fresh installs, replay,
archive drift and test commands](checks/main779/README.md). The only
production module in this PR is the recognition oracle. The lab and
acceleration code remain separate. The [merged CI](https://github.com/femboy2112/SmartChem/actions/runs/50070435228)
and [merged science](https://github.com/femboy2112/SmartChem/actions/runs/50070463593)
both passed. [CI receipt](checks/main779/ci.json) ·
[Counts](checks/main779/ci-logs.json) · [Science receipt](checks/main779/science.json)
· [Reference counts](checks/main779/science-logs.json).

**1.6.1 preparation.** [#195](https://github.com/femboy2112/SmartChem/pull/195)
heads the versioned check at `8d0cf843daaa610f743c6e99ebb96886d0d0665f`.
[Compatibility, two clean builds and isolated replay](checks/versioned/README.md).
The versioned local suite and both science runs passed. The [versioned
trials](checks/versioned/README.md) retain the exact counts, optional
skips and coverage exclusions. A fresh merged-main verification and
separate release artifacts are required before publication.
The research checkout remains pinned to pre-bump code for replay.

[First successful PR runs](checks/first-greens.json) include the later
[series](checks/series/pr-ci.json), [ledger](checks/ledger-ci.json)
and [oxygen](checks/oxygen/pr-ci.json) jobs. A base change resets the
merge decision. No research PR has merged in this phase.

[Green diagnostics](checks/green-ci.json) and [registry safeguards](checks/guards-ci.json)
also passed all nine CI jobs. Their branches require a base update.

## Current delivery

**Source preview.** [Use this checkout](https://github.com/femboy2112/SmartChem/tree/46131e8ce7b23c524103eac9415359954d7ff151)
for the integrated workbench. It adds a runnable example to the tested scientific
source at `59b833f120f117bed30810d45875c5044d798572`. The preview is an
integration target only. Merge code into main through individual PRs.
[Verified exchange](checks/series/README.md) · [Lab guide](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/experiments/vitriol/README.md)
· [Portable series](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/ensemble.md) · [Oxygen calculator](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/air/README.md).
The distribution on this branch still has the 1.6.0 development stamp.
The public release is the separate tagged commit below.

- **Integrated science.** [Receipt](checks/audited/science-receipt.json) and
  [full run](checks/audited/run.txt) at 59b833f record **1,746 sandbox**
  and **79 designated** passes, zero skips. The second group overlaps the
  first. Database and solver bytes matched before and after. There were
  four SciPy overflow warnings in the calcite control per run. The
  production lane was unevaluated and measured validation unverified.
  The [previous 926d0cb result](checks/latest/science-receipt.json) had
  1,720 sandbox passes before 26 more controls. Hosted
  [oxygen](checks/oxygen/pr-science.json) and [series](checks/series/pr-science.json)
  PR science passed 1,596 and 1,641 sandbox controls respectively, each
  with 79 designated passes. See [hosted extracts](checks/fourth-review.json)
  for test merges, artifacts and negative controls. The
  [fresh installation](checks/series/install.txt) on 46131e8 passed the
  [Chromium checks](checks/series/browser.json), including replay of the
  example with the same record hash as the CLI. [Screenshots and setup](checks/series/README.md).
- **V0.** [#186](https://github.com/femboy2112/SmartChem/pull/186) at
  `f0ee7163ee69c28acb1a1696d673ba2191963ecc` includes the charter merge.
  Against the previous reviewed head e53a3e4 only the two charter files
  differ. The three public wrong recognitions fulfill XXVI's reachability
  discriminator. The [200 cases](checks/align/focused.txt) passed with zero
  skips on the aligned head. Run the final batched command in the
  [recognition dossier](v0/README.md). All 13 commands matched in all eight
  [wheel and source installations](checks/align/install_matrix.json) across
  CPython 3.10–3.13. [Isolated wheel replay](checks/align/wheel.txt) preserved
  both released controls, reproduced all six fresh answers and rejected four
  stale claims. The [trial hashes](checks/align/trial-SHA256SUMS) matched
  across two clean builds. [Archive members](checks/align/contents.json)
  agreed with e53a3e4 despite different build timestamps. These trial builds
  must never be distributed as the release. [PR science](checks/align/pr-science.json)
  and [direct science](checks/align/direct-science.json) passed. See the
  [job logs](checks/third-review.json) for 79 designated and 1,562 sandbox
  passes with zero skips and four warnings per overlapping run.
- **V1, V2, V4 and V5.** [#194](https://github.com/femboy2112/SmartChem/pull/194)
  at `9cf8361bd8d5eeddbc41bdc7bfd3d568440b8dec` is stacked on #191.
  [Series controls](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/ensemble.md) cover interruption at a member or checkpoint,
  a substituted tail, a forged and redigested trajectory, wrong runtime,
  duplicate members and copied checkpoints. Loaded notebook and formal
  provider code now refuse mismatched source files after import. See the
  [compatibility draft](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/simulation-compatibility.md). It applies only to
  experimental source. Replay previous examples at their original revisions.
  No remote compute service, user study or supported beta is claimed.
- **V3.** [#193](https://github.com/femboy2112/SmartChem/pull/193)
  at `421a6ce88d7d523088526472744672675ddeadfa` bounds the published wet-air
  oxygen equation over a temperature and pressure box. A second implementation
  checked [315 synthetic rectangles](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/air/challenge.json) from 30 points.
  Five adversarial cases exposed a stale import and ambiguous CLI inputs.
  After repair 68 cases passed on each of 3.10 and 3.12. The separate
  [eight-source screen](empirical/oxygen/OXYGEN.md) located a repeated
  published freshwater series. Its exposed values, gas conditions, model
  dependence, source rights and lack of raw worksheets leave it unqualified.
  No model runs on those measured points. **EMP remains UNVERIFIED.**
- **Combined evidence.** The [ten-file batched suite](checks/series/marked.txt)
  at 59b833f passed [108 checks](checks/series/marked.xml) with zero skips.
  [Restored, uninterrupted and replayed series](checks/series/roundtrip.txt)
  gave byte-identical member files and checkpoints. The new
  [timings](checks/series/marked-index.json) on this shared CPU measured
  medians of 832.35 ms direct and 81.69 ms indexed on 9,840 attempts.
  Peak RSS was 21,760 and 17,408 KiB respectively. Both returned all 463
  ordered witnesses and the same output digest. At two attempts the same
  incomplete result cost 56.91 and 56.39 ms. Previous slower small runs
  remain in evidence. Leave direct evaluation as default.
- **Production runs.** The [regression dossier](checks/regression/README.md)
  records full local runs, per-test skip reasons, the separate RDKit check
  and the hosted PySCF result. The first two local core runs had 87 skips
  each. These general suites use different requirements from the zero-skip
  designated science tests.
- **Hosted progress.** [Compiler CI](checks/marked-ci.json),
  [search CI](checks/economy-ci.json) and [workbench CI](checks/lab-ci.json)
  each passed all nine jobs on the specified PR heads. The file filters
  omit the compiler and search changes from automatic science selection.
  Direct dispatch passed on [#187](checks/marked-science.json) and
  [#190](checks/economy-science.json). #187 was behind main and #190
  and #191 targeted the compiler branch. Refresh a changed base before
  using these results in a merge decision.
- **Release order.** [Main protection](checks/align/main-protection.json)
  names seven required jobs. Start with the maintenance change alone.
  Recheck every job, review and branch state before merging. Explicitly
  verify the resulting main tree, push CI and dispatched science. Review
  versioned artifacts and migration separately. Advance #187–189, #193
  and the ledger on the updated base. Retarget #190 and #191 only after
  #187 lands and #194 only after #191 lands. Run new checks after each
  base change. Preserve the donor branches and the #116 deferral.

### Repeat on the integrated revision

Use an isolated 3.12 development environment. The series script creates a
private temporary directory. Browser testing additionally needs Playwright
and Chromium as described in the lab guide.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
PY="$(command -v python)" scripts/run_suite.sh tests/test_{principia_*,vitriol_*}.py
python -m experiments.principia_marked_benchmark
bash docs/research/vitriol/series/reproduce.sh
python -m experiments.vitriol.e2e --out "$(mktemp -d)/screens"
```

### Earlier integrations

The observations below retain their original commit coordinates.
[Whole sandbox at 51deb42](checks/preview/science-receipt.json) passed
1,691 cases and the overlapping 79 designated cases with no skips.
[Install at 926d0cb](checks/oxygen/install.txt) passed the verified CLI
example and the then-current oxygen query. [Browser](checks/oxygen/browser.json)
gave no JavaScript errors. The [121 controls](checks/joint/integrated-air.txt)
preceded the last source and unit guards. Do not reuse these older
observations for current qualification.

- **Charter merged.** [#185](https://github.com/femboy2112/SmartChem/pull/185)
  passed [nine CI jobs](checks/charter-ci.json). Main commit
  `3244262f2965c1fb240971c691e11ca226f75642` has the reviewed tree exactly.
  [Push CI](https://github.com/femboy2112/SmartChem/actions/runs/50049690647)
  is a separate check. [#192](https://github.com/femboy2112/SmartChem/pull/192)
  carries this ledger and the roadmap update.
- **Combined research snapshot.** Use
  [51deb42](https://github.com/femboy2112/SmartChem/tree/51deb42b6c23bfaecd5c7ef5ca560c11377fef41)
  for that integration of #186–191. This separate source preview
  preserves the test histories. Never merge that branch wholesale into main.
  [Pinned example, CLI checks and screenshots](https://github.com/femboy2112/SmartChem/blob/51deb42b6c23bfaecd5c7ef5ca560c11377fef41/docs/research/vitriol/checks/joint/README.md).
  The retained 1.6.0 stamp comes from the release line. Research checkouts are
  distinct from tagged code.
- **V0.** The [direct science run](checks/v0-direct-science.json)
  checked out `e53a3e4c7c01f2d900f6646f562d17fd9e1e36c6`.
  [Log extracts](checks/v0-dispatch.json) show 79 designated and 1,562 sandbox
  passes with no skips. The single synthetic skip is the deliberate negative
  control. The production lane was PENDING when the receipt was created.
  The [PR science run](checks/v0-pr-science.json) checked out temporary
  merge `998e4af0fcd12944ebaa73eb5904c2e6357547d2`, the same tree
  `8d41c948d75fcd1de66ee46cc4c678b6e406c6c2` as the head.
  Production CI, post-merge verification and release review remain separate.
- **V1 and V4.** The second-review heads below are included. Reuse is opt-in.
- **V2 and V5.** [#191](https://github.com/femboy2112/SmartChem/pull/191)
  passed hosted science, 79 designated and 1,620 sandbox cases at the PR
  test merge. [Second-review snapshot](checks/second-review.json).
  The [first integrated science run](checks/combo/science-receipt.json)
  executed 79 and 1,647 on the earlier `490106b` combination.
  A passing solver check establishes no measurement agreement.
- **V3 and V6.** Two findings after the second review invalidated prior
  evidence for the affected claims. The revised guards are included in the
  preview. Earlier results remain below with their original scopes.
  EMP is UNVERIFIED. No independent physical verdict has been promoted.

### Additional hostile review

[Green and component controls](https://github.com/femboy2112/SmartChem/blob/196f9bbddc705418de44e55d4f57291b501e47fa/docs/research/vitriol/green.md)
at `196f9bbddc705418de44e55d4f57291b501e47fa` reject element labels colliding
with charge, empty compositions, and altered balance matrices, reservoir
exemptions or slots. Targeted runs passed 140 cases on 3.12 and 74 overlapping
cases on 3.10. In the combined tree at `09521c18e7c5fa250b98f6027ac9d2f338bc770b`
the [lab cohort](checks/joint/review-lab.txt) passed 58/58. The exchange
example's modeled output and spec remained equal. Only the scientific source
and record digests changed. Keep old XXV source pins and replay them at the
historical revision.

[Registry history controls](https://github.com/femboy2112/SmartChem/tree/6ab81638f36d5425f3b1e90d91b8727f98bb58df/docs/research/vitriol/science-guard)
at `6ab81638f36d5425f3b1e90d91b8727f98bb58df` cover a registered failure lost
in a merge, rewritten studies, discarded evidence, mismatched published inputs
and malformed controls. The earlier guard failed 23 negative cases. All 82
focused tests passed after repair. The history check runs before any measured
PASS. Scientific independence, replay and source review remain mandatory.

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
| COMPAT | PARTIAL | #186. Repeat release-to-wheel verification after every source or version change. Test the draft migration policy on independent installations. |
| SEARCH | PARTIAL | #187, #190. Check full route order, truncation prefix and work for a second audited provider. |
| MODEL | PARTIAL | #191. Exercise schedule boundaries across every supported regime, including valid and out-of-domain alternatives. |
| NUM | PARTIAL | #188, #191. Freeze intermediate times on a changing topology. The lab's doubled-step estimate supplies no enclosure. |
| BAL | PARTIAL | #188, #191. Separate ledgered species, inferred solvent, charge approximations, projection and numerical corrections. |
| EMP | UNVERIFIED | #189. Guidone 2025 remains tier W. No new measured evaluation. Require independent pressure, uncertainty, replicates, provenance, frozen runner, controls and committed preregistration before evaluation. |
| EVID | PARTIAL | #189, #191. Audit independence and recompute the verdict. A content digest alone cannot authenticate authorship. |
| WORK | PARTIAL | #190. Retain slower cases. Check interrupted checkpoint restoration and memory on target hardware. No cloud dispatcher qualification. |
| UI | PARTIAL | #191. Check interactive pause, cross-host restart, user studies and distribution before beta. |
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

The [whole sandbox](checks/joint/receipt.json) at the first combined
`1ead836` revision then passed 1,655 tests with zero skips. This preceded
the last component and registry amendments. [Full log](checks/joint/run.txt).

## Install check of the hardened preview

At `51deb42b6c23bfaecd5c7ef5ca560c11377fef41`, export a ZIP with
`git archive --format zip --prefix=SmartChem/ -o preview.zip HEAD`. Unpack
outside the checkout, create a new CPython 3.12 environment and follow the
preview README with `python -m pip install -e .`.
[Install and pinned replay](checks/joint/zip-install.txt) passed with the
declared core dependencies alone. The CLI graph matched the prior graph.
After installing Playwright, the [browser rerun](checks/joint/zip-browser.json)
passed with no JavaScript errors. Its record pin matches the committed CLI
example. [HTTP transcript](checks/joint/zip-browser.txt). The
[designated tests](checks/latest-designated.xml) on the matching Git revision
passed 79 cases with zero skips, including live PHREEQC checks.
