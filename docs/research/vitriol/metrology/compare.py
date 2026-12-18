"""Rerun both kernel bases against independent readings of one PHREEQC model."""

import hashlib
import json
import math
import platform
from importlib.metadata import version

from amount_probe import audit

from experiments.sandbox_foundation import admissibility as adm
from experiments.sandbox_foundation import sim_api_v2alpha as api
from experiments.sandbox_foundation.benchmarks.solid_equilibrium_xxiii import (
    run_solid_equilibrium_xxiii as h,
)
from experiments.sandbox_foundation.tests.test_xxv_calcite_live_phreeqc import (
    _kernel_ca,
)


def compare():
    results = audit()
    live = results["reference"]
    results["environment"] = {
        "python": platform.python_version(),
        **{
            name: version(name) for name in ("numpy", "scipy", "pytest", "phreeqpython")
        },
    }
    results["database_pins"] = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in h.DB_SHA256
    }
    assert results["database_pins"] == {p.name: pin for p, pin in h.DB_SHA256.items()}
    for row in results["scaling"]:
        scale = row["water_initial_kg"]
        assert abs(row["SI_calcite"]) < 1e-9
        for value, expected in (
            (row["Ca_mol"], row["species_Ca_mol"]),
            (row["Ca_mol_per_kgw"], row["species_Ca_mol_per_kgw"]),
        ):
            assert math.isclose(value, expected, rel_tol=1e-10)
        assert math.isclose(row["Ca_mol"], scale * live["Ca_total_mol"], rel_tol=1e-8)
        assert math.isclose(row["Ca_mol_per_L"], live["Ca_total_molar"], rel_tol=1e-8)
        assert math.isclose(row["Ca_mol_per_kgw"], live["Ca_total_molal"], rel_tol=1e-8)
    assert not math.isclose(live["Ca_total_molal"], live["Ca_total_mol"], rel_tol=1e-8)
    assert not math.isclose(live["kgw_per_L"], live["density_kg_per_L"], rel_tol=1e-8)
    results["kernel"] = {}
    for basis, target, tolerance in (
        ("as_tabulated_molal", 2.98e-3, 1e-4),
        ("converted_to_molar", -7.1e-5, 1e-5),
    ):
        ca, sim = _kernel_ca(basis)
        wire = json.loads(json.dumps(api.result_to_dict(sim), allow_nan=False))
        ladder = wire["validation_ladder"]
        assert ladder[adm.NUMERICALLY_EXECUTABLE]["holds"]
        assert ladder[adm.WITHIN_DECLARED_FORMULA_DOMAIN]["holds"] is (
            basis == "converted_to_molar"
        )
        assert not ladder[adm.EMPIRICALLY_VALIDATED_WITHIN_MEASURED_BAND]["holds"]
        rel = ca / (live["Ca_total_molal"] * 0.997047) - 1
        assert abs(rel - target) < tolerance
        assert (
            abs(
                rel
                - ladder[adm.COMPARED_TO_REFERENCE_IMPLEMENTATION][
                    "recorded_Ca_rel_diff"
                ]
            )
            < tolerance
        )
        results["kernel"][basis] = {
            "calcium_mol_per_L": ca,
            "XXIV_dilute_relative_error": rel,
            "XXIV_target": target,
            "XXIV_tolerance": tolerance,
            "actual_volume_relative_error": ca / live["Ca_total_molar"] - 1,
            "component_resolution": dict(sim.receipts[0].component_resolution),
            "source_domain": sim.receipts[0].source_domain,
            "reference_claim": ladder[adm.COMPARED_TO_REFERENCE_IMPLEMENTATION],
            "digests": {
                k: v for k, v in wire["identities"].items() if k.endswith("_digest")
            },
            "measured": ladder[adm.EMPIRICALLY_VALIDATED_WITHIN_MEASURED_BAND]["holds"],
        }
    return results


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("verification requires Python assertions")
    print(json.dumps(compare(), indent=2, allow_nan=False, sort_keys=True))
