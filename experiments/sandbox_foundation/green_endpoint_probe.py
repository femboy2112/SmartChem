"""Reproduce the VITRIOL adaptive affine endpoint comparison on the known six-cell control."""

import json
import platform
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

import numpy as np
import scipy

from . import reactive_grid_xxv as rg
from .green_endpoint import EndpointContract, resolve_endpoint, verify_endpoint
from .principia_green_probe import _make_control


def run():
    spec, raw = _make_control()
    world = rg.build_reactive_world(spec, {"west"})
    initial = rg._initial_state(spec, raw)
    contract = EndpointContract(2.0, "strang", 1e-4, 5e-4, 16)
    result = resolve_endpoint(world, initial, contract)
    if not verify_endpoint(world, initial, contract, result) or result.status != "WITHIN_TOLERANCE":
        raise ValueError("failed six-cell endpoint control")
    files = ("green_endpoint.py", "green_coupled.py", "green_residual.py", "green_endpoint_probe.py",
             "principia_green_probe.py", "general_coupled.py", "general_kernel.py", "reactive_grid_xxv.py")
    return {
        "claim": "synthetic affine ODE endpoint, no empirical validation",
        "versions": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__},
        "source_file_sha256": {f: sha256(Path(__file__).with_name(f).read_bytes()).hexdigest() for f in files},
        "source_sha256": result.source_sha256,
        "contract": asdict(contract),
        "status": result.status,
        "replay": "MATCH",
        "enclosure_degree": result.enclosure.degree,
        "enclosure_radius_mol": str(result.enclosure.radius_mol),
        "endpoint_mol": [[comp, sp.name, x] for (comp, sp), x in zip(world._slots, result.endpoint_mol)],
        "attempts": [
            {
                "steps": attempt.steps,
                "subflows": len(attempt.ledger.subflows),
                "ledger_source_sha256": attempt.ledger.source_sha256,
                "component_resolution": dict(attempt.component_resolution),
                "max_ratio_upper": str(attempt.max_ratio_upper),
                "max_ratio_upper_display": float(attempt.max_ratio_upper),
                "max_local_mol": str(attempt.max_local_mol),
                "max_harmonic_mol": str(attempt.max_harmonic_mol),
                "max_green_mol2": str(attempt.max_green_mol2),
            } for attempt in result.trials
        ],
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True, allow_nan=False))
