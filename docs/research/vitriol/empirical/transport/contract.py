"""Independent control of the supported no-flux strip. All solute inputs are synthetic."""
import dataclasses
import json
import math
from fractions import Fraction

from experiments.sandbox_foundation import general_coupled as bulk
from experiments.sandbox_foundation import reactive_grid_xxv as grid
from experiments.vitriol import field


def require(test, message):
    if not test:
        raise AssertionError(message)


def refused(function, marker):
    try:
        function()
    except ValueError as exc:
        require(marker in str(exc), "different admission failure: " + str(exc))
        return True
    raise AssertionError("accepted " + marker + " mutation")


def vessels(tracer):
    # Two well mixed compartments with fixed, unequal volumes and equal counter-flows.
    va, vb, q, total = 0.5, 1.5, 0.1, 0.002
    tanks = [bulk.Compartment(name, grid.ChemicalSystem([tracer], [], volume_L=v))
             for name, v in (("left", va), ("right", vb))]
    link = bulk.ElectroneutralBulkExchange("exchange", "left", "right",
                                          species_pairs=((tracer, tracer),), Q_L_per_s=q)
    world = bulk.CoupledWorld(tanks, bulk_exchanges=(link,))
    run = world.integrate({"left": {tracer: total}, "right": {tracer: 0}},
                          duration=4.0, n_steps=8, scheme="monolithic",
                          require_certified_execution=True)
    require(run.solver_success and list(run.times) == [i / 2 for i in range(9)],
            "exchange sample schedule")
    for i, t in enumerate(run.times):
        left, right = (run.amounts[n][i][tracer] for n in run.compartments)
        difference = total / va * math.exp(-q * (1 / va + 1 / vb) * t)
        expected = va * (total + vb * difference) / (va + vb)
        require(abs(left - expected) < 1e-11, "two-vessel reference")
        require(abs(left + right - total) < 1e-13, "two-vessel conservation")
    require(abs(left - total * math.exp(-q * t / va)) > 1e-5, "missing return path undetected")
    return len(run.times)


def main():
    # Entire chamber geometry only. Use no published concentration, fitted D or time.
    litres = Fraction("0.08") * 40 * 1 / 1_000_000
    require(litres == Fraction(1, 312500), "unit conversion")
    example = field.example()
    field.admit(example)
    public = refused(lambda: field.admit(dict(example, cell_volume_L=float(litres))),
                     "expected a quantity in [0.1, 2] L")

    # A separate synthetic fixture. Compare the first nonconstant cosine mode
    # on a cell-centered strip, including BOTH end cells, at every sampled time.
    count, dx, area, d = 5, 0.02, 0.01, 0.00008
    tracer = grid.Species("X", (("X", 1),), 0, grid.Phase.AQUEOUS)
    k = grid.DerivedConductance(d, area, dx, grid.ASSUMED_PARAMETER, "synthetic mode", 298.15)
    spec = grid.ReactiveGridSpec(count, 1, (tracer,), (("X", k),), cell_volume_L=0.2)
    charged = refused(lambda: dataclasses.replace(
        spec, species=(dataclasses.replace(tracer, charge=1),)), "NEUTRAL")
    wrong = refused(lambda: dataclasses.replace(spec, cell_volume_L=0.02), "volume")
    mode = [math.cos(math.pi * (i + 0.5) / count) for i in range(count)]
    init = {(i, 0): {"X": 0.002 + 0.001 * v} for i, v in enumerate(mode)}
    run = grid.run_reactive_grid(spec, init, [grid.ValveSegment("sealed", 3.0)],
                                 scheme="monolithic", dt=0.5)
    rate = 4 * d / dx**2 * math.sin(math.pi / (2 * count))**2

    def error(scale):
        return max(abs(f.amounts[(i, 0)]["X"]
                       - (0.002 + 0.001 * v * math.exp(-scale * rate * f.time_s)))
                   for f in run.frames for i, v in enumerate(mode))

    require([f.time_s for f in run.frames] == [i / 2 for i in range(7)],
            "missing frame or wrong time")
    require(error(1) < 1e-11, "first reflecting mode disagrees")
    require(error(0.001) > 1e-5, "m3/L mutation not discriminated")
    require(max(abs(f.total_mol["X"] - 0.01) for f in run.frames) < 1e-13, "total drift")
    print(json.dumps({
        "unequal_volume_sample_checks": vessels(tracer),
        "one_way_flow_mutant_exceeds_1e-5_mol": True,
        "chamber_L": str(litres), "public_volume_refused": public,
        "charged_tracer_refused": charged, "inconsistent_volume_refused": wrong,
        "synthetic_cell_time_checks": count * len(run.frames),
        "maximum_error_below_1e-11_mol": True, "maximum_drift_below_1e-13_mol": True,
        "litre_mutant_exceeds_1e-5_mol": True, "holdout_scored": False,
    }, indent=2))


if __name__ == "__main__":
    main()
