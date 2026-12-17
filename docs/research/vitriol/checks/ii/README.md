# VITRIOL II integration record

The baseline for this round was f7b264a5ae30d5595d3f9f2f91961368dcb2a54e.
The [continuation](../../../OPERATION_VITRIOL_II_2_STABLE_3_BETA.md)
at 15729f34f3dcf14b93f4f31ea1ca541a284b3b89 defines acceptance.

[PR #191](https://github.com/femboy2112/SmartChem/pull/191) landed at
[af3590c](pr191/merged.txt). The tested merge checkout, head and merged
main have tree e964ab0a52cbf6942d97971d4b44e5de203707a7. The
[main science run](main-af3590c/workflow_dispatch-science-50183468498-logs.json)
has 1,644 sandbox and 79 overlapping designated checks, no skips, four
SciPy warnings. CI jobs have distinct dependency profiles and skips. See
the [job extracts](pr191/pull_request-ci-50116796113-logs.json).
Each numbered directory holds point-in-time checks for its recorded source.
For a PR compare both commits and the two tree hashes in each trees file.
Earlier checks on #190, #192 and #197 predate the new lab base.

## Probes before convergence

- [#189 and #196](evidence-tests.txt) passed 75 targeted tests together.
  The former guards historical outcomes. The latter includes the former
  by ancestry and binds additional reference serializations and provenance.
  The combined [direct](pr196/workflow_dispatch-science-50183616419-logs.json)
  and [merge](pr196/pull_request-science-50183627978-logs.json) science checks
  each passed 1,681 sandbox and 88 overlapping designated tests.
- [#197](basis-tests.txt) passed 145 focused tests.
  [#188 with #197](green-basis-tests.txt) passed 231. Four warnings each.
  [Criteria](kernel-spec.md), [record pins](https://github.com/femboy2112/SmartChem/blob/2728f7ec8a24e4e56cb6c8edb9c669c494696346/docs/research/vitriol/checks/ii/kernel_probe.log) and
  [field-by-field comparison](compare.txt) cover all 77 sampled frames.
  No amount, pH, time, phase or per-frame numeric output changed. The
  updated calcite source domain, unit labels, provenance, standard state
  and dependent identities explain the other changes. All cross-source
  attempts with retained pins failed. No relabelling of older experiments.
- [#190](economy-tests.txt), [#193](air-tests.txt) and
  [#199](provider-updated.txt) passed 108, 34 and 116 focused checks
  respectively. The [compiler workflow](https://github.com/femboy2112/SmartChem/blob/2728f7ec8a24e4e56cb6c8edb9c669c494696346/docs/research/vitriol/checks/ii/provider-e2e.log) used the
  385931b instrument overlay, a8dbf26 field and d948a9a provider on
  the preceding preview, with real Chromium. The 422 responses are
  missing stock and a forged round-trip flag.
- [Tracer bounds route](https://github.com/femboy2112/SmartChem/blob/2728f7ec8a24e4e56cb6c8edb9c669c494696346/docs/research/vitriol/checks/ii/bounds-route.log) passed after [initial
  refusal](https://github.com/femboy2112/SmartChem/blob/2728f7ec8a24e4e56cb6c8edb9c669c494696346/docs/research/vitriol/checks/ii/bounds-route-red.log). Scientific scope and costs appear
  in the [switched enclosure report](https://github.com/femboy2112/SmartChem/blob/2728f7ec8a24e4e56cb6c8edb9c669c494696346/docs/research/vitriol/trajectory/field.md).

To repeat the comparison use a fresh directory as RECEIPTS, one checkout
per commit in the listed order, the identical Python 3.12 environment,
OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1. From each checkout run
`python - < path/to/kernel_probe.py` once. Finally run
`python path/to/compare.py "$RECEIPTS"`. These diagnostics concern the
three specific trees af3590c, 3237f13 and 7a40676. Different source or
dependency versions require new receipts. The earlier full [release
evidence](../versioned/README.md) applies only to 1.6.1.
