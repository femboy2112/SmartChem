# Composer and sampled pH checks

The [composer controls](scope.md) at `c806c05` followed an [absent route](red.txt) on `371aadfb33bee475a95364fec6af93caa3faf29a`. The [aqueous controls](acidity-controls.md) were frozen at `71955ee`. These are research checkout browser checks with real loopback workers. They leave the empirical and release gates open.

## Reconstruct the local test tree

Run the following commands in a disposable checkout containing these commits. The browser changes did not replace the server or numerical kernel. Use an environment with NumPy 2.5.5, SciPy 1.18.1, Playwright 1.66.0 and Chromium 156.0.8078.79. Recorded runs used Linux x86-64 and CPython 3.12.14.

```bash
git switch --detach e198b296d3c62379f11c3937c4ade576bd83cbd0
git restore -s 6446ed2412c7784921acaa9890ee4b687c136c09 --worktree -- experiments/vitriol/aqueous_certificate.py
git restore -s c2120aadf65918ebb3899c1966c3aae60ce25909 --worktree -- experiments/vitriol/{field_e2e.py,world_e2e.py,web/field.js,web/field.css,web/field.html,web/create.html,web/create.js,web/create.css}
OPENBLAS_NUM_THREADS=1 python -u -m experiments.vitriol.field_e2e --screenshots /tmp/field-acidity
OPENBLAS_NUM_THREADS=1 python -u -m experiments.vitriol.world_e2e --screenshots /tmp/composer4
```

The [final composer run](world-final.txt) and [full spatial run](acidity-run.txt) passed on this composition. These receipts precede any later integration, hosted CI or distribution checks.

### Draft and transfer

* [Initial editor run](initial.txt) over `88e8ccb` produced records for a new dilute three-cell Davies exchange system and a sealed calcite investigation. These identities predate the stricter world parser and solver response binding.
* The [first precision probe](metadata-red.txt) expected a file upload body in Chromium request metadata. The body was absent there. The revised probe observes the original bytes in a subclass of the HTTP handler before normal worker dispatch. It compares those bytes against the supplied file. The [rerun](world-run.txt) recorded 30,796 bytes and a precision refusal, with no replacement of the preceding record. It used `d3279bb` for the editor and probe and `f14c8fd` for the spatial handoff on the server above.
* Imported world bytes remain unopened until worker replay. The controls check that removing a required input or duplicating a material-location pair prevents execution, that cancellation preserves a prior result, that an altered verification or child field fails despite a new digest, and that a forged transferred child fails in the viewer. Both native exports must equal the corresponding child bytes. A different, genuinely valid record still requires an independent expected identity to distinguish substitution.

### Spatial precision and pH

The existing paint field rounded a [typed amount](field-precision-red.txt) from 0.0100000000000000001 mol to 0.01 mol. The numerical guard at `f14c8fd` initially reached valve checkboxes as well. This [blocked execution](boolean-red.txt) of the six-cell draft. The selector at `4b8bafa` restricts the guard to numerical inputs. The [full spatial probe](acidity-run.txt) includes the corrected switch, raw-token tests, replay, rotation through samples and both aqueous checks.

The [recorded specifications and numerical summaries](acidity-values.json) are extracts. Recreate full certificates with `instrument.run(spec)` and `aqueous_certificate.certificate(spec, record)` from `experiments.vitriol` in the test tree. Each measured browser export matched the HTTP result and separate Python recomputation. Both used 0.012 mol analytical acid at cell 0. The only difference in specification was the activity law.

| Activity law | Max conditional upper value (pH) | Max propagated upper value (pH) |
| --- | ---: | ---: |
| Ideal | 4.342950565882536e-10 | 4.342946986367992e-7 |
| Davies | 4.673772567984027e-10 | 4.6737675911005106e-7 |

The conditional threshold of 1e-8 pH applies at **reported** totals. There is no prescribed propagated tolerance. The two-scope test intercepted one response with a real diagnostic computed in the test process with one permitted transport product. Only the propagated reference became incomplete. A separate interception submitted a valid certificate for the other activity law. The page rejected the mismatch. Neither control changed server limits. The actual checks also covered cancellation, both sides of a valve switch, changing the selected cell and the two pH conventions.

The tests exercise the shared implementation in multiple processes on one host. They cannot establish a model's physical fidelity, continuous-time accuracy or transfer across installations. The next portability discriminator is independent browser export and replay under separately installed, pinned numerical environments.
