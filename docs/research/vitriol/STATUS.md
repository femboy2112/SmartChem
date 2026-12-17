# VITRIOL execution ledger

**17 December 2026** · [Charter](../OPERATION_VITRIOL_2_0.md) ·
[Launch](../OPERATION_VITRIOL_ASTRA_LAUNCH.md) ·
[Stable contract](../../../COMPATIBILITY.md) ·
[Earlier runs and donor coordinates](EARLY_RUNS.md)

**[SmartChem 1.6.1](https://github.com/femboy2112/SmartChem/releases/tag/v1.6.1) is published.**
All nine merged CI jobs and the separate science workflow passed. The
[release receipt](checks/versioned/README.md#published-161) records installed
replay, skips, warnings, the draft upload retry and download verification.
**2.0-alpha is blocked.** No qualifying independent measurement.
The lab is an experimental source checkout. The 1.x releases exclude it.

## Run the lab

[Get the research preview](https://github.com/femboy2112/SmartChem/tree/vitriol/research-preview)
and follow the [lab guide](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/experiments/vitriol/README.md). A source
checkout, Python 3.12 and the two runtime dependencies suffice.
From an environment with that checkout installed, run
`python -m experiments.vitriol serve` and visit http://127.0.0.1:8765/.
Start with Carbonate exchange. Save, fork, change Davies to Ideal,
compare both pH definitions and export the pair. In Compiler remove
water from stock, then compare with a search stopped after three attempts.

[Downloadable records and verification](checks/combined161/README.md) ·
[Desktop comparison](checks/combined161/comparison.png) ·
[Mobile](checks/combined161/comparison-mobile.png) ·
[Formal relay](checks/combined161/graph.png) ·
[Series restart](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/ensemble.md) · [Compatibility draft](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/simulation-compatibility.md)

## V0 · Maintenance

| Change | Merged main | Evidence |
|---|---|---|
| [#185](https://github.com/femboy2112/SmartChem/pull/185) Charter | `3244262f2965c1fb240971c691e11ca226f75642` | [Push CI](checks/charter-main.json) |
| [#186](https://github.com/femboy2112/SmartChem/pull/186) Recognition | `779337cc65cc06e22c1f51daa4df72d40d72c51f` | [Counterexamples](v0/README.md) · [Post-merge CI and science](checks/main779/README.md) |
| [#195](https://github.com/femboy2112/SmartChem/pull/195) Version, fixtures and release documentation | `14dfec86a3f03237e134d2152019f32fb39e3f79` | [Transition, merged build and verification](checks/versioned/README.md) |

The 1.6.0 baseline at `ac8bdde03893da8522efba04929da3fe29aa62a1`
credited false positives on public bounded requests. The [correction](V0_1_6_1.md)
retains formal candidates. Recompile affected requests. Two genuine old
controls still loaded canonically. Use the producing environment for exact
historical replay. All six new answers verified with exact replay. The
[version comparison](checks/versioned/161-compare.txt) found 29 expected
changes and no unexplained changes on its corpus. The older historical
check still reports 115 differences. No historical data was reset.

## Integrated research

Scientific source [cbc995a](https://github.com/femboy2112/SmartChem/tree/cbc995a3e120566e9a55b12b6c0416cd7931b204)
has the production package of 14dfec8. Reproduce the [browser trial](checks/combined161/README.md)
from the preview for the current examples. The integration branch is a
distribution of research for review. Land changes via the individual PRs.

The [integrated science job](checks/combined161/run.txt) passed **1,769 sandbox
tests and 88 overlapping designated checks** with zero skips. Four SciPy
warnings in each run came from the calcite control. [The receipt](checks/combined161/science-receipt.json)
records unchanged database and solver bytes, numerical and live-reference
passes, production compatibility unevaluated in this lane and measured
validation unverified.

- **V1.** [#187](https://github.com/femboy2112/SmartChem/pull/187) at
  `3ebadfad54e08bdef875c85d69c2283e0e2dbf80` isolates the [marked carrier](marked.md)
  from #184. One closed proton-transfer provider retains maps, reciprocal
  stock histories and explicit loss in legacy projection. [Independent
  review](checks/marked161/README.md) compared 50 prefixes, 45 reverse
  words and 43 rehashed semantic mutations. The RDKit check compared
  1,273 within-cohort pairs. These are structural tests only.
  [All nine jobs](checks/marked161/pr-ci.json) and [direct science](checks/marked161/direct-science.json)
  passed. Main at `f7b264a5ae30d5595d3f9f2f91961368dcb2a54e` has the
  [tested tree](checks/marked161/test-merge.txt). [CI counts](checks/marked161/pr-ci-logs.json)
  · [Merge parents](checks/marked161/merged-tree.txt).
- **V2 and V5.** [#191](https://github.com/femboy2112/SmartChem/pull/191)
  at `e9ea6703d9f0abd0c429a7121671bd32687d1e2a` shares a laboratory
  record across Python, CLI and browser. Three presets use two audited
  worlds. [Browser tests](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/lab/fork-controls/README.md) cover boundary labels,
  draft retention, transfer of both records, a tampered second record and
  mobile overflow. [Decimal reference](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/lab/liquid-control.md) checked both
  pH definitions on 156 sampled liquid states with the recorded totals.
  The doubled-step state error remains an estimate. Parameter uncertainty
  is unknown. The engine cannot infer rates from the formal graph.
  The [aligned workbench](checks/workbench/README.md) at
  `8f4829744fd1d3546e5acf660743e48c37957d83` includes the tested
  series from #194 and is now based on main.
- **V3 and V4.** [#188](https://github.com/femboy2112/SmartChem/pull/188)
  at `196f9bbddc705418de44e55d4f57291b501e47fa` adds
  [Green and Schur checks](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/green.md) and a bounded neutral affine endpoint
  calculation. Those bounds do not extend to the nonlinear lab demos.
  [#193](https://github.com/femboy2112/SmartChem/pull/193) at
  `421a6ce88d7d523088526472744672675ddeadfa` supplies the stand-alone
  [freshwater oxygen interval calculation](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/air/README.md). The 315
  synthetic rectangles check arithmetic, without measured validation.
- **V3 evidence.** [#189](https://github.com/femboy2112/SmartChem/pull/189)
  at `6ab81638f36d5425f3b1e90d91b8727f98bb58df` hardens the
  [study registry](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/science-guard/README.md). [Calcite screen](empirical/README.md)
  · [Oxygen](empirical/oxygen/OXYGEN.md) · [ACT methods and seven source pins](empirical/oxygen/act/ACT.md).
  No new held-out values were scored. The Guidone comparison remains tier W.
  Helm lacks sufficient independent gas and processing records. The ACT
  stability arm lacks a public link between each sample and the pressure
  log, together with equilibration evidence. Replicate counts from the
  compressed-gas arm cannot fill that gap. Secure documented reusable
  inputs without seeing new outcomes. Commit the eligibility, frozen runner,
  controls, thresholds and independent groups before scoring.
- **V4 search.** [#190](https://github.com/femboy2112/SmartChem/pull/190)
  at `ca6cba6859f2ec2bcf4bac90f41dfe3f80122442` adds
  [bounded reuse and observation](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/economy.md). On b9220b5 the
  [joint batch](checks/lab161/marked.txt) passed [108 cases](checks/lab161/marked.xml)
  with zero skips. The [timed comparison](checks/lab161/marked-index.json)
  preserved the result hash and all 463 witnesses at 9,840 attempts. Median
  times were 182.89 ms direct and 16.49 ms indexed. Peak RSS was 21,624 and
  17,652 KiB. With only two attempts the index was slower at 13.17 vs
  12.00 ms. This is workload specific. The [earlier timed trial](checks/series/marked-index.json)
  on 59b833f used 9,840 canonical attempts for 463 ordered witnesses and
  recorded 832.35 ms direct and 81.69 ms indexed medians on this CPU.
  Tiny cases can run slower. Direct evaluation remains the default.
- **V4 and V5 resume.** [#194](https://github.com/femboy2112/SmartChem/pull/194)
  at `182c961cc979992a065f91bf3877f7ccfb06c484` carries portable restart at
  whole-member boundaries. [The ZIP rerun](checks/lab161/roundtrip.txt)
  used the b9220b5 archive with the corrected diagnostic script from
  a1fa40f. The [branch tests](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/ensemble.md) passed 82 cases per interpreter
  on 3.10 and 3.12. The single-writer, private-directory assumption remains.
  [PR science](checks/series161/pr-science.json) and
  [direct science](checks/series161/direct-science.json) both passed. The
  [test merge](checks/series161/test-merge.txt) had the branch tree.
  [PR counts](checks/series161/pr-science-logs.json) and
  [direct counts](checks/series161/direct-science-logs.json) agree on
  1,644 sandbox passes and 79 overlapping designated passes, zero skips
  and four warnings per run. [CI](checks/series161/pr-ci.json) and
  [logs](checks/series161/pr-ci-logs.json) show all nine jobs passed.
  Merged into the workbench branch at `39fb2bd9190709ebbe586be7e862b0a23c9cb18f`.
  There is no cloud dispatcher.
- **V3 follow-up.** [#196](https://github.com/femboy2112/SmartChem/pull/196)
  at `a0f1648b263f00b23c3f9e29287c3b7c347ed4fa` checks complete reference
  outputs and provenance notes. [Mutation evidence](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/integrity/README.md)
  · [PR check](checks/integrity161/pr-science.json) · [Direct science](checks/integrity161/direct-science-logs.json).
  [#197](https://github.com/femboy2112/SmartChem/pull/197) at
  `2caa31d3e270f9091504c596914eeb9810b0ed3e` propagates the actual
  standard-state basis on calcite phase receipts. [Two-mode comparison](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/basis/README.md)
  · [PR check](checks/basis161/pr-science.json) · [Direct science](checks/basis161/direct-science-logs.json).
  The old records require their own runtime. [Matched frames and
  changed receipt fields](checks/combined161/transition.json). Neither
  #165 nor #166 may be closed on the strength of branch-only results.

## Integration order

Check [protection](checks/align/main-protection.json) and current main
before merging. Check the new workbench and #190 against the merged
compiler. #190 is at `ef00f43e03b213bf1a5f33b248667a45da0a82b7`.
The [updated measurement](https://github.com/femboy2112/SmartChem/blob/c52091c1bf1a3f50e03f760b37aa73c10015f24a/docs/research/vitriol/v4-aligned.json) preserved all 463 witnesses.
Refresh #188, #189, #193, #196, #197 and [documentation #192](https://github.com/femboy2112/SmartChem/pull/192)
as needed. Every base change needs renewed
checks. The [first successful PR runs](checks/first-greens.json) apply
only to their own commits. Keep the [superseded runs](checks/superseded.txt)
out of the success counts. Preserve #183 and #184 for the remaining research.
Keep #116 deferred.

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
| RELEASE | BLOCKED | V6 requires its own evidence. Run complete batched core, optional backend, fresh matrix and science on the final candidate and merged main. Confirm reproducibility again at versioned source. |
| REVIEW | PARTIAL | Recheck all adversarial controls on the final combination. Independent implementations here often share declarations and parsers. |

## V6 qualification procedure

Inspect branch rules again. Verify both core versions, four wheel versions,
PySCF and both sandbox jobs on the intended PR head. For scientific and production
changes verify the science receipt on the candidate source as well as the PR.
After merge pin the new main SHA, inspect push CI and run the science workflow
on that same main revision. Record executed tests, optional skips and all
failures. Only a qualified maintenance change can proceed to the version,
golden-file, changelog and reproducible release review. Never reuse trial
artifacts stamped 1.6.0. Stable 2.0 additionally requires the full charter
matrix and genuine independent measurements in the claimed regimes.
