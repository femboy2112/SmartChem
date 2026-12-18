"""A new unequal-volume, noncommuting affine witness for the #188 endpoint."""

import json
from dataclasses import replace
from decimal import Decimal as D
from decimal import localcontext
from fractions import Fraction as F

from experiments.sandbox_foundation.general_coupled import (
    Compartment,
    CoupledWorld,
    ExternalBoundary,
    InterfaceTransfer,
)
from experiments.sandbox_foundation.general_kernel import (
    ChemicalSystem,
    MassActionIrreversible,
    Reaction,
    Species,
)
from experiments.sandbox_foundation.green_coupled import verify_coupled_ledger
from experiments.sandbox_foundation.green_endpoint import (
    EndpointContract,
    resolve_endpoint,
    verify_endpoint,
)


def independent(duration):
    # l'=-l/2+3r/8+3/32, r'=l/8-3r/8+1/64, b'=l/4.
    # Compute the two real exponential modes and analytically integrate l.
    with localcontext() as ctx:
        ctx.prec = 90
        duration = D(duration)
        high, low = ((D(-7) + sign * D(13).sqrt()) / 16 for sign in (1, -1))

        def solve(initial, steady, slope):
            a = (slope - low * (initial - steady)) / (high - low)
            b = initial - steady - a
            h = (high * duration).exp()
            l = (low * duration).exp()
            return steady + a * h + b * l, steady * duration + a * (
                h - 1
            ) / high + b * (l - 1) / low

        left, total_left = solve(D(1) / 8, D(7) / 24, D(7) / 32)
        right, _ = solve(D(1) / 2, D(5) / 36, -D(5) / 32)
        product = total_left / 4
        reservoir = 3 * duration / 32 - total_left / 8
        incoming = duration / 64
        transfer = right - D(1) / 2 - incoming
        assert abs(left + right + product - D(5) / 8 - reservoir - incoming) < D(
            "1e-80"
        )
        return tuple(map(F, (left, product, right))), tuple(
            map(F, (product, transfer, reservoir, incoming))
        )


def probe():
    a, b = (Species.of(name, {"X": 1}) for name in ("A", "B"))
    reaction = Reaction("left only", ((a, -1), (b, 1)), MassActionIrreversible(0.25))
    left = Compartment("L", ChemicalSystem([a, b], [reaction], volume_L=3))
    right = Compartment("R", ChemicalSystem([a], [], volume_L=2))
    edge = InterfaceTransfer("interface", "L", "R", a, a, 0.375, partition=2)
    ports = [
        ExternalBoundary(
            "contact", "L", a, "fixed_activity", k_transfer=0.375, target_conc=0.25
        ),
        ExternalBoundary("feed", "R", a, "feed", rate=1 / 64),
    ]
    world = CoupledWorld([left, right], [edge], ports)
    initial = {"L": {a: 0.125}, "R": {a: 0.5}}
    from experiments.sandbox_foundation.green_coupled import record_coupled_ledger

    long = EndpointContract(2.5, "monolithic", 1e-9, 0.0, 32)
    long_state, _ = independent(2.5)
    longer = {}
    for steps in (1, 2, 4):
        contract = long.ledger_contract(steps)
        ledger = record_coupled_ledger(world, initial, contract)
        error = max(
            abs(F(x) - true)
            for x, true in zip(ledger.subflows[-1].after_mol, long_state, strict=True)
        )
        longer[str(steps)] = {
            "ledger_accepted": verify_coupled_ledger(world, initial, contract, ledger),
            "endpoint_analytic_error_mol": float(error),
        }
    try:
        longer["result"] = resolve_endpoint(world, initial, long).status
    except ValueError as exc:
        longer["refusal"] = str(exc)
        assert not longer["1"]["ledger_accepted"]
    expected, channels = independent(1.25)
    out = {"longer_2.5s": longer, "positive_s": 1.25}
    for scheme, atol in (("monolithic", 1e-9), ("strang", 1e-4)):
        request = EndpointContract(1.25, scheme, atol, 0.0, 32)
        result = resolve_endpoint(world, initial, request)
        assert result.status == "WITHIN_TOLERANCE"
        assert verify_endpoint(world, initial, request, result)
        box = result.enclosure
        radius = box.radius_mol
        discrepancy = max(
            abs(e - c) for e, c in zip(expected, box.center_mol, strict=True)
        )
        assert discrepancy <= radius
        peak = max(
            abs(e - F(x)) for e, x in zip(expected, result.endpoint_mol, strict=True)
        )
        assert peak <= result.trials[-1].max_ratio_upper * F(atol) <= F(atol)
        trial = result.trials[-1]
        if scheme == "monolithic":
            (row,) = trial.ledger.subflows
            observed = row.reaction_mol + row.transfer_mol + row.boundary_mol
            assert all(
                abs(F(value) - true) < F("2e-10")
                for value, true in zip(observed, channels, strict=True)
            )
            assert (
                row.transfer_mol[0] < 0
                and row.reaction_mol[0] > 0
                and min(row.boundary_mol) > 0
            )
            for forged in (
                replace(row, transfer_mol=(-row.transfer_mol[0],)),
                replace(row, boundary_mol=row.boundary_mol[::-1]),
            ):
                ledger = replace(trial.ledger, subflows=(forged,))
                assert not verify_coupled_ledger(
                    world, initial, request.ledger_contract(1), ledger
                )
            changed = CoupledWorld([left, right], [replace(edge, partition=1)], ports)
            assert not verify_endpoint(changed, initial, request, result)
            out["signed_channels_mol"] = observed
        out[scheme] = {
            "steps": [t.steps for t in result.trials],
            "peak_error_mol": float(peak),
            "radius_mol": float(radius),
            "analytic_center_distance_mol": float(discrepancy),
            "normalized_upper": float(trial.max_ratio_upper),
            "source_sha256": result.source_sha256,
        }
    return out


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(probe(), indent=2, sort_keys=True))
