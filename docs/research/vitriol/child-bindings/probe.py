"""Run at the review target and after repair with PYTHONPATH=."""

from copy import deepcopy
from unittest.mock import patch

from experiments.vitriol import (
    aqueous_certificate,
    core,
    field,
    geometry,
    instrument,
    world,
)


def mismatch(label, module, delegate, given, other):
    with patch.object(delegate, "run", side_effect=lambda _: deepcopy(other)):
        try:
            result = module.run(given)
        except ValueError as error:
            print(label, "refused", error, flush=True)
            return
        child = result.get("record", result)
        cell = child["result"]["frames"][0]["amounts_mol"]["A"][0]
        print(
            label,
            "reported initial A[0]",
            cell,
            "requested",
            0.01,
            "same faulty replay",
            module.replay(result) == result,
            flush=True,
        )


s = instrument.aqueous_example()
s.update(
    nx=1,
    ny=1,
    cell_volume_L=0.1,
    initial_mol={"A": [0.0025000000000000005], "B": [0], "S": [0]},
    walls=[],
    valves=[],
    inlet_mol_s=[0],
    outlet_L_s=[0],
    stages=[{"steps": 1, "open": []}],
)
w = world.example("acetate")
w.update(
    system={k: s[k] for k in w["system"]},
    inventory=[
        {"material": "acid", "at": 0, "amount": s["initial_mol"]["A"][0], "unit": "mol"}
    ],
    schedule=s["stages"],
)
print("world admission", world.check(w).report()["decisions"][-1])
try:
    r = instrument.run(world.decode(core.encode(s)))
except ValueError as error:
    print("direct field refused", error)
else:
    c = aqueous_certificate.certificate(s, r)
    print(
        "direct field",
        r["verification"]["disposition"],
        "pH lanes",
        c["conditional"]["status"],
        c["propagated"]["status"],
    )

g = geometry.example()
alternate = geometry.compile_spec(g)
alternate["initial_mol"]["A"][0] *= 2
mismatch("geometry", geometry, instrument, g, field.run(alternate))
s = instrument.aqueous_example()
wrong = instrument._transport(s)
a = wrong["initial_mol"]["A"]
a[0], a[2] = a[2], a[0]
foreign = field.run(wrong)
mismatch("liquid", instrument, field, s, foreign)
mismatch("world", world, field, world.example("acetate"), foreign)
