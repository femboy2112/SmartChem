# What does each arrow mean?

Start at **Water** and choose **¹³C-lactate**. In this formal step the
water receives a proton from ¹³C-lactic acid. All three atoms of the
original water appear in hydronium. You can follow either product, even
one that takes no atoms from the name you clicked.

![One complete formal step with both starting molecules and both products](partners.png)

## Control

At 125ed865088f47cdd73fef2890f7779a235f7c70 the
[Chromium check](partners-red.log) caught a misleading shortcut in
**My path**. It joined the two clicked names with a chemical arrow.
In zero-based indices the [map](../../../../../experiments/vitriol/play_e2e.py)
sends water atoms 12–14 to product positions 11–13. Lactate occupies
positions 0–10. The starting and ending counts were correct.

The same revision failed [six typography comparisons](aliases-red.log).
For instance, entering `CH₃COOH` gave an atom count without a match,
even though the display normalized it to the accepted `CH3COOH`.
Four negative controls passed, including the cobalt spelling `CH₃CoOH`.
The [raw run](aliases-red.log.gz) preserves the trailing spaces in
pytest's empty error lines, trimmed in the linked text.

## Recheck

At 4c56dae4e8fb16730fc3ab207ac7fab61068c470 **My path** lists each
complete equation using the checked inputs and outputs in event order.
The [browser run](play.log) traverses the water case both ways and
checks [two successive equations](chain.png) in forward order from
either end and after opening the saved file. The list describes a
hypothetical inventory. It cannot trace identical copies across steps
or establish a physical procedure.

All [288 focused cases](suite.log) passed without skips. They check that aliases and canonical
formulas share typography rules. The input text remains part of the
record. Element case, isotope labels and the two malate choices are
preserved. The discovery code changed, so keep old discovery and path
receipts with their original source version.

Run from the respective checkout with Python 3.12, Playwright and Chromium.
The first block reproduces the failures at the test revision. Copy
[the short browser driver](partnercheck.py) outside the checkout before
switching revisions, then set `driver` to its absolute path.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export TMPDIR="$(mktemp -d)"
mkdir "$TMPDIR/red"
PYTHONPATH=. python -u "$driver"
python -m pytest -p no:cacheprovider -q -rs --tb=short \
  experiments/sandbox_foundation/tests/test_vii_discover.py -k 'subscripted_alias or typography'
```

Retest the repair with the full Playground workflow.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pytest -p no:cacheprovider -rs -q --tb=short \
  experiments/sandbox_foundation/tests/test_vii_{sugar,discover,discover_plan,formula_card,playground}.py
python -u -m experiments.vitriol.play_e2e --screenshots captures
```
