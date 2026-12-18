"""Compare extensive and intensive Ca outputs using two PHREEQC interfaces."""

import hashlib
import json
import math
from importlib.metadata import version

from phreeqpython import PhreeqPython

from experiments.sandbox_foundation.benchmarks.solid_equilibrium_xxiii import (
    run_solid_equilibrium_xxiii as h,
)

CALCIUM = ("Ca+2", "CaCO3", "CaHCO3+", "CaOH+")


def solver():
    h._pinned_bytes(h.PHREEQC_DAT)
    return PhreeqPython(database=h.PHREEQC_DAT.name, database_directory=h.DB_DIR)


def scaled(water):
    engine = solver()
    solution = engine.add_solution({"units": "mmol/kgw", "temp": 25, "water": water})
    solution.saturate("Calcite", 0.0, 10)
    molalities = solution.species_molalities
    moles = solution.species_moles
    amount = solution.total("Ca", "mol")
    species = math.fsum(molalities[key] for key in CALCIUM)
    return {
        "water_initial_kg": water,
        "water_final_kg": solution.mass,
        "solution_volume_L": solution.volume,
        "solution_density_kg_per_L": solution.density,
        "Ca_mol": amount,
        "species_Ca_mol": math.fsum(moles[key] for key in CALCIUM),
        "species_Ca_mol_per_kgw": species,
        "Ca_mol_per_kgw": amount / solution.mass,
        "Ca_mol_per_L": amount / solution.volume,
        "SI_calcite": solution.si("Calcite"),
    }


def selected(water):
    engine = solver()
    engine.ip.run_string(f"""SOLUTION 1
 temp 25
 water {water}
 units mol/kgw
EQUILIBRIUM_PHASES 1
 Calcite 0 10
SELECTED_OUTPUT 1
 -reset false
 -totals Ca
 -saturation_indices Calcite
USER_PUNCH 1
 -headings mass_kgw volume_L
 10 PUNCH TOT("water"), SOLN_VOL
END
""")
    rows = engine.ip.get_selected_output_array()
    return dict(zip(rows[0], rows[-1], strict=True))


def audit():
    live = h.phreeqc_reference()
    return {
        "phreeqpython": version("phreeqpython"),
        "database_sha256": hashlib.sha256(h.PHREEQC_DAT.read_bytes()).hexdigest(),
        "reference": live,
        "scaling": [scaled(n) for n in (1, 2, 4)],
        "raw_deck": [selected(n) for n in (1, 2)],
    }


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False, sort_keys=True))
