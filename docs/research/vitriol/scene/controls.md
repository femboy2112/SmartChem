# Scene browser runs

Scope is local Chromium, 1390 × 980 and 390 × 844 CSS pixels. The phone layout uses a fresh browser context as well as resizing an existing page. These are development checkout controls. They cannot establish a packaged release, cross-machine portability, empirical accuracy, spatial convergence or interrupted solver recovery.

## Coordinates

[Baseline](scope.md) at `1b038a916ee4e58062e22c0d752bfea1046fe9cd` records the absent scene on `0e2a1635f341e573b4dbaa9bacab1119d1bfe3b0`. The first [test failure](csp-red.txt) was a test harness attempt to evaluate a string under the workbench Content Security Policy, during development with the uncommitted field implementation. The probe switched to checking the range control. No policy change was needed.

The [first complete run](initial.txt) used UI `6e61fc15db1e7432f00f4b20e9992b242b8d2aa7` with routes `6f680f6` and field `a8dbf26`. It exposed a separate issue during review. The aqueous receipt inherited tracer model descriptions, corrected at `385931b`. Those earlier aqueous identities are superseded.

For the [focus and reverse traversal run](focus.txt) use `26fe4316b2d7afb74eed16e1da21167a818e8c33` and for the [contrast run](contrast.txt) use `c824b4f109ba3dd73673a45d671a960e8d773f01`. Both used the same kernel and route overlays. The following commands reconstruct these local compositions in a disposable checkout of the chosen browser commit.

```bash
git restore --source=385931bdebf54bf31c5a85ab6a961ea1750cecad --worktree -- experiments/vitriol/{__main__,worker,instrument,server}.py experiments/vitriol/web/{index.html,app.js,style.css}
git restore --source=a8dbf2666492dda626db02a38aa72af23f680071 --worktree -- experiments/vitriol/field.py
git restore --source=d948a9afa686ed065eeced13c2cd6983ba0dad8b --worktree -- experiments/vitriol_provider*.py
OPENBLAS_NUM_THREADS=1 python -u -m experiments.vitriol.field_e2e --screenshots /tmp/scene
```

The Linux x86-64 environment used CPython 3.12.14, NumPy 2.5.5, SciPy 1.18.1, Playwright 1.66.0 and Chromium 156.0.8078.79. The browser process used local HTTP. Each run exercised export, notebook storage, fork, comparison, replay and cancellation. Refused results include altered amounts with recomputed hashes, a row-wrap wall, an unsupported model, stale source metadata, duplicate fields and an oversized file. Replacing the notebook entry by a different valid experiment failed its stored identity check. Controls compare the worker bytes with the Python API on the same host and implementation. Independent numerical controls are a separate requirement.

## Specific discriminators

* Two tracer projections across nine frames on six cells and one pH projection across fourteen frames on twelve cells exercise 276 cell values and 364 face states in reverse chronological order. Each pass checks both the three-significant-digit cell label and the unrounded value in the title. The end and start of adjacent stages share a time. Signed A flux across the valve goes from zero to negative at this switch.
* An initial desktop-to-phone resize left the last column outside the map viewport. The responsive width now uses CSS cell minima. The probe checks both the map and the document at 390 pixels. An eight-column scene can deliberately scroll inside the map.
* At a normalized heat value of 0.56 the initial palette used RGB (8, 37, 54) on (36, 148, 141), a text contrast ratio of 4.29. The correction selects black or white with the larger luminance ratio. Their product is 21, giving a minimum selected ratio of √21. The test reads rendered foreground and background colors and requires at least 4.5 on these cells. It also tests keyboard focus after a reaction edit. This is a limited accessibility probe.
* Three slider passes over fourteen tracer frames gave nearest-rank median and 95th percentile of 13.9 and 41.0 ms initially, 16.5 and 42.7 ms with persistent cell buttons, and 4.8 and 9.8 ms on the final contrast pass. Other jobs ran concurrently. The slower sample and substantial process variability preclude a speedup claim. Native grid focus and stable element identity motivate keeping the buttons. These timings stop at forced synchronous layout and exclude the solve and display compositor.

Next discriminators include recovery from process interruption before the trajectory completes and a second independently installed browser environment. No scientific or release gate is closed by these UI checks alone.

## Optional bound and replay

The [bound registration](bound-controls.md) at `6a375d4` preceded the UI change. The [combined browser run](bound-run.txt) used the four changed editor and test files from `a7eaa8a5f5625c4bba3cb9f54c20c64b46d3dd25` in a detached worktree of `2e6a4f4d123bde5688c895db3a6e7b1c5fdfb4cd`. Reproduce there with the same environment as above.

```bash
git restore --source=a7eaa8a5f5625c4bba3cb9f54c20c64b46d3dd25 --worktree -- experiments/vitriol/field_e2e.py experiments/vitriol/web/field.{js,css,html}
OPENBLAS_NUM_THREADS=1 python -u -m experiments.vitriol.field_e2e --screenshots /tmp/scene5
```

The live worker check used the six-cell switched tracer. The browser exported a separate 5,862-byte certificate equal to the HTTP response and direct Python recomputation. Each of the nine sampled bounds matched. The largest numerical inventory upper bound was 4.59985556703137e-6 mol. No tolerance was selected. This result covers only sampled amounts for the declared finite-volume equations. Editing expires the check. Cancellation and the aqueous model exclusions are distinct controls.

Two browser-only failure controls use intercepted responses. One supplies a valid certificate for the wrong experiment. Another uses a real diagnostic produced in the test process by temporarily lowering the multiplication budget to one. Neither can authorize a bound in the page. The actual worker limits stay unchanged.

The [input](custom-tracer.json) independently entered through the CLI reproduced both the browser record and [certificate](custom-tracer-bound.json) identifiers. Copy the input into the pinned checkout and run

```bash
python -m experiments.vitriol field-run custom-tracer.json > record.json
python -m experiments.vitriol field-bound record.json --pin e45b7980576f318b381fbdc997ec26d7038c289b40a9e12316199270a850db0e > bound.json
sha256sum record.json bound.json
```

The observed file digests include the CLI newline.

```text
b200fdb7a82de2dfec08819b38711b352cb6b30209600563028ffe17b7428e09  record.json
0fc1d7fe6ae18a447a1b9d5e9ceb15419fc4853794f9f2d46e6af41d7fe5d6da  bound.json
```

As with other research previews, changing sources may invalidate prior receipts. Re-executing the input on a different checkout creates a new experiment.
