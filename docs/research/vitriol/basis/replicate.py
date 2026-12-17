"""Run from a source checkout with PYTHONPATH=. python -B docs/research/vitriol/basis/replicate.py."""

import hashlib
import inspect
import json
import math
import platform
from importlib.metadata import version
from pathlib import Path

from experiments.sandbox_foundation import admissibility as adm
from experiments.sandbox_foundation import sim_api_v2alpha as api
from experiments.sandbox_foundation.benchmarks.solid_equilibrium_xxiii import (
    run_solid_equilibrium_xxiii as h,
)
from experiments.sandbox_foundation.tests.test_xxv_calcite_live_phreeqc import (
    _kernel_ca,
)

legacy = "as_tabulated_molal"
converted = "converted_to_molar"
assert api.CalciteParams().standard_state_basis == converted
assert (
    inspect.signature(h.build_calcite_world).parameters["standard_state_basis"].default
    == legacy
)
db = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in h.DB_SHA256}
assert db == {path.name: sha for path, sha in h.DB_SHA256.items()}
ph = h.phreeqc_reference()
assert abs(ph["SI_calcite"]) < 1e-9
assert abs(ph["Ca_total_molal"] / 1.2300690436987488e-4 - 1) < 1e-9
runs, constants = {}, {}
for basis, target, tol in [(legacy, 0.00298, 1e-4), (converted, -0.000071, 1e-5)]:
    ca, res = _kernel_ca(basis)
    wire = json.loads(json.dumps(api.result_to_dict(res), allow_nan=False))
    verdict = wire["validation_ladder"][adm.WITHIN_DECLARED_FORMULA_DOMAIN]
    assert verdict["holds"] is (basis == converted)
    assert verdict["standard_state_basis"] == basis
    assert (
        wire["validation_ladder"][adm.EMPIRICALLY_VALIDATED_WITHIN_MEASURED_BAND][
            "holds"
        ]
        is False
    )
    assert wire["validation_ladder"][adm.NUMERICALLY_EXECUTABLE]["holds"] is True
    assert (
        wire["identities"]["model"]["calcite_model_identity"]["params"][
            "standard_state_basis"
        ]
        == basis
    )
    assert (
        wire["identities"]["evidence"]["calcite_evidence_identity"][
            "standard_state_basis"
        ]
        == basis
    )
    assert basis in res.spec.provenance.by_name()["standard_state_basis"].source
    receip = res.receipts[0]
    assert receip.material_balance_closed
    assert all(
        receip.component_resolution[k] == "VERIFIED_WITHIN_RESOLUTION"
        for k in ("Ca", "C", "charge")
    )
    rel = ca / (ph["Ca_total_molal"] * 0.997047) - 1.0
    assert abs(rel - target) < tol
    if basis == legacy:
        assert abs(ca / 1.2300896033886228e-4 - 1) < 1e-9
    world, sp, initial, tr, consts = h.run_calcite(60, standard_state_basis=basis)
    ca_raw = h._total_ca(tr.amounts["cell"][-1], sp)
    assert abs(ca_raw / ca - 1) < 1e-9
    constants[basis] = [
        (r.name, (getattr(r.rate_law, "ksp", None) or r.rate_law.K).value)
        for r in world.compartments[0].system.reactions
    ]
    runs[basis] = {
        "calcium_M": ca,
        "residual": rel,
        "raw_kernel_ca_M": ca_raw,
        "raw_source_domain": tr.receipt.source_domain,
        "api_verdict": verdict,
        "api_phase_source_domain": wire["receipts"][0].get("source_domain"),
        "resolution": dict(receip.component_resolution),
        "digests": {
            k: v for k, v in wire["identities"].items() if k.endswith("_digest")
        },
    }
for k, v in runs[legacy]["digests"].items():
    assert runs[converted]["digests"][k] != v
assert len(constants[legacy]) == len(constants[converted]) == 7
delta = {}
for nu, (name, kl), (name2, km) in zip(
    (2, -1, -1, -2, -1, -2, -1), constants[legacy], constants[converted]
):
    assert name == name2
    delta[name] = math.log10(km / kl) - nu * math.log10(0.997047)
    assert abs(delta[name]) < 1e-12
print(
    json.dumps(
        {
            "environment": {
                "python": platform.python_version(),
                **{k: version(k) for k in ["numpy", "scipy", "phreeqpython"]},
            },
            "before_sha256": hashlib.sha256(
                Path(__file__).with_name("before.txt").read_bytes()
            ).hexdigest(),
            "source_sha256": db,
            "phreeqc_Ca_total_molal": ph["Ca_total_molal"],
            "phreeqc_SI_calcite": ph["SI_calcite"],
            "runs": runs,
            "log10K_shift_error": delta,
            "raw_verdict_distinguishes_basis": runs[legacy]["raw_source_domain"]
            != runs[converted]["raw_source_domain"],
        },
        indent=2,
        sort_keys=True,
    )
)
