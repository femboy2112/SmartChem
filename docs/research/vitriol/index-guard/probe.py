"""Compare controls and three independent cache or admission failures on two trees."""

import hashlib
import json

from experiments.sandbox_foundation.general_coupled import (
    Compartment,
    CoupledWorld,
    InterfaceTransfer,
)
from experiments.sandbox_foundation.general_kernel import (
    ChemicalSystem,
    KernelError,
    MassActionIrreversible,
    RateLaw,
    Reaction,
    Species,
)
from experiments.sandbox_foundation.green_endpoint import (
    EndpointContract,
    resolve_endpoint,
    verify_endpoint,
)

A, B = (Species.of(name, {"X": 1}) for name in "AB")
C = Species.of("C", {"Y": 1})
REQUEST = EndpointContract(0.25, "monolithic", 1e-8, 0.0, 1)


def _observe(probe):
    try:
        return probe()
    except KernelError as exc:
        return {"error": type(exc).__name__, "message": str(exc)}


def _scenario(law):
    reaction = Reaction("label", ((A, -1), (B, 1)), law)
    left = Compartment("left", ChemicalSystem([A, B], [reaction], 2.0))
    right = Compartment("right", ChemicalSystem([A], [], 1.0))
    link = InterfaceTransfer("carry", "left", "right", A, A, 0.125)
    return CoupledWorld([left, right], [link]), {"left": {A: 1.0}, "right": {A: 0.125}}


def _indices():
    world, initial = _scenario(MassActionIrreversible(0.5))
    baseline = resolve_endpoint(world, initial, REQUEST)
    assert baseline.status == "WITHIN_TOLERANCE"
    assert verify_endpoint(world, initial, REQUEST, baseline)
    control = {
        "world": world._world_certificate,
        "source": baseline.source_sha256,
        "endpoint_mol": [v.hex() for v in baseline.endpoint_mol],
        "ledger_repr_sha256": hashlib.sha256(repr(baseline.trials[0].ledger).encode()).hexdigest(),
    }
    initial["left"][C] = 100.0
    world.compartments[0].system._index[C] = 0
    return {
        "control": control,
        "extra_100_mol": _observe(lambda: verify_endpoint(world, initial, REQUEST, baseline)),
    }


class _Rate(RateLaw):
    def evaluate(self, reaction, concentrations):
        return 0.5 * concentrations[A]


def _opaque():
    world, initial = _scenario(_Rate())
    assert world._uncertified_rate_laws
    world._uncertified_rate_laws = ()
    result = world.integrate(initial, duration=0.25, n_steps=1, require_certified_execution=True)
    return result.receipt.execution_identity_basis


def _rounded():
    sp = Species.of("A", {"X": 2**53 + 1})
    world = CoupledWorld([Compartment("v", ChemicalSystem([sp], []))])
    state = {"v": {sp: 1.0}}
    result = resolve_endpoint(world, state, REQUEST)
    return {
        "declared": sp.count("X"),
        "projected": int(world.global_components(state)["X"]),
        "status": result.status,
    }


if __name__ == "__main__":
    print(json.dumps({**_indices(), "erased_restriction": _observe(_opaque),
                      "oversized": _observe(_rounded)}, indent=2))
