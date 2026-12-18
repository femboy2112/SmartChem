# Build and replay a world

The Python API and the local CLI compile a `vitriol-world/1` declaration into one
existing solver. Use Python 3.12 in a checkout with `python -m pip install -e .`.
The following changed experiment uses 8 mmol at cell 0 with the connecting
valve closed for three steps. It opens in the second stage. The saved record
contains the entire native experiment, including all samples.

```bash
python -m experiments.vitriol world-catalog > catalog.json
python -m experiments.vitriol world-example acetate > base.json
python - <<'PY'
from experiments.vitriol import world, core
from pathlib import Path

w = world.decode(Path("base.json").read_bytes())
w["inventory"][0].update(amount=8, unit="mmol")
w["schedule"][0]["steps"] = 3
decision = world.check(w)
assert decision.accepted, decision.report()
Path("trial.json").write_bytes(core.encode(w))
PY
python -m experiments.vitriol world-check trial.json
python -m experiments.vitriol world-run trial.json > record.json
pin=$(python -c 'import json; print(json.load(open("record.json"))["verification"]["record_sha256"])')
python -m experiments.vitriol world-replay record.json --pin "$pin" > replay.json
cmp record.json replay.json
python -m experiments.vitriol world-open record.json --pin "$pin" > native.json
```

On a subsequent visit, use the pin retained separately at creation.
Recomputing the pin from an untrusted file cannot detect a valid substitution.
Opening a world requires replay and returns its native record. In Python,
`world.compile_spec(w)` returns the projected input, `world.run(w)` the complete
record, and `world.replay(record, expected_sha256=pin)` verifies it. Use
`world.decode(raw_bytes)` at import. An ordinary JSON reader can silently
round a number near an eligibility threshold or discard duplicate keys.

## Admitted families

* `exchange` and `calcite` compile named compartment stocks into vessel
  experiments. Check the catalog for the exact model, material and phase
  bindings. A formula match alone never grants admission.
* `tracer` uses the illustrative linear transport and reaction law.
  `acetate` uses sealed equal-volume exchange and instantaneous local
  equilibrium with total acetate and inorganic carbon plus equimolar sodium.
  Both grids number cells from zero in row-major order. Changing the grid
  also requires changing the boundary arrays, walls, valve edges and stocks.
* Each inventory row names one registered material, one location, a number
  and one of `mol`, `mmol` or `umol`. Specify stocks once per location and
  material. The receipt preserves the declared unit and the error of
  projection to binary64 moles. The optional square-cell geometry
  parameterization derives volume and conductance from SI dimensions and
  diffusivities. See `experiments/vitriol/geometry.py`.
* Admission checks the declaration. Solving may still fail. No provider can
  insert an executable law. The result is MODELED, parameter uncertainty
  remains UNKNOWN and the empirical lane remains UNVERIFIED. A different
  source pin requires the originating checkout for historical replay.

See [acceptance](CRITERIA.md), [independent challenges](../hostile/SCOPE.md),
[isolated tests](world-compiler.txt) and [CLI transcript](world-usage.txt)
on f9c2621c333143cab2301c34b755e653a24df25e.
