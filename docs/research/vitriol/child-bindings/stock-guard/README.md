# Binding the submitted inventory through admission

Changing the acid stock must leave the bicarbonate at cell 11 alone.
At 88ab02f6756de9ab91bedc06da871156943f752c a faulty internal handoff
halved that input and the draft still passed. In one case a subsequent
clean replay even accepted the resulting record with its own pin.
The first admission had mutated the request before the bridge hashed it.
[Original probe](before.txt) and [repeat after repair](after.txt)
use the [same fault injection](probe.py) for both calls.

[Acceptance controls](controls.md) and [regression tests](../../../../../experiments/sandbox_foundation/tests/test_vii_stock_guard.py)
cover the bridge, direct compilation and direct world execution. In the
[initial run](red.txt) at 02b2b807fc719cdaa21d9f7d44e34d1adeed20ca,
21 faults escaped and the positive control passed.
67b6f9202d6ba42aa11ecd07e4fb01bb8582025e bound the request and declarations,
but [one earlier test](retest.txt) caught a lost schema-stage label for
a nonfinite input. The [second challenge](partial-red.txt) at
9b3f229bd71a947881544f57ef4d0421927d7b2d exposed six more substitutions
where only the returned plan changed.

At 129d89e99c80f91ffc6e79df15f9d951d6484b64 both world admissions
receive independent snapshots. The submitted bytes must match the
returned declaration and the delegated input on return. A private
digest binds the native specification, stock bindings, quantities and
geometry to the plan across that handoff. The bridge compares the
entire request with its original bytes before issuing a record.
The public record structure is unchanged. Source hashes change,
so retain prior records with their original source revision.

These checks cover substitutions and accidental mutation during
delegation. A private digest cannot authenticate an untrusted process
or detect a common defect inside the planner that produced it. The
[RDKit graph replay](atoms.txt) checks the existing formal map only.
No physical or empirical claim follows.

## Local reproduction

[Environment and hashes](environment.txt) · [138 tests passed, zero skips](final.txt).
Run from the checkout root with the receipts present. For the original
probe, save its absolute path and pipe the script into Python from
a clean source archive at 88ab02f.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
d=docs/research/vitriol/child-bindings/stock-guard
t=experiments/sandbox_foundation/tests
python - < "$d/probe.py"
python -m pytest -p no:cacheprovider -q --tb=short -rs "$t"/test_vii_{stock_guard,bridge,stock_interface,child_bindings,world,world_hostile}.py
PYTHONPATH=. python docs/research/vitriol/bridge/reference.py
```
