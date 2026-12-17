# Workbench comparisons and draft preservation

## Reproduce the failures

The [initial Chromium probe](red.txt) used the browser files at
`8bdb7083a9bd1d82df7f2318c32dc93f47d4ba40` with the concurrent core guard
subsequently committed at `e3557f522094f1f4700b998af7f17c62d214d0a4`.
The displayed hashes identify the two records in the probe.

1. Fork Carbonate exchange, change Davies to Ideal and run. The only export
   offered the current record. A portable comparison was unavailable.
2. Change the model back to Davies without running. Replay the Ideal result.
   Replay cleared the baseline and changed the editor back to Ideal.
3. Select Membrane switch, remove the last stage and run. Despite the single
   remaining closed and sealed stage, the displayed template description
   still described selective exchange and gas export.

## Browser checks

The [probe](../../../../../experiments/vitriol/e2e.py) runs a local server.
From the repository root with CPython 3.12, Playwright and Chromium installed,
use a new output directory.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
sha256sum -c docs/research/vitriol/lab/fork-controls/sources.sha256
python -m experiments.vitriol.e2e --out lab-browser-check
```

The [result](green.json) and [HTTP log](green.txt) cover the files in the
manifest over the core guard revision above. See the [desktop comparison](comparison.png)
and [fresh browser profile at 390 px](comparison-mobile.png). The two HTTP
422 responses are intentional negative controls for a forged baseline and
a forged standalone record. Other controls include a changed pin, exchanged
roles, an extra member and the one MiB input cap. After a failed second
replay the original record and unsaved integrator edit must both survive.
After a valid comparison import the two recorded byte strings must survive
re-export. These are local browser and replay observations. The physical
claims of each record stay unchanged.

## Use and limits

**Replay** checks the current record in place. **Export** downloads that
record alone. **Export comparison** downloads the following browser file
when both runs share a system.

```text
["vitriol-comparison/1", ["current", digest, record_text], ["baseline", digest, record_text]]
```

The entire UTF-8 file must fit in one MiB. **Import** replays both records
in order with the usual per-job limits. It checks the two record digests,
system and source before replacing the view. Each digest comes from the
nested record’s verification receipt. It identifies content. A person who
can replace both records can also replace their digests. Retain the original
digests separately to check the intended pair and its order. The file saves
completed records only. Unsaved edits, selected traces and the slider
position stay local. Individual recordings retain the ordinary CLI format.

## Screen resize control

A [repeat of the browser test](resize-failure.txt) exposed a transient
horizontal scrollbar while resizing the calcite chart. To isolate the
layout race, Chromium loaded the earlier exported calcite result locally,
with no numerical recomputation. A separate UI probe repeatedly set a
1390 × 1000 viewport, waited until the plot's SVG width attribute matched
the plot's client width, then switched to 390 × 844. Each row reports the
iteration followed by two snapshots, immediately after resizing and after
the SVG width updated. Each snapshot contains the document scroll width,
viewport width, plot client width and SVG width attribute in CSS pixels.

The [earlier rendering](resize-before.txt) exceeded the viewport in 15 of
20 immediate snapshots. An SVG view box and CSS width cap now fit the
previous drawing into the new container while layout catches up. The
[repeated sample](resize-after.txt) had zero overflows in 20 attempts.
Timing depends on the host. The full browser probe still asserts the
original viewport limit without waiting for a second layout.
