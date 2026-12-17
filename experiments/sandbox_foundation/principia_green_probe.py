"""Reproduce the Principia local-residual and independent affine replay receipt."""

import json
import platform
import resource
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import numpy as np
import scipy

from . import reactive_grid_xxv as rg
from .general_kernel import Species
from .green_coupled import (
    LedgerContract,
    component_residuals,
    local_residual,
    record_coupled_ledger,
    verify_coupled_ledger,
)
from .green_residual import green_certificate, verify_green


def _make_control():
    """A held-out six-cell affine world with a wall, valve, feed and drain."""
    solute = Species.of("solute", {"X": 1})
    product = Species.of("product", {"X": 1})
    spec = rg.ReactiveGridSpec(
        3, 2, (solute, product),
        (("solute", rg.SyntheticConductance(0.51)), ("product", rg.SyntheticConductance(0.12))),
        walls={((1, 1), (2, 1))},
        valves=(("west", (0, 0), (1, 0)),),
        sources=(((2, 0), "solute", 0.003),),
        sinks=(((0, 1), "product", 0.09),),
        reactions=(("convert", (("solute", -1), ("product", 1)), 0.52, 0.11, {(2, 0), (1, 0)}),),
    )
    initial = {(0, 1): {"product": 0.025}, (2, 0): {"solute": 0.062}, (0, 0): {"solute": 0.014}}
    return spec, initial


def run():
    spec, raw_initial = _make_control()
    initial = rg._initial_state(spec, raw_initial)
    schedule = (rg.ValveSegment("open", 2.0, {"west"}),)
    world = rg.build_reactive_world(spec, {"west"})
    ref = rg.reference_solution_coupled(spec, raw_initial, schedule)
    affine = tuple(ref[sp.name][next(cell for cell in spec.cells() if rg.cell_name(cell) == comp)]
                   for comp, sp in world._slots)
    rows = []
    for scheme, steps in (("monolithic", 2), ("lie", 2), ("strang", 2), ("strang", 8)):
        contract = LedgerContract(2.0, steps, scheme, 2e-10)
        t0 = perf_counter()
        ledger = record_coupled_ledger(world, initial, contract)
        record_time = perf_counter() - t0
        t0 = perf_counter()
        checked = verify_coupled_ledger(world, initial, contract, ledger)
        check_time = perf_counter() - t0
        maximum_flow_stress = maximum_local = maximum_global = harmonic = 0.0
        for subflow in ledger.subflows:
            graph, delta = local_residual(world, subflow)
            result = green_certificate(graph, delta)
            assert verify_green(graph, delta, result)
            roots = {p[0] for p in graph.components()}
            interior = tuple(i for i in range(graph.vertices) if i not in roots and i % 2)
            assert green_certificate(graph, delta, eliminate_first=interior) == result
            maximum_flow_stress = max(maximum_flow_stress, float(result.squared_norm_mol2))
            maximum_local = max(maximum_local, float(max(map(abs, delta))))
            maximum_global = max(maximum_global, float(max(map(abs, component_residuals(world, delta).values()))))
            harmonic = max(harmonic, float(max(map(abs, result.harmonic))))
        end = ledger.subflows[-1].after_mol
        exact_step_error = max(abs(a - b) for a, b in zip(end, affine))
        assert checked and maximum_local < 1e-14
        rows.append({
            "scheme": scheme, "macrosteps": steps, "subflows": len(ledger.subflows),
            "source_sha256": ledger.source_sha256,
            "independent_replay_accepted": checked,
            "max_local_balance_residual_mol": maximum_local,
            "max_global_element_or_charge_residual_mol": maximum_global,
            "max_uncorrectable_per_slot_residual_mol": harmonic,
            "max_green_squared_flow_mol2": maximum_flow_stress,
            "max_error_vs_unsplit_affine_reference_mol": exact_step_error,
            "record_elapsed_s": record_time,
            "independent_check_elapsed_s": check_time,
        })
    assert rows[1]["max_error_vs_unsplit_affine_reference_mol"] > 1e-4
    assert rows[-1]["max_error_vs_unsplit_affine_reference_mol"] < rows[2]["max_error_vs_unsplit_affine_reference_mol"]
    return {
        "ledger_schema": "principia-coupled-ledger-v1",
        "source_file_sha256": {
            name: sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            for name in ("general_coupled.py", "green_coupled.py", "green_residual.py", "principia_green_probe.py")
        },
        "model": spec.describe(),
        "initial_mol": [[list(cell), amounts] for cell, amounts in sorted(raw_initial.items())],
        "duration_s": schedule[0].duration_s,
        "open_valves": sorted(schedule[0].open_valves),
        "replay_acceptance_mol": 2e-10,
        "environment": {"python": platform.python_version(), "numpy": np.__version__,
                        "scipy": scipy.__version__, "system": platform.system(), "architecture": platform.machine()},
        "peak_process_rss_kib_linux": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "rows": rows,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True, allow_nan=False))
