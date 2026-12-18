# Integration checkpoint · 17 December 2026

The [GitHub snapshot](snapshot.json) pins observation time, main, exact
branch heads, merge state, job IDs and links. Use it as history. Read GitHub
again for any merge decision. The source-only [preview](https://github.com/femboy2112/SmartChem/tree/c52091c1bf1a3f50e03f760b37aa73c10015f24a)
is runnable. Integrate its work through the feature PRs, leaving its evidence
and old research records available at their original commits.

## Release completed

[1.6.1](https://github.com/femboy2112/SmartChem/releases/tag/v1.6.1)
at 14dfec8 passed PR and merged checks. [Publication receipts](../versioned/README.md#published-161)
include four verified assets, optional skips and a fresh install from the
public wheel. Keep the tag fixed. Leave the single-use attachment branch
out of main. No PyPI publication.

## Next integration decision

1. [#187](https://github.com/femboy2112/SmartChem/pull/187) is on main at
   `f7b264a5ae30d5595d3f9f2f91961368dcb2a54e`. [Merged science](../marked161/merged-science.json)
   passed [79 designated and 1,562 sandbox cases](../marked161/merged-science-logs.json).
   Complete the [push CI](https://github.com/femboy2112/SmartChem/actions/runs/50116425338)
   audit. The original [nine PR checks](../marked161/pr-ci.json) passed.
2. [#191](https://github.com/femboy2112/SmartChem/pull/191) at
   `8f4829744fd1d3546e5acf660743e48c37957d83` includes #194. Review
   [current CI](https://github.com/femboy2112/SmartChem/actions/runs/50116796113).
   Both [test-merge science](../workbench/pr-science.json) and
   [direct science](../workbench/direct-science.json) passed with
   [1,644 sandbox and 79 designated cases](../workbench/pr-science-logs.json).
   See [fresh archive and browser checks](../workbench/README.md).
   The [pre-series CI](../lab161/pr-ci.json) is historical.
3. When the target and head are unchanged, the required checks are green
   on the exact head and no governance or review gate remains, use a normal
   merge pinned to the expected head. Fetch the resulting main. Compare
   its tree to the reviewed test merge and run science on that main SHA.
   Check push CI and science on that revision. Append receipts to the ledger.
   If main moves first, refresh by a normal merge and recompute the gates.

From the preview root, with authenticated GitHub CLI access, these
read-only checks fail until the exact recorded jobs complete successfully.

```bash
git fetch origin main
gh pr view 191 --json headRefOid,baseRefName,mergeStateStatus,isDraft,reviewDecision
gh pr checks 191
audit=docs/research/vitriol/checks/hosted.py
python "$audit" ci 50116425338 f7b264a5ae30d5595d3f9f2f91961368dcb2a54e push main
python "$audit" ci 50116796113 8f4829744fd1d3546e5acf660743e48c37957d83 pull_request vitriol/lab
```

Compare the checkout SHA in each Actions log with the checked tree.
The script audits job metadata and required steps. It cannot inspect
scientific correctness or substitute for the counts in the logs.

## Remaining branches

- [#190](https://github.com/femboy2112/SmartChem/pull/190) and
  [#192](https://github.com/femboy2112/SmartChem/pull/192) were refreshed
  against f7b264a. [Observer science](../economy161/direct-science.json)
  passed. [Search benchmark](https://github.com/femboy2112/SmartChem/blob/f027b64b702bf28d19d58ee97946765b23644daf/docs/research/vitriol/v4-aligned.json).
  The docs PR updates the 1.6.0 links in the release README. Update
  branch coordinates and receipts again as features land.
- [#196](https://github.com/femboy2112/SmartChem/pull/196) passed
  [CI](../integrity161/pr-ci.json) and [direct science](../integrity161/direct-science.json)
  on the 14dfec8 base. [#197](https://github.com/femboy2112/SmartChem/pull/197)
  passed [direct science](../basis161/direct-science.json) on that base.
  Repeat on the current base before merging and before closing #166 or
  #165. [Combined run](../combined161/README.md) checked both changes
  with all other experimental branches. The basis change rotates
  provenance. Reissue current examples after integration and keep
  previous records with their original source.
- Refresh the earlier [#188](https://github.com/femboy2112/SmartChem/pull/188),
  [#189](https://github.com/femboy2112/SmartChem/pull/189) and
  [#193](https://github.com/femboy2112/SmartChem/pull/193) with current
  main and rerun exact CI and science. Preserve the stronger reference
  checks, registry ancestry and source pins. Earlier passing jobs cannot
  qualify a changed base.
- **2.0-alpha remains blocked.** The [ACT screening](../../empirical/oxygen/act/ACT.md)
  needs sample-linked, independently eligible measurement records.
  Do not score exposed tables as blind or substitute a solver, synthetic
  recovery or tier-W result. [Full gate matrix](../../STATUS.md#stable-acceptance-matrix).
