"""Digest declarations separately from numerical results and source-bound records."""

from experiments.vitriol import bridge, core, field, geometry, instrument, world


def digest(value):
    return core._sha(core.encode(value))


def report(name, spec, receipt):
    data = receipt.get("record", receipt)
    payload = data["result"] if "result" in data else data["world"]
    print(
        name,
        digest(spec),
        digest(payload),
        receipt["verification"]["record_sha256"],
        flush=True,
    )


print("catalog", digest(world.catalog()))
print("core", core._source_pin(), "demos", digest(core.demos()))
for name, declaration, run in (
    ("tracer", field.example, field.run),
    ("geometry", geometry.example, geometry.run),
    ("liquid", instrument.aqueous_example, instrument.run),
    ("bridge", bridge.example, bridge.run),
):
    spec = declaration()
    report(name, spec, run(spec))
for family in ("acetate", "tracer", "calcite", "exchange"):
    spec = world.example(family)
    report("world-" + family, spec, world.run(spec))
