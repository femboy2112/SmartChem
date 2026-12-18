# Repeat the shared-kernel comparison after the metrology repair

The independent [denominator probe](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/metrology/README.md)
invalidated a label in a live comparison even though the earlier
[CI run](../pr197/pull_request-ci-50185605477-logs.json) had succeeded.
A solver total in mol is not a molality. At the original nominal one kg
of input water the solver returned **0.999998494686005 kg** of final
water, in 1.0029635747491912 L of solution. Use each denominator only
for its own quantity. See the retained 1, 2 and 4 kg controls and
separate raw SELECTED_OUTPUT deck. No threshold or old JSON was changed.

The [comparison controls](../kernel-spec.md) also apply to these trees.

| Checkout | Revision |
|---|---|
| merged main | db64c038d0ce705f4f36d0aa2bd28f1e88380ff2 |
| corrected #197 | c966e56b5089f4a9814004dfc2d1c6ec055ba128 |
| signed ledger and corrected #197 | 7b99b0b057b817a66d6346e67206aac09f8ba783 |

[Driver](refresh-frames.sh) and [input](kernel_probe.py). The three
demos plus an independent perturbation halving the first stock give
77 samples per checkout. Each accepted its own fresh pin and each
successor refused every earlier pin. [Twelve refusals and twelve
positive replays](refresh-frames.log). [Complete object differences](frames-repaired.txt)
are from [an independent walk](compare-repaired.py). The change in
the calcite declaration includes transported basis and rate-law
provenance, standard-state verdicts and reference scope. These fields
are part of the model or evidence digests. The corresponding run and
observation identities move as well. Other examples changed only in
source and record pins. Relative to corrected #197 the signed-ledger
checkout changed just those two pins in all four cases. No earlier
record was silently relabeled.

Recount the [raw records](records.zip) with Python 3.12 from this directory.

```bash
mkdir comparison
unzip -q records.zip -d comparison
python compare_frames.py comparison | diff - frame-digests.txt
python compare-repaired.py comparison | diff - frames-repaired.txt
```

The [exact specification and frame digests](frame-digests.txt) agree
across all three trees. This explicitly tests numbers and labels, including
zero signs, independently of the above identity changes. The
[combined checks](green-repaired.log) include an independent signed
channel discriminator, then 296 tests with four SciPy warnings, zero skips.
A [coarse counterflow refusal](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/hostile-green/README.md)
remains. Run the two Green suites, the ten test files listed in the
metrology guide and the three test_vii_restart_* files for the combined
set. The comparison concerns numerical behavior and replay only.
