# Reference, inventory and replay checks after #196

The [updated basis](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/metrology/scales/README.md) and
[coupled guards](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/index-guard/README.md) repair independent
counterexamples. This is software verification. None of these trials
tested the model against a hidden measurement.

| Head | Local coverage |
|---|---|
| e7741341e18e685af81294154412469ab7681726 | [312 cases](e774134-verify.log), after an [interrupted run](e774134-interrupted.log). |
| 8b7e40c35dc1b5695a87037fcc9b6bdcda49d75a | [377 cases](green-full.log) on the combined index and metrology code before the guard merge. |
| ae9179da245385c17a87a91dbea0ceb64e76efa8 | #197 over main. [88 designated](ae9179d-designated.log) with [JUnit](ae9179d-designated.xml). |
| 27a5ada67fad2dcd820e0ae5fbbddacd9a6a636d | #188 includes #197. [88 designated and 122 focused](27a5ada.log). [Designated JUnit](27a5ada-designated.xml). |
| e2a60b515c545d40ee15126cef66d2f0d26c9c32 | #200 includes #188. [88 designated and 136 focused](e2a60b5.log). [Designated JUnit](e2a60b5-designated.xml). |

Use [refresh-kernel.sh](refresh-kernel.sh) for the first two rows and
[verify-overlay.sh](verify-overlay.sh) with a writable output prefix
for the last two. At ae9179d run only the designated block. Use the same
Python 3.12 scientific environment as the main runs. The four warnings
in the designated lane are from the open calcite kinetic-scale control.
Counts overlap. There were zero skips on these completed local runs.

## Historical frames

[Driver](guard-frames.sh), [inputs and replay](../metrology/kernel_probe.py),
[16 records](records.zip), [terminal transcript](guard-frames.log).
In the driver's order use clean checkouts of merged main, #197, #188
and the complete preview at the four exact hashes in [compare.py](compare.py).
The original shell scripts include the workstation paths. Set them to
your own checkouts and a fresh output directory before repeating.

All four sets reproduced the exact [earlier spec and frame digests](../metrology/frame-digests.txt),
77 samples per checkout. Each replayed four records with its supplied
pins. The successors refused all 24 attempts with older records.
[Complete field changes](comparison.txt) include changed calcite evidence
between main and #197. The #188 and preview changes affect only the two
verification fields in these examples. Recount from this directory.

```bash
python compare.py | diff - comparison.txt
```

## Simple mode

[298 focused checks](dadd264-focus.log) and [46 warm requests](dadd264-warm.log)
on dadd264710e212eaf0381170d3c2840c2dd1821a exercise both path directions.
Run the six test_vii files for discover, discover_plan, formula_card,
playground, sugar and warm_play together with test_vitriol_server.py, then
`python -m experiments.vitriol.play_e2e --warm-play`.

The [three files](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/playground/examples/README.md) were rebuilt
from the original declarations after changes to their dependencies.
[Old pins refused](change-starters.log). The [full comparison](starter-diff.log)
shows only proof source and verification pins changed. Run
[compare-starters.py](compare-starters.py) with the original and new
example directories from 1eaf2a4 and c08cc11 respectively.
