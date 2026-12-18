# VITRIOL II · execution record

Start at the [verified laboratory checkpoint](#verified-laboratory-checkpoint) and [resumption steps](#resume-from-the-checked-sources).
The [machine ledger](gates.json) names each integration head. It does
not grant any release. The [first head set](first-checkpoint.json) and
[initial integration record](README.md) remain available for comparison.
PR numbers map to https://github.com/femboy2112/SmartChem/pulls.
The baseline precedes #191. The first checkpoint covered af3590c, including the workbench and #194.
Later sections record #201, #189 and #196.

## Review before merge

The 8539869 and 9cc85c2 checks in pr189 and pr196 are historical. Four
independent probes exposed false passes despite green science workflows.
The [second challenge](../../hostile-integrity/README.md) produced twelve
counterexamples and three positive controls on each old head. A separate
local Git replacement hid an intervening adverse report. Keep the new
1b8b9d1 and a5e771a reviews separate. The [85](../../hostile-integrity/guard-updated.txt)
and [90](integrity-updated.txt) combined focused runs overlap. The latter
adds the five original archived probes. The cumulative branch includes
both sets of fixes and 1,594 minimum sandbox tests, 88 designated.
Recheck complete hosted coverage, installed byte verification, protections,
merge checkout, base freshness and post-merge workflows before issue closure.
The [exact rational audit](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/hostile-integrity/arithmetic.json)
checks the published transform independently from the live solver.

## Selective PRs

| PR | Dependency | Discriminator |
|---|---|---|
| #199 | af3590c | [116 provider tests](provider-updated.txt). Keep both donors in draft pending their residual obligations. |
| #200 | #188 with #197 | [68 tests](bounds-tests.txt) of switched intermediate and endpoint enclosures. |
| #201 | af3590c | [Journal controls](recovery-updated.txt) and [crash probes](../../recovery/README.md). |
| #202 | af3590c | [191 tests](fv-tests.txt) after correcting a [bad file glob](fv-badglob.txt) that ran zero tests. Tracer and separate heat law. |
| #203 | #202 | [155 controls](spatial-audit.txt). Stage resume and reconstructed signed histories. |
| #204 | #202 | [186 controls](world-compiler.txt). [Stock transfer across the CLI](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/world/README.md) with exact replay. |
| #205 | #190 | [Isolated donor differential](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/cache/README.md). No installed cache rollout. |

The numerical overlay, combined worker and browser are separate review
work. Retain the staged branches and combine only the applicable dependencies.
Check the shared dispatcher, refusals and proof binding after every merge.
The [initial checkpoint failure](progress-red.txt) and [first run](progress-first.txt)
are part of the preview history.

## Reproduction and independent evidence

Each hosted directory names a PR or merged main commit. Its trees file records
the actual checkout followed by the event head, with tree and parents.
A matching tree is necessary for attributing the test. For each fetched
science artifact, the artifacts directory contains the run ID, artifact ID
and GitHub ZIP digest alongside the extracted science receipt. The downloaded
archive was verified against that digest. Logs are job extracts, not a copy
of GitHub's complete run archive. The raw local JUnit, dependency list,
hash reports and lane receipt are in local/ under each short commit ID.

* a14554a ran 1,915 sandbox and 88 overlapping designated cases.
* 5e85786 ran 2,097 sandbox and 88 overlapping designated cases.
  Each invocation in these two runs had four warnings and zero skips.
  Both precede the verifier repair. Keep production NOT_EVALUATED and
  measured validation UNVERIFIED in these science receipts.
* The first fresh [source install](install/5e85786/commit.txt) ran the
  workbench, provider and thermal workflows. The [composer test](install/5e85786/world_e2e.log)
  failed when Chromium did not expose the request body. The [second run](install/b3e3bed/world_e2e.log)
  captured the 30,796 input bytes at the receiving server. The [spatial controls](install/b3e3bed/field_e2e.log)
  also completed. Each installation starts with git archive, a fresh Python
  3.12 environment, pip install -e ., pip check and pinned CLI replay.
* The two independent builds within each [5e85786](build/5e85786/sha256)
  and [da145dc](build/da145dc/sha256) checkout had identical bytes.
  [The latter install matrix](build/da145dc/install_matrix.md) compared
  wheel and sdist with source on Python 3.12 and 3.13. This measures the
  existing package surface. No lab wheel or new release was published.
* The [da145dc fresh source](install/da145dc/commit.txt) passed [CLI and journal checks](install/da145dc/fresh3.log),
  followed by the [composer, spatial, transfer, restart, provider and standalone heat checks](install/da145dc/browser-final.log).
  The [workbench](install/da145dc/browser.json) ran last, including both models,
  fork, file comparison, migration, cancellation and mobile rendering. The
  initial record matched the CLI byte for byte apart from its final newline.
  The 422 responses in these server logs are deliberate hostile requests.
  Keep browser results separate from the numerical and production suites.

## Compiler handoff

PR #206 depends on #204. Its [isolated composition](stock-isolated.txt)
passed 88 checks before the reference report and guide were added. The
[graph reference](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/bridge/README.md) independently checks the chosen
atom correspondence and localized edits. The [handoff guide](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/bridge-ui/README.md)
includes the CLI and the additional composer controls in the source preview.
No formal record supplies a dose, kinetics or empirical support.

The integrated source snapshot 8a78a6f17ca88c3fc910fd90f050d5804c9c2424
adds those controls to 474adda. To reproduce the checkout archive, use
`git archive --format=zip 8a78a6f17ca88c3fc910fd90f050d5804c9c2424 > lab.zip`.
The local archive used for installation had SHA-256
`c10cfc64a1f7b7888df3422d697f0e071fe9a3d0a76cc872739e26e458274d91`.
GitHub-generated downloads can have a different enclosing directory and
compression. This is a source snapshot outside the release ladder.

## Verified merged main and subsequent checkpoints

All nine [CI jobs](main-af3590c/push-ci-50183445959-logs.json)
completed successfully on [af3590c](main-af3590c/push-ci-50183445959-trees.txt).
The ordinary core jobs on both Python versions each passed 8,315 and
skipped 88. The optional PySCF smoke job passed 8,356 and skipped 51.
Both broad sandbox jobs passed 1,598 and skipped 11 with four warnings
each. CI also tested four wheel environments. The separate [science
workflow](artifacts/50183468498.json) ran all 1,644 cases including
the 79 designated cases, with no skips. Its production status reflects
the earlier workflow time. Do not edit the historic receipt to reflect
later CI. The [archive audit](ARCHIVE.md) tests the two different
source identities of head and checkout against Git and the actual XML.

| Preview source | Local sandbox | Overlapping designated | Scope |
|---|---:|---:|---|
| [da145dc](local/da145dc/science-receipt.json) | 2,136 | 88 | Transfer inspector before verifier repair |
| [474adda](local/474adda/science-receipt.json) | 2,159 | 88 | Includes verifier repair before compiler handoff |

Each of these invocations had zero skips and four warnings. The [next
fresh installation](install/8a78a6f/commit.txt) passed [eight workflows](install/8a78a6f/browser-last.log),
including [setting a stock in two families](install/8a78a6f/bridge_e2e.log),
[cancellation and restart](install/8a78a6f/restart_e2e.log), [mobile transfer inspection](install/8a78a6f/transfers_e2e.log)
and a [complete workbench repeat](install/8a78a6f/repeat-result.txt).
The installed source is taken from an independent archive. Its [environment](install/8a78a6f/freeze.txt),
[command transcript](install/8a78a6f/fresh4.log), hashes and screenshots
are kept under install/8a78a6f. See the [illustrated tour](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/experiments/vitriol/TOUR.md).

### Draft review bases

* #207 introduces numerical checks at d190e00654d9918d77e13e6b5e27268d83cf36f2
  with [89 focused checks](certified-composition.txt). Comparison base
  de06499e4f5c0d7639108792f365d6b18d22641b contains #204 and #200.
* #208 isolates the composer, local browser and worker integration at
  213ae8eebd329df2339558c791d3fdc0e50a67ac. Comparison base
  a0417319be607ad2a764e99fa0195ec26d9d7c3b combines #207, #206, #203
  and #199. It excludes the separate Linux journal and donor experiments.

Both are review-only comparisons. Once their dependencies qualify and
land, retarget to protected main, refresh the exact tree and repeat
validation. Never substitute a temporary branch for a protected merge.

### Independent composition and install matrix

The [isolated workbench run](bench-smoke.log) tested 213ae8e, without
the later ensemble journal. It passed all 28 selected tests and all
eight Chromium workflows. The [runner](bench-smoke.sh) assumes the
pinned checkout as working directory, a development environment with
Playwright at /workspace/venv and a chromium executable on PATH. The
workbench writes screenshots one directory above that checkout. An
expected 422 or 409 response in an adverse probe cannot certify a
successful solve. The tests also require the corresponding valid controls.

The [matrix for 8a78a6f](build/8a78a6f/install_matrix.md) tested both
wheel and sdist with Python 3.10, 3.11, 3.12 and 3.13. All eight matched
the source implementation digest. Two builds at this same head matched
[byte for byte](build/8a78a6f/sha256). The archives exercise packaging
on the existing version only. No candidate tag or package was published.

### Third integrated composition

The exact [8a78a6f science run](local/8a78a6f/science-8a78a6f.log) passed
2,197 sandbox tests, including 88 designated reference tests. Each
invocation reported four warnings and zero skips. These tests include
the corrected verifier and the molecular stock handoff. The
[four lanes](local/8a78a6f/science-receipt.json) keep the measured
status UNVERIFIED and the local production lane NOT_EVALUATED.
For an independent recount use the science and sandbox JUnit files in
the same directory, with the manifest and expected hashes at 8a78a6f.

The successful [earlier #196 CI job set](pr196/pull_request-ci-50183627959-logs.json)
targeted 9cc85c2. The [earlier #189 jobs](pr189/pull_request-ci-50183625547-logs.json)
targeted 8539869. They cannot discharge a5e771a or 1b8b9d1.

## Recovery merge and guard refresh

[PR #201](https://github.com/femboy2112/SmartChem/pull/201)
landed as [db64c03](pr201/merged.txt). The [CI checkout](pr201/pull_request-ci-50187360145-trees.txt),
[science checkout](pr201/pull_request-science-50187360258-trees.txt),
proposed commit and merged commit all have tree
8da4b8931a4fd8908433edeb1954fed9ed020cf1. [Nine CI jobs](pr201/pull_request-ci-50187360145-logs.json)
passed. The [science receipt](artifacts/50187360258.json) has 1,697
sandbox cases including 79 designated cases and no skips. The regular
core jobs each skipped 88, PySCF skipped 51 and each ordinary sandbox
job skipped 11. The initial review applied the seven protected contexts.
The administration endpoint was unavailable to the installation. The
public main branch protection listing, current PR status, all jobs and
both actual checkouts were independently checked. No override was used.

The merge advances main, so the next pair needs fresh checks. 1b8b9d1
passed [PR science](artifacts/50191147446.json), and a5e771a passed
[its direct branch run](artifacts/50191241383.json), but both now have
successors. The refreshed [#189 controls](guard-db64.txt) ran 90 cases
on d23f2d7. The [#196 composition](integrity-db64.txt) ran 104 on c7fb9f3.
These overlap. The new base changes no scientific verifier code.
Preview merge 14d5590858a8c45c05428e219b03e32a0be33256 records the
same ancestry with exactly the existing preview tree, checked by Git.

## Post-merge recovery check

[Local science](local/db64c03/science-db64c03.log) on the exact merged
db64c038d0ce705f4f36d0aa2bd28f1e88380ff2 passed 1,697 sandbox cases,
including 79 selected reference cases. Both sets had four warnings,
zero skips. [Fresh source, journal and Chromium](install/db64c03/README.md)
reproduced a resumed series, imported records and opposite-screen tests.
The initial attempt from outside the source root failed as expected for
the experimental modules. No separate experiment distribution exists.
The hosted main jobs were still queued at this local checkpoint.

The earlier [branch #189](artifacts/50191245563.json) and
[PR #196](artifacts/50191252848.json) runs concern the pre-refresh trees.
[PR #207 science](artifacts/50193983945.json) on the
[matching tree](pr207/pull_request-science-50193983945-trees.txt) passed
1,972 sandbox cases including 79 designated tests. No metrology,
nested binding or integral follow-ups are covered by that older run.

## Follow-up source at 870a44f

[Executable tree](https://github.com/femboy2112/SmartChem/tree/870a44f0abdb16f3d174865664fc69c8feb3fb62).
Three changes to the earlier integrated lab warranted a new source pin.

* The [reference correction](metrology/README.md) distinguishes a
  dissolved amount, final solvent mass and solution volume. The actual
  solution comparison and the earlier dilute benchmark stay distinct.
* [Nested result checks](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/child-bindings/README.md) reproduce a
  mismatched input under injected dispatcher faults. They bind the exact
  child request before projection and fix an initial concentration
  boundary disagreement. The reviewer had contributed to the geometry
  and bridge code. This is method-level fault testing, not an independent
  external review. [Earlier science on #206](artifacts/50192958281.json)
  predates this repair. The new #204 and #206 tests include the direct
  [world check](https://github.com/femboy2112/SmartChem/blob/ab240845a9713f788d70273c03bedc91cfb76750/docs/research/vitriol/child-bindings/world-only.txt)
  and [stock check](https://github.com/femboy2112/SmartChem/blob/88ab02f6756de9ab91bedc06da871156943f752c/docs/research/vitriol/child-bindings/stock.txt).
* [#209](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/integrals/README.md) is an independent comparison of
  integrated model amounts. It includes cases where reaction and transport
  act simultaneously. The original BDF execution is unchanged.

The [two builds](build/870a44f/sha256) agree at this tree, with
[eight install checks](build/870a44f/install_matrix.json).
This verifies the current 1.x package surface. Research-only modules
remain outside the wheel and sdist. For offline source use see
[the verified cache](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/offline/README.md). Do not install a lab by
running commands embedded in a submitted notebook.

The [additional primary-source screen](../../empirical/stirred/README.md)
verified nineteen input objects and identified sensor aggregation and
trial-linkage gaps. It supplied no eligible independent holdout.

## Main science and later preview checks

[Run 50201263226](main-db64c03/workflow_dispatch-science-50201263226-trees.txt)
passed on db64c038d0ce705f4f36d0aa2bd28f1e88380ff2.
The [downloaded receipt](artifacts/50201263226.json) covers 1,697 sandbox
tests including 79 designated references, no skips. Each lane's
[archive check](recheck-latest.json) is specific to the recorded run.
[CI for #193](pr193/pull_request-ci-50185594250-trees.txt) and
[CI for #200](pr200/pull_request-ci-50187303154-trees.txt) refer to their
previous combinations. [#208 science](artifacts/50194279213.json)
predates its step inspector. None authorizes a merge on a changed base.

The [interrupted attempt](local/870a44f/science-870a44f-interrupted.log)
on 870a44f produced no verdict. The [complete run](local/870a44f/science-870a44f.log)
passed 2,233 sandbox tests, including 88 reference tests. The next
[checkout](install/28db337/commit.txt) added step intervals to the CLI
and browser. It passed [2,236 including 88](local/28db337/science-28db337.log)
with the same four warnings and zero skips. Its [new environment](install/28db337/fresh6.log)
reproduced the nine pinned outputs. [Nine Chromium workflows](install/28db337/browser-28db337.log)
included the [interval inspector](install/28db337/integrals_e2e.log).
See [#208](https://github.com/femboy2112/SmartChem/pull/208) for its
selective base. The source preview includes additional research.

## Simple mode

[PR #210](https://github.com/femboy2112/SmartChem/pull/210) adds
[a two-glass trial and linked formal paths](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/playground/README.md)
above #208. Keep 17 reviewed cards separate from the formula reader.
The [path audit](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/discover/README.md) checks inventories. It
cannot establish synthesis feasibility. In the sugar trial the table
is an input to the model. No table row serves as a validation point.

**Use b345ae9c3ccf629e860bdec5d09477cada1ae3a8 or its corrected
descendants for new lookups.** In cb988ff, an alias could send a query
containing cobalt to acetic acid. [The failure](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/playground/alias-red.log)
and [targeted retest](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/playground/alias-test.log) use the selective
branch. Reproducing a historical wrong match with its historical code
cannot validate that match. Advance the next discriminator by checking
an unseen formula/name collision against an independent structural
parse and verifying the browser clears paths across lookups.

### Sucrose evidence screen

The [pure-reference search](../../empirical/sucrose/README.md)
identified 79 paired property declarations across 43 papers in the
previously pinned archive. Eight further document pins and eight
mutations were checked against both cached retrievals. The 2026
study covers three relevant bath settings. Thirteen molasses dilutions
cannot supply the missing independent measurements for pure water.
No eligible cohort was declared, fitted or scored.

## Integrated browser evidence and worker review

At [b345ae9](install/b345ae9/commit.txt), [fresh CLI output](install/b345ae9/fresh8.log)
matched 870a44f byte for byte on nine common files. This checks ongoing
compatibility of the examples across UI additions. In the clean source
install Chromium 156.0.8078.79 exercised [ten workflows](install/b345ae9/browser-alias.log),
including [a corrected formula transition](install/b345ae9/play_e2e.log),
[mobile files](install/b345ae9/browser.json) and
[stage recovery](install/b345ae9/restart_e2e.log). The earlier
[cb988ff tests](install/cb988ff/play_e2e.log) passed while missing the
cobalt case. Its [installation matrix](build/cb988ff/install_matrix.json)
covers the wheel and sdist, which exclude experiments.

[PR #211](https://github.com/femboy2112/SmartChem/pull/211) adds
[optional Linux execution](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/play_speed/loopback.md). Read the
failure history and resource tradeoff before enabling it. Default direct
execution remains available. The combined test tree is
d2c13533b979eb1127de2e36455e18ab99a0969d. Changes through 5d2eb63
from that merge modify evidence and documentation only. Keep journals
bound to their original source tree, including the original worker.

The [science merge checkout for #196](pr196/pull_request-science-50201415007-trees.txt)
has the same tree as c7fb9f3, including #189. The
[artifact](artifacts/50201415007.json) records 1,757 sandbox cases
including 88 designated references. No empirical verdict follows.
CI for [#199](pr199/pull_request-ci-50185817463-trees.txt)
completed against an older main, and completed CI for
[#188](pr188/pull_request-ci-50185612637-trees.txt),
[#204](pr204/pull_request-ci-50190352122-trees.txt) and
[#206](pr206/pull_request-ci-50192958305-trees.txt)
does not test their corrected heads.

### Verification after the alias fix

[cb988ff](local/cb988ff/science-cb988ff.log) passed 2,496 sandbox
tests before the discrimination failure was identified.
[b345ae9](local/b345ae9/science-b345ae9.log) passed 2,514, including 88
live-reference and history checks, four warnings, zero skips.
[Installation](build/b345ae9/install_matrix.json) exercised the wheel and
sdist on 3.10 through 3.13. The [two builds](build/b345ae9/sha256) in
each revision match exactly. Their commit-derived timestamps differ
between revisions. An [independent inventory](build/compare_members.py)
compared the actual archives to their pinned hashes and manifests,
then compared the sorted member names, lengths and SHA-256s. All
[203 wheel and 210 sdist files](build/members.json) match across the
change. This is a research rebuild of the current version. No new
package was published. To repeat, pass one build root per revision
with its head file and clean one/ and two/ output directories.

On the current base db64c03, both [branch](artifacts/50201411466.json)
and [PR merge](artifacts/50201414998.json) science passed for #189.
The corresponding #196 [branch](artifacts/50201407591.json) and
[PR merge](artifacts/50201415007.json) passed. The
[offline reconciliation](recheck-latest.json) checks the artifacts
and rejects nine mutations per run. Verify production jobs and live
base state independently. The earlier production runs covering the
old guards cannot authorize the updated code.

## Combined preview with the optional worker

The executable source is
[d2c1353](https://github.com/femboy2112/SmartChem/tree/d2c13533b979eb1127de2e36455e18ab99a0969d).
Its [science run](local/d2c1353/science-d2c1353.log)
passed 2,519 sandbox cases with 88 overlapping designated cases,
zero skips and four warnings. The [receipt](local/d2c1353/science-receipt.json)
leaves empirical validation unverified. The [two package builds](build/d2c1353/sha256)
match. The [eight installation cells](build/d2c1353/install_matrix.json)
cover the existing 1.x artifacts only. The [payload comparison](build/members.json)
also includes d2c1353.

On the [fresh source installation](install/d2c1353/fresh9.log),
[ten direct workflows](install/d2c1353/browser-quick.log) passed.
The [optional run](install/d2c1353/warm_play_e2e.log) used the same
Playground challenge in Chromium, completing 38 requests. The
[Linux results and limits](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/play_speed/loopback.md) record processor
costs, idle RSS, adverse observations and the two shutdown counterexamples.

Use [1eaf2a4](https://github.com/femboy2112/SmartChem/tree/1eaf2a41c524b81d8e6e5caa5e7ada656055d7c4)
to get [three reopenable examples](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/playground/examples/README.md).
The source changes since d2c1353 are confined to documentation and its
fixtures. The [archive check](install/1eaf2a4/archive-verify.log) reran
the examples against the unpacked tree using the preceding environment.
Python, CLI, browser import and browser re-export agreed with both
server launch commands. See the [HTTP record](install/1eaf2a4/archive-http.log).

The [local archive hash](install/1eaf2a4/SmartChem-lab-1eaf2a4.sha256)
is specific to the command below. Two builds were identical.
GitHub-generated ZIPs can use different compression and prefixes.

```bash
git diff --exit-code d2c1353 1eaf2a4 -- ':(exclude)**/*.md' ':(exclude)docs/**'
git archive --format=zip --prefix=SmartChem-lab-1eaf2a4/ 1eaf2a4 > SmartChem-lab-1eaf2a4.zip
sha256sum -c docs/research/vitriol/checks/ii/install/1eaf2a4/SmartChem-lab-1eaf2a4.sha256
```

## Stale candidate caught before integration

At 03:34 UTC on 18 December the API showed #200 as clean with a
potential merge 804c2b4787a79a30f0b77dde24b6b756b92ce9b2.
The [previous test merge](pr200/pull_request-ci-50187303154-trees.txt)
used 7a40676 and a138867. Git advertised the actual base branch as
7b99b0b057b817a66d6346e67206aac09f8ba783. The old result cannot
authorize a merge. Head 47a8153ef01dde76613cc0e2446a7f00ec3368dc
contains 7b99b0b and passed [71 local controls](bounds-basis.log)
on the new combination. The proposed merge was refreshed to
9b266dcdc58034d1fc9bf07906b44e166959ad34. Require its actual hosted
tree, fresh branch tips, all checks and review before merging.
Preview 9a7092a620bf1682fba8474472566a597bc3d229 incorporates the new
ancestry without changing its parent's file tree.

```bash
python -m pytest -rs -q experiments/sandbox_foundation/tests/test_{calcite_basis_receipts,green_endpoint,principia_green,vii_affine_trajectory,xxv_calcite_live_phreeqc}.py
git diff --exit-code 9a7092a^ 9a7092a
```

### Further hosted checks

Fresh PR science passed on the [metrology correction](artifacts/50205113931.json),
[world compiler](artifacts/50203327729.json) and
[integrated amounts](artifacts/50203419273.json). These cover 1,708,
1,875 and 1,986 cases respectively, each including 79 designated checks.
The [#205 cache trial](pr205/pull_request-ci-50190428979-trees.txt)
completed all nine CI jobs. Check the head and contribution base
again before merging any stack. A pass follows a tree and its inputs,
never the PR number alone.

### Audit at 04:20 UTC

[Green](artifacts/50205186202.json), [compiler stock](artifacts/50203520139.json)
and [workbench](artifacts/50207357409.json) science runs passed on
7b99b0b, 88ab02f and 672e526 respectively, with 1,751, 1,913 and
2,089 sandbox tests including 79 designated cases. [The early
Playground run](artifacts/50209711715.json) passed 2,349 tests while
still lacking the 18 formula discriminators. Require 68aeb46 for the
updated PR. The nine [checks for #207](pr207/pull_request-ci-50193983910-trees.txt)
agree with its science merge tree. The branch is a draft based on
a proof composition, and requires a new comparison on integration.

## Spatial integration on the development branch

#203 merged into #202 as [0a78ccb](pr203/merged.txt). This is a
development integration. The main branch has a separate qualification
path. Its [CI](pr203/pull_request-ci-50189715184-trees.txt) and
[science](pr203/pull_request-science-50189715226-trees.txt) test
checkout 166f43be2b947973fd6b2f5342cfc78960da31d7 and the actual merge
have the same ordered parents and tree. All nine CI jobs and the separate
science job passed. The two CI sandbox lanes each included 11 skips.
[The science artifact](artifacts/50189715226.json) accounts for the
reference cases separately. [155 post-merge controls](post-203.log)
retested split histories and stage checkpoint replay on the merged tree.

```bash
python -m pytest -rs -q experiments/sandbox_foundation/tests/test_{vii_field,vii_field_cycles,vii_field_restart,vii_transfers,xxv_reactive_grid}.py
git diff --exit-code e3c3e7c 0a78ccb
git diff --exit-code 0340dcc^ 0340dcc
```

#204 needs a new comparison against this base. The earlier #204 result
on 47da18f cannot cover the added history code. Check #206 against its
specific #204 base before changing that base. The preview incorporates
the #203 ancestry in 0340dcc without changing the executable tree.

[Post-merge local science](local/0a78ccb/science-0a78ccb.log)
on 0a78ccb completed 1,784 sandbox cases, including 79 designated
checks, with four warnings and no skips. The separate new PR #202
runs against main are pending and must be checked again on the final
current base. [Playground science](artifacts/50210616675.json)
now covers the corrected 68aeb46 tree, with 2,367 cases including
79 designated checks and all 18 additional alias tests.

The [#211 hosted science run](artifacts/50213296857.json) passed
2,372 cases including 79 designated tests, zero skips. Its
[test merge](pr211/pull_request-science-50213296857-trees.txt)
is identical by tree to the selective 8a01674. The optional runner
still requires the separate production checks. Do not apply this count
to the larger combined research branch.

## Completed post-merge verification of db64c03

[CI 50201250656](main-db64c03/push-ci-50201250656.json) concluded
successfully. [The nine job extracts](main-db64c03/push-ci-50201250656-logs.json)
identify db64c038d0ce705f4f36d0aa2bd28f1e88380ff2. CPython 3.10 and
3.12 each passed 8,315 and skipped 88. PySCF passed 8,356 and skipped
51. The two sandbox jobs each passed 1,651 and skipped 11. All four
wheel jobs passed. [Science 50201263226](artifacts/50201263226.json)
separately passed 1,697 including 79 designated cases, zero skips.
These totals overlap and use different dependencies. No new version,
measured qualification or accuracy tier follows.

## Search integration on the development branch

#205 merged into #190 as [32bee65](pr205/merged.txt). Its ordered
parents and tree match the [nine CI jobs](pr205/pull_request-ci-50190428979-trees.txt).
The [science run](artifacts/50218214344.json) on the contributing head
also used tree 42a918d83950b29557c6e18d4550d492938d26a2.
[12 focused checks](post-205.log) are part of the
[32 post-merge controls](cache-merged.log). [Local science](local/32bee65/science-32bee65.log)
passed 1,644 sandbox cases, including 79 designated checks, four warnings
and zero skips on the actual merge.

```bash
git diff --exit-code 66db09c 32bee65
PY="$(command -v python)" bash scripts/run_suite.sh tests/test_event_search_123.py tests/test_event_search_probe.py tests/test_principia_event_rank.py tests/test_vii_event_control.py
```

Keep direct search as default. The [experiment](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/cache/README.md)
retains slower cases. Refresh #190 against current main and repeat both
hosted workflows before any main integration.

## Main integrity merge

GitHub recorded #196 at [1f195f4](pr196/merged.txt), whose ordered
parents and tree match the [production checkout](pr196/pull_request-ci-50201415056-trees.txt)
and [science checkout](pr196/pull_request-science-50201415007-trees.txt).
This includes #189 by ancestry. The API records c7fb9f3 for the latter.
Both candidates were mergeable and clean over db64c03 immediately
before the single merge. All seven protected contexts and both
additional sandbox lanes passed on each.

| PR | Production workflow | Science workflow | Direct branch reproduction |
|---|---|---|---|
| #189 | [nine jobs](pr189/pull_request-ci-50201415042-logs.json) | [1,748 including 79](artifacts/50201414998.json) | [d23f2d7](artifacts/50201411466.json) |
| #196 | [nine jobs](pr196/pull_request-ci-50201415056-logs.json) | [1,757 including 88](artifacts/50201415007.json) | [c7fb9f3](artifacts/50201407591.json) |

CI sandbox lanes passed 1,702 and 1,711 respectively, each with 11
skips. The separate science lanes had zero skips. [Clean merged installation,
journal recovery and two Chromium runs](install/1f195f4/README.md)
include the unexplained first shell status and successful direct rerun.
Check [main CI](https://github.com/femboy2112/SmartChem/actions/runs/50235402362)
and [main science](https://github.com/femboy2112/SmartChem/actions/runs/50235417258)
on the actual merged SHA. Both were queued at the checkpoint.
Do not close #166 on candidate results alone.

## Corrections on the remaining branches

The [new controls](refresh/README.md) cover units, stale state, authority,
cross-revision comparisons and the full-equation display. The nine jobs
on [older #197](pr197/pull_request-ci-50205113908-trees.txt) and
[older #206](pr206/pull_request-ci-50203520286-trees.txt) passed despite
the [pH scale mismatch](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/metrology/scales/README.md) and
[stock substitution](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/child-bindings/stock-guard/README.md).
Only rechecked current candidates qualify for integration. #188 now
carries the [execution controls](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/index-guard/README.md) and #197.
#200 carries that combination. #210 and #211 contain both directions
of the full-equation correction and a [first-run shortcut](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/playground/launch/README.md).
The original charter and launcher in 233b0b4 are unchanged from
15729f34f3dcf14b93f4f31ea1ca541a284b3b89, including Markdown hard breaks.
No application code from the combined preview was merged into main in
this step.

## Download and isolated checks after refreshing main

Use the [verified public ZIP and launcher](install/b32332f/README.md)
and [ten installed browser exercises](install/c08cc11/README.md).
The [chapter on provenance](../../empirical/sucrose/lineage/README.md)
covers the earlier thesis and the 2024 chromatography lead. Shared
researchers motivate checking sample provenance. They do not prove
sample reuse. No holdout was scored.

The following contributions were independently updated to the same
merged main. Each changed the preview ancestry without changing files.
Keep the source hashes and PR checkout parents separate. Local focused
test selections include no skips.

| PR | SHA | Scope |
|---|---|---|
| #193 | 4162f3fe190b2e4f1a3db01d7a0f068ed8b28b30 | [34 air saturation cases](refresh/4162f3f-check.log) |
| #190 | be6328c84c8ab1be5fe75f6d08e9ff7c4cdd9c05 | [75 direct, indexed, event, witness and observation controls](refresh/be6328c-check.log) |
| #199 | 1d7a5f0c8df0739e11de4a0bdaa4e0d94e4a40df | [78 provider, wire and event controls](refresh/1d7a5f0-check.log) |
| #202 | 96143d5c091f8d8a1f6e11d5a5add0d5d0784e22 | [199 field, restart, thermal, XXV grid and server checks](refresh/96143d5-check.log) |

The spatial run used the command below. The remaining selections
are listed verbatim at the top of each log.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m pytest -p no:cacheprovider -q -rs --tb=short experiments/sandbox_foundation/tests/test_{vii_field,vii_field_cycles,vii_field_restart,vii_transfers,vii_thermal,xxv_reactive_grid,vitriol_server}.py
```

A prospective combination of #206 including #204 and the refreshed
#202 passed [217 tests](refresh/isolated-stack.log) from an isolated
archive. Reproduce with `git merge-tree --write-tree 976e443 96143d5`.
Check the resulting tree against the first line in the log before
extracting with git archive to an empty directory. Run the listed
nine files with the same pytest flags. This creates no PR integration.
Review #206 against ab24084 first. #204's previous candidate based on
47da18f omits #203 and the new main. After updating #204 require a
new test merge, its ordered parents, all nine hosted jobs, the distinct
science job and verification of the actual merge.

## Older spatial science failure

[Run 50224318326](https://github.com/femboy2112/SmartChem/actions/runs/50224318326)
for #202 failed the manifest guard. [Steps and outcomes](pr202/science-50224318326-jobs.json)
and [job extracts](pr202/science-50224318326-failed.log) show that 1,837 sandbox
passes did not satisfy the separate gate. The designated lane skipped
after the failure. Retain the red result.

The [original checkout](pr202/science-50224318326-trees.txt) combined
db64c03 with 0a78ccb. The workflow reads the tracking branch at runtime.
By job start, main included #196. The old candidate presented a lower
designated count (72 versus 88), a lower sandbox floor (1,539 versus
1,594) and omitted test_xxv_reference_integrity.py. The [two-head replay](pr202/recheck-guard.sh)
against 1f195f4 reproduces [all three refusals](pr202/recheck-guard.log).
The already refreshed 96143d5 uses a byte-identical manifest to 1f195f4,
including the missing file. The new candidate 6b5932d has the expected
parents and its tree equals the refreshed head. Recheck the [new science
run](https://github.com/femboy2112/SmartChem/actions/runs/50237141121)
and [CI](https://github.com/femboy2112/SmartChem/actions/runs/50237141117).
No justification file or lower floor was used.

[Draft #208](pr208/pull_request-ci-50207357434-trees.txt) passed all
nine CI jobs on 672e526. [Older #209](pr209/pull_request-ci-50203266127-trees.txt)
passed on 64ceff2. Keep the latter separate from the current 8b34d67.
The proof and UI drafts are comparisons on development bases.
Both need rechecking with their actual dependencies before promotion.

## Verified laboratory checkpoint

[Public starter](install/b32332f/README.md) · [download](https://github.com/femboy2112/SmartChem/archive/b32332f6b1a4e4de4b99b27a47f5af5d691456f1.zip)
· [capability and acceptance ledger](../../STATUS.md)
· [current heads, workflow IDs and URLs](queue-current.json).

| Scope | Full local sandbox | Included designated cases | Scientific record |
|---|---:|---:|---|
| Merged 1f195f485dfa8fab83a336981827fe34c3922435 | [1,757](local/1f195f4/sandbox-junit.xml) | [88](local/1f195f4/science-junit.xml) | [Receipt](local/1f195f4/science-receipt.json) and [transcript](local/1f195f4/science-1f195f4.log) |
| Combined d0a0e17b0eff771e01e302ebe68bb6e1e11fc083 | [2,595](local/d0a0e17/sandbox-junit.xml) | [88](local/d0a0e17/science-junit.xml) | [Receipt](local/d0a0e17/science-receipt.json) and [transcript](local/d0a0e17/science-d0a0e17.log) |

Both JUnit sets have zero skips, failures or errors. Each full set
contains every designated (class, name) pair. Each run emitted four
SciPy overflow warnings during the open calcite kinetic-scale test.
No warning filter was added. Numerical and live reference checks passed.
Measured validation remains unverified. Production was outside these
runs. Earlier production counts apply only to the code and environments
listed in those runs. No milestone is advanced.

The [installed archive](install/c08cc11/README.md) and public starter
share the combined executable files. The latter adds current guide
text. The [archive review](recheck-latest.json) covers the stored
hosted science ZIPs, with no inference for a later PR head.

## Resume from the checked sources

1. Fetch the branches in [the snapshot](queue-current.json). Query #192
   live because each ledger upload changes that head. Confirm main at
   1f195f4 or identify its successor. Verify jobs 50235402362 and
   50235417258 including logs, installed pins, science artifact and
   negative controls before disposition of #166.
2. Check #197 and its descendant #188, then #200 on #188. Use the
   [four-tree comparison](refresh/README.md). Require matching parents,
   the actual checkout tree, clean protection state, all CI and science.
   Preserve #165's remaining obligations and the counterflow refusal.
3. Independently check #190, #193, #199 and #202. Inspect #198 and the
   cumulative #192 together, including the pinned charter. Check #206 on
   #204 before updating #204 with #202. Treat #207–211 as development
   comparisons until reviewed on their actual dependency bases. Recheck
   complete browser paths and exported records at the integrated source.
4. Reopen the [measurement screen](../../empirical/sucrose/lineage/README.md)
   only with the missing protocol and replication evidence. Preregister
   fresh eligible unseen measurements before evaluation. No observed run
   supplies the alpha gate. Keep stable and spatial promotion disabled.

For any merge, use the exact reviewed head, fetch the actual main
commit, compare trees, repeat production, science and applicable
installation checks, and add the new receipts. Never merge the combined
preview as one PR. Reproduce past records from their corresponding source.
