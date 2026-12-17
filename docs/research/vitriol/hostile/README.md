# Independent review of world admission and child authority

The [scope](SCOPE.md) was frozen at
`9c88e952cb7eae0aa3a362940f0fdd0abb8cf3c8` on the detached
`e63d7b849e72508b0ebf4ad0ae51a48a61710f40` baseline. The
[one-cell controls](../../../../experiments/sandbox_foundation/tests/test_vii_world_hostile.py)
at `dc8eb04ea1267d1b687d2bc5746bf7b420164201` produced
[five failures and twelve passes](red.txt). Two distinct causes emerged.

1. **Rounding before admission.** The worker decoded a JSON number to
   binary64 before checking its decimal magnitude. Values just beyond
   both inventory bounds, plus an unsupported temperature, reached the
   boundary and were admitted. Changing 1.0 mmol to 1.000000000000000001
   in an exported world also passed pinned replay. [Raw probe](first.txt).
   The worker now compares decimal magnitudes before lowering. Equal values
   with redundant zeros stay valid. Python floats already rounded before
   calling the API cannot preserve lost digits. Use `world.decode(raw)`
   on imported bytes, never pre-round in the caller or browser.
2. **Dispatch error.** A test double returned an internally consistent
   2 mmol native record to the 1 mmol request. [The old solver decision](wrong-child.txt)
   passed and the same faulty dispatcher could replay the result. The
   unmodified trusted replay already rejected the mismatch. This is an
   integration fault test. The test does not model an attacker changing
   trusted Python code. The new check binds the returned child to the
   pre-dispatch input and requires matching scope, source and digest.

[Retest](retest.txt) used a clean export of
`e198b296d3c62379f11c3937c4ade576bd83cbd0` with only the independent test
file copied from the earlier test commit. These cases do not invoke the
thermal or aqueous certificate subcommands. No overlay modules were needed.
The test covers worker dispatch, numerical declaration and replay authority.
Physical accuracy, empirical validation and behavior of a browser that
parses decimal tokens before transmission are separate questions.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
T=experiments/sandbox_foundation/tests/test_vii_world_hostile.py
D="$(mktemp -d)"
git archive e198b296d3c62379f11c3937c4ade576bd83cbd0 smartchem experiments pyproject.toml | tar -x -C "$D"
cp "$T" "$D/$T"
cd "$D"
python -m pytest -p no:cacheprovider -q -rs --tb=short "$T" experiments/sandbox_foundation/tests/test_vii_world.py
```

The combined retest passed all 50 cases with no skips. The earlier failure
log omits trailing padding from three pytest separator lines. Its original
SHA-256 was `e699899afc268425c3197f7c45d6fd94a1e6fb0c991144c69a420e1cfb33baa6`.
