# Post-merge V0 checks

Merged [#186](https://github.com/femboy2112/SmartChem/pull/186) at
`779337cc65cc06e22c1f51daa4df72d40d72c51f`.
The [merge](../align/merged-tree.txt), [PR checkout and head](../regression/v0-merge-tree.txt)
have identical trees. The [CI audit](../align/pr-ci.json) and [job extracts](../align/ci-logs.json)
cover 9 successful jobs. Core 3.10 and 3.12 each recorded 8,284 passes and
88 skips. PySCF had 8,325 passes and 51 skips including slow and optional
coverage. The two standard sandbox lanes each recorded 1,516 passes and
11 skips. The separate hash-locked solver workflow ran without skips.
[Pre-merge science](../align/pr-science.json) · [Direct dispatch](../align/direct-science.json).

On the merge, [243 focused tests](main779-focus.txt) passed without skips.
Use the final 12-file command in the [V0 dossier](../../v0/README.md) and add
`tests/test_cli_json.py tests/test_v1_0_version_transition.py tests/test_v0_9_5_release_invariants.py`.
All six CLI cases emitted the [expected content](check-main779-goldens.json)
before version work. The [115 archived differences](drift.txt) were byte
identical to the previous coordination controls. Against b4209dd the live
SHA-256 of compact sorted JSON excluding timings and receipts remained
`3919bd48067d489468080e860750c17f24a2ff718c1bb522a6ec9ed5508cdcde`.
The [archive check](../../v0/fingerprint.json) still exits nonzero.

Two clean exports of the merged source matched byte for byte including both
manifests. [Hashes](trial-SHA256SUMS) · [Eight fresh installs](install_matrix.json)
· [Installed replay](main779-wheel.txt). Use the V0 dossier commands at
the merge commit for the trial. The unversioned trial still reports 1.6.0.
It cannot be substituted for any published artifact.
