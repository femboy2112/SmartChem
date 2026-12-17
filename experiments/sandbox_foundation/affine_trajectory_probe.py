"""Synthetic switched-world observations for VITRIOL II P3."""

import json
import platform
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path

import numpy as np
import scipy

from .affine_trajectory import (
    Stage,
    TrajectoryContract,
    resolve_trajectory,
    verify_trajectory,
)
from .general_coupled import (
    Compartment,
    CoupledWorld,
    ExternalBoundary,
    InterfaceTransfer,
)
from .general_kernel import ChemicalSystem, MassActionIrreversible, Reaction, Species


def _cases():
    a, b = Species.of("A", {"X": 1}), Species.of("B", {"X": 1})
    rx = Reaction("left", ((a, -1), (b, 1)), MassActionIrreversible(0.5))
    left = Compartment("left", ChemicalSystem([a, b], [rx]))
    right = Compartment("right", ChemicalSystem([a, b], []))
    valve = InterfaceTransfer("valve", "left", "right", a, a, 0.25)
    feed = ExternalBoundary("add", "left", a, "feed", rate=0.125)
    shut = Stage(CoupledWorld([left, right]), (0.125, 0.375))
    opened = Stage(CoupledWorld([left, right], [valve], [feed]), (0.25, 0.5))
    initial = {"left": {a: 1.0}}
    contract = TrajectoryContract(1e-5, 1e-4)
    yield "forward", (shut, opened), initial, contract, "WITHIN_TOLERANCE"
    yield "reversed", (opened, shut), initial, contract, "WITHIN_TOLERANCE"
    left = Compartment("left", ChemicalSystem([a, b], []))
    ports = [ExternalBoundary(f"{cell.name}-{sp.name}", cell.name, sp, "fixed_activity",
                              k_transfer=8, target_conc=0.25) for cell in (left, right) for sp in (a, b)]
    relax = Stage(CoupledWorld([left, right], boundaries=ports), (1.0,))
    masked = (replace(opened, intervals_s=(1., 1.)), relax)
    yield "terminal_mask", masked, initial, replace(contract, max_steps=1), "INCOMPLETE_STEPS"
    vessel = Compartment("v", ChemicalSystem([a], []))
    port = ExternalBoundary("drain", "v", a, "fixed_activity", k_transfer=16, target_conc=0.25)
    stiff = (Stage(CoupledWorld([vessel], boundaries=[port]), (1, 1)),)
    mono = TrajectoryContract(1e-8, 1e-7, scheme="monolithic", max_terms=32)
    yield "stiff", stiff, {"v": {a: 0.5}}, mono, "WITHIN_TOLERANCE"
    yield "stiff_capped", stiff, {"v": {a: 0.5}}, replace(mono, max_subdivisions=1), "INCOMPLETE_REFERENCE"


def _report(stages, initial, contract, required):
    result = resolve_trajectory(stages, initial, contract)
    if result.status != required or not verify_trajectory(stages, initial, contract, result):
        raise ValueError("unexpected trajectory status or failed same-process replay")
    first = stages[0].world
    return {
        "source_sha256": result.source_sha256,
        "stage_sha256": result.stage_sha256,
        "model_sha256": [s.world._world_certificate for s in stages],
        "intervals_s": [s.intervals_s for s in stages],
        "slots": [(name, sp.name) for name, sp in first._slots],
        "initial_mol": first._pack(initial).tolist(),
        "contract": asdict(contract),
        "status": result.status,
        "accepted": result.frames is not None,
        "replay": "MATCH",
        "trials": [
            {
                "steps_per_gap": trial.steps,
                "max_ratio_upper": str(trial.max_ratio_upper),
                "max_ratio_upper_display": float(trial.max_ratio_upper),
                "ledger_sources": [gap.ledger.source_sha256 for gap in trial.gaps],
                "max_local_mol": str(max(gap.max_local_mol for gap in trial.gaps)),
                "max_harmonic_mol": str(max(gap.max_harmonic_mol for gap in trial.gaps)),
                "max_green_mol2": str(max(gap.max_green_mol2 for gap in trial.gaps)),
                "subflows": sum(len(gap.ledger.subflows) for gap in trial.gaps),
                "frame_ratios_display": [float(f.max_ratio_upper) for f in trial.frames],
            } for trial in result.trials
        ],
        "last_trial_diagnostics": [
            {"time_s": str(f.time_s), "side": f.side, "stage_sha256": f.stage_sha256,
             "amounts_mol": f.amounts_mol, "max_ratio_upper": str(f.max_ratio_upper),
             "center_mol": list(map(str, f.reference.center_mol)), "radius_mol": str(f.reference.radius_mol),
             "numerical_atom_mol": str(f.reference.numerical_atom_mol),
             "initial_atom_mol": str(f.reference.initial_atom_mol),
             "parameter_atom_mol": str(f.reference.parameter_atom_mol), "degrees": f.reference.degrees}
            for f in (result.trials[-1].frames if result.trials else ())
        ],
    }


def run():
    files = ("affine_trajectory.py", "affine_trajectory_probe.py", "tests/test_vii_affine_trajectory.py",
             "green_endpoint.py", "green_coupled.py", "green_residual.py", "general_kernel.py",
             "general_coupled.py", "general_equilibrium.py", "claim_tiers.py", "admissibility.py")
    return {
        "scope": "synthetic neutral affine model at declared samples only, no empirical qualification",
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__},
        "file_sha256": {f: sha256((Path(__file__).parent / f).read_bytes()).hexdigest() for f in files},
        "cases": {name: _report(*params) for name, *params in _cases()},
    }


if __name__ == "__main__":
    print(json.dumps(run(), allow_nan=False, indent=2, sort_keys=True))
