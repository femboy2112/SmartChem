# Transfer a formal acetic acid input to a world draft

Run from a source checkout. The bridge admits one fixed graph relation,
acetic acid plus water yielding acetate and hydronium. Its atom map is a
witness for the specified localized bonds and explicit-H ordering. Equivalent
hydrogens and resonance choices preclude inferring a unique physical history.
All phases are unknown on the formal side.

```python
from experiments.vitriol import bridge, core, world

request = bridge.example()
request["stock"].update(at=2, amount=6, unit="mmol")
record = bridge.run(request)
assert record["decision"] == "ADMITTED"
print(record["projection"])
pin = record["verification"]["record_sha256"]
saved = core.encode(record)
fresh = bridge.replay(world.decode(saved), expected_sha256=pin)
assert world.check(fresh["world"]).report() == fresh["admission"]

request["operation"] = "infer_rates"
denial = bridge.run(request)
assert denial["decision"] == "NO_MODEL" and denial["world"] is None
```

For a two-liquid declaration, set `request["world"] = world.example("exchange")`
and `request["stock"]["at"] = "A"` before the first run. For acetate use a
zero-based row-major cell index. Always validate untrusted JSON bytes with
`world.decode`. Keep a separate trusted pin when binding an earlier record.
Without one, replay establishes consistency under the current sources only.

The Principia interface requires one of each input jointly and accepts up to
10,000 total copies. Unused inputs survive the formal step. The stock editor
sets a positive mol, mmol or umol amount independently of copy counts. The
original declaration must already pass admission. Only its selected acid
row changes or is added. The receipt includes any prior row, the exact
molar amount as a rational, and the signed binary64 conversion error.
The bridge compares the unlabelled neutral marked input with the registry
using the declared SMILES, molecular composition, charge and legacy
constitution. The existing labelled lactic acid provider cannot supply it.

The target is analytical acetate total A in the grid or HAc input in
exchange. Water is implicit and products are omitted. The map supplies
no rate, mechanism, yield, equilibrium constant, feasibility evidence
or observations. The bridge performs no solve. A later explicit
`world.run(fresh["world"])` uses the independently selected physical model,
subject to that model's checks. A successful admission does not guarantee
a successful solve.

## Reproduce the checks

The [controls](controls.md) were frozen at `0b31455` before implementation.
[Local output](checks.txt) identifies the tested worktree commit, file
digests, interpreters and optional RDKit version. Run the pytest command
once per environment. RDKit independently reconstructs all four atom and
bond tables, transports charges and compares edits across the 55 unordered
pairs. The script checks a supplied witness. Its agreement provides no
empirical qualification or independent discovery of the mapping.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pytest -q -s -p no:cacheprovider experiments/sandbox_foundation/tests/test_vii_bridge.py
PYTHONPATH=. python docs/research/vitriol/bridge/reference.py
```

The [stock admission controls](../child-bindings/stock-guard/README.md) cover declaration substitution and projection damage in the two world admissions.
