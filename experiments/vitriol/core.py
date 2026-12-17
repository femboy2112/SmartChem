"""Small, closed, source-only experiment wire over the two audited simulation builders.

The record hash identifies content. Verification re-executes the declared experiment.
An external pin is required to distinguish a wholly different, valid experiment.
"""

from __future__ import annotations

import hashlib
import json
import math
import platform
import re
from dataclasses import asdict, replace
from pathlib import Path

import numpy
import scipy

import smartchem
from experiments.sandbox_foundation import sim_api_v2alpha as sim
from smartchem.identity_parse import resolve_identity

LIMIT = 1 << 20
HERE = Path(__file__).resolve().parent
CALCITE = "calcite_closed_dissolution"
EXCHANGE = "unified_vinegar_bicarbonate"
EXCHANGE_ATOL = 1e-14  # mol, applied to the integrator's amount vector

# Compiler input, vessel, admissible interval in mol. A formula match checks
# composition and charge only. The reviewed world supplies species and phase.
_MATERIALS = {
    CALCITE: {
        "CaCO3(s)": ("formula:CaCO3", "cell", 0.001, 0.05),
        "H2O": ("smiles:O", "cell", 55.34, 55.34),
        "H+": ("formula:H^+", "cell", 1e-7, 1e-7),
        "OH-": ("formula:OH^-", "cell", 1e-7, 1e-7),
    },
    EXCHANGE: {
        "HAc": ("smiles:CC(=O)O", "A", 0, 0.05),
        "NaHCO3(s)": ("formula:NaHCO3", "B", 0, 0.05),
        "HCO3-": ("formula:HCO3^-", "B", 0, 0.05),
        "Na+": ("formula:Na^+", "B", 0, 0.05),
    },
}


def encode(value) -> bytes:
    return json.dumps(
        value, sort_keys=True, allow_nan=False, separators=(",", ":")
    ).encode("ascii")


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON field")
    return obj


def _finite(token):
    number = float(token)
    if not math.isfinite(number):
        raise ValueError("expected finite numbers")
    if number == 0 and any(c in "123456789" for c in token.lower().partition("e")[0]):
        raise ValueError("numeric underflow")
    return number


def decode(raw: bytes) -> dict:
    if len(raw) > LIMIT:
        raise ValueError("file exceeds one MiB")
    try:
        obj = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique,
            parse_float=_finite,
            parse_constant=_finite,
        )
        if type(obj) is not dict:
            raise ValueError("expected a JSON object")
        if len(encode(obj)) > LIMIT:
            raise ValueError("canonical form exceeds one MiB")
        return obj
    except RecursionError as exc:
        raise ValueError("excessive JSON nesting") from exc


def demos() -> list[dict]:
    return [decode(p.read_bytes()) for p in sorted((HERE / "demos").glob("*.json"))]


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _source_pin():
    root = HERE.parents[1]
    sandbox = root / "experiments" / "sandbox_foundation"
    paths = [Path(__file__), *(root / "smartchem").rglob("*.py"), *sandbox.glob("*.py")]
    for suffix in ("*.py", "*.dat"):
        paths.extend((sandbox / "benchmarks").rglob(suffix))
    return _sha(
        encode({p.relative_to(root).as_posix(): _sha(p.read_bytes()) for p in paths})
    )


# Long-lived notebooks must restart after source edits. This check assumes
# a trusted, fresh import, with no stale bytecode or runtime monkeypatches.
_IMPORTED_SOURCE = _source_pin()


def _fields(obj, names):
    if type(obj) is not dict or set(obj) != set(names.split()):
        raise ValueError(f"expected exactly these fields: {names}")


def _quantity(x, lo, hi, unit):
    if type(x) not in (int, float) or not lo <= x <= hi:
        raise ValueError(f"expected a quantity in [{lo}, {hi}] {unit}")
    return float(x)


def _inventory(items, world):
    materials = _MATERIALS[world]
    if type(items) is not list or len(items) != len(materials):
        raise ValueError("expected the complete inventory for the selected model")
    stock = {}
    for item in items:
        _fields(item, "compartment species phase amount_mol")
        name = item["species"]
        if type(name) is not str or name not in materials or name in stock:
            raise ValueError("unknown or repeated material")
        _, compartment, lo, hi = materials[name]
        if item["compartment"] != compartment or type(item["phase"]) is not str:
            raise ValueError("wrong vessel or invalid phase")
        amount = _quantity(item["amount_mol"], lo, hi, "mol")
        # Apply the kernel's half-inventory resolution principle at input
        # too. Other slots with the same elements can hide complete loss.
        if world == EXCHANGE and 0 < amount <= 2 * EXCHANGE_ATOL:
            raise ValueError(
                "inventory below input resolution, enter zero or more than 2e-14 mol"
            )
        stock[name] = sim.SpeciesInventory(compartment, name, item["phase"], amount)
    if world == EXCHANGE and stock["Na+"].amount_mol != stock["HCO3-"].amount_mol:
        raise ValueError("dissolved sodium and bicarbonate must be equimolar")
    return tuple(stock.values())


def _compile_materials(spec, catalog):
    bindings = []
    for inv in spec.initial:
        text = _MATERIALS[spec.model.world][inv.species][0]
        resolved = resolve_identity(text)
        species = catalog[inv.species]
        if (
            dict(resolved.formula.counts) != dict(species.composition)
            or resolved.formula.charge != species.charge
            or inv.phase != species.phase.value
        ):
            raise ValueError("compiler and physical species disagree")
        bindings.append(
            {
                "input": text,
                "identity_layer": resolved.receipt.identity_layer,
                "species": inv.species,
                "phase": inv.phase,
                "compartment": inv.compartment,
                "charge": species.charge,
                "elements": dict(species.composition),
            }
        )
    return bindings


def compile_spec(spec: dict) -> sim.SimulationSpec:
    """Parse a strict, bounded experiment and delegate phase, world and solver checks."""
    _fields(spec, "schema world model temperature_K volumes_L initial schedule scheme")
    world, model = spec["world"], spec["model"]
    if spec["schema"] != "vitriol/1" or world not in (CALCITE, EXCHANGE):
        raise ValueError("unsupported schema or world")
    _quantity(spec["temperature_K"], 298.15, 298.15, "K")
    volumes = spec["volumes_L"]
    if world == CALCITE:
        _fields(volumes, "cell")
        _quantity(volumes["cell"], 1, 1, "L")
        params = sim.CalciteParams(
            constants_mode=model, standard_state_basis="converted_to_molar"
        )
    else:
        _fields(volumes, "A B gas")
        if model not in ("ideal", "davies"):
            raise ValueError("unsupported activity model")
        params = sim.UnifiedParams(
            activity_model=model,
            **{
                f"V_{key}_L": _quantity(volume, 0.5, 2, "L")
                for key, volume in volumes.items()
            },
        )
    stages = spec["schedule"]
    if type(stages) is not list or not 1 <= len(stages) <= 3:
        raise ValueError("declare one to three stages")
    schedule = []
    for stage in stages:
        _fields(stage, "name duration_s n_steps transport_mode vented")
        if type(stage["name"]) is not str or not re.fullmatch(
            "[A-Za-z][A-Za-z0-9 _-]{0,23}", stage["name"]
        ):
            raise ValueError("invalid stage name")
        _quantity(stage["duration_s"], 0.1, 6000 if world == CALCITE else 60, "s")
        if type(stage["n_steps"]) is not int or stage["n_steps"] < 1:
            raise ValueError("positive integer step count required")
        schedule.append(sim.BoundaryPhase(**stage))
    if sum(p.n_steps for p in schedule) > 64:
        raise ValueError("schedule exceeds 64 steps")
    return sim.SimulationSpec(
        sim.ModelSpec(world, params),
        _inventory(spec["initial"], world),
        sim.BoundarySchedule(tuple(schedule)),
        sim.SolverOptions(
            scheme=spec["scheme"], atol=1e-18 if world == CALCITE else EXCHANGE_ATOL
        ),
    )


def _integrate(compiled):
    res = sim.run(compiled)
    if any(
        rc.positivity_resolution_limited or not rc.positivity_held
        for rc in res.receipts
    ):
        raise ValueError(
            "positivity unresolved or violated at the declared inventory scale"
        )
    if res.admitted_tier in ("REFUSED", "OUT_OF_DOMAIN") or any(
        rc.admitted_tier in ("REFUSED", "OUT_OF_DOMAIN")
        or rc.execution_identity_basis != "AUDITED_BUILTIN"
        for rc in res.receipts
    ):
        raise ValueError("refused phase or unaudited execution")
    for rung in ("NUMERICALLY_EXECUTABLE", "WITHIN_DECLARED_FORMULA_DOMAIN"):
        if res.validation_ladder[rung]["holds"] is not True:
            raise ValueError(f"model refused at {rung}")
    if not all(math.isfinite(x) for f in res.frames for x in f.amounts.values()):
        raise ValueError("nonfinite sampled inventory")
    return res


def _solvent_account(result, compiled, catalog):
    """Separate start projection and venting from the inclusive legacy change.

    Only the exchange world uses an implicit solvent. No independent water flux
    is integrated. These differences also include numerical residuals. Neutral
    water cannot carry a net charge, so never assign a charge residual to it.
    """
    start = {
        f"{inv.compartment}/{inv.species}": inv.amount_mol for inv in compiled.initial
    }
    for index, receipt in enumerate(result["receipts"]):
        receipt["implicit_water"] = None
        if not receipt["reservoir_exchange"]:
            continue
        frames = [f for f in result["frames"] if f["phase_index"] == index]
        first, last = frames[0], frames[-1]
        projection = {}
        inferred = {}
        for element in ("H", "O"):
            projection[element] = math.fsum(
                (n - start.get(slot, 0.0))
                * dict(catalog[slot.split("/")[1]].composition).get(element, 0)
                for slot, n in first["amounts_mol"].items()
            )
            inferred[element] = (
                receipt["raw_material_change"][element]
                - receipt["external_flux"][element]
            )
        receipt["implicit_water"] = {
            "start_projection_mol": projection,
            "inferred_after_start_mol": inferred,
            "basis": "Post-projection change minus integrated external flux. Includes numerical residuals.",
            "independently_verified": False,
        }
        # Reproduce the declared start of the next phase, excluding the
        # preceding stage's separately recorded roundoff corrections.
        start = dict(last["amounts_mol"])
        for event in result["stitch_events"]:
            if event["time_s"] == last["time_s"]:
                start[f"{event['compartment']}/{event['species']}"] += event["added_mol"]


def run(spec: dict) -> dict:
    """Run at requested resolution and twice the steps, retaining the requested output."""
    spec = decode(encode(spec))
    compiled = compile_spec(spec)
    catalog = sim._species_catalog(compiled.model.world)
    materials = _compile_materials(compiled, catalog)
    source = _source_pin()
    if source != _IMPORTED_SOURCE:
        raise ValueError("source changed after import, restart the Python process")
    base = _integrate(compiled)
    phases = tuple(replace(p, n_steps=2 * p.n_steps) for p in compiled.schedule.phases)
    fine = _integrate(replace(compiled, schedule=sim.BoundarySchedule(phases)))
    if source != _source_pin():
        raise ValueError("source changed during execution")
    # Same schedule endpoints, raw amounts before any roundoff stitch.
    delta = {
        "/".join(k): abs(v - fine.final_frame.amounts[k])
        for k, v in base.final_frame.amounts.items()
    }
    result = sim.result_to_dict(base)
    _solvent_account(result, compiled, catalog)
    result["materials"] = materials
    result["phases"] = {
        key: catalog[key.split("/")[1]].phase.value
        for key in result["frames"][0]["amounts_mol"]
    }
    for frame in result["frames"]:
        frame["concentrations_mol_L"] = {
            key: n / spec["volumes_L"][key.split("/")[0]]
            for key, n in frame["amounts_mol"].items()
            if result["phases"][key] == "aqueous"
        }
    verification = {
        "schema": "vitriol-receipt/1",
        "source_sha256": source,
        "spec_sha256": _sha(encode(spec)),
        "runtime": {
            "python": platform.python_version(),
            "numpy": numpy.__version__,
            "scipy": scipy.__version__,
            "smartchem": smartchem.__version__,
        },
        "solver": asdict(compiled.solver),
        "disposition": "MODELED",
        "observation": "all macro steps including both faces of each phase transition",
        "uncertainty": "UNKNOWN",
        "empirical": "UNVERIFIED",
        "state_error_method": "maximum absolute endpoint difference on doubling steps, estimate only",
        "state_error_estimate_mol": max(delta.values()),
        "endpoint_differences_mol": delta,
        "refined_run_digest": fine.identities["run_digest"],
        "reference_scope": "Earlier model benchmarks only. No independent reference for this run.",
    }
    record = {"spec": spec, "result": result, "verification": verification}
    verification["record_sha256"] = _sha(encode(record))
    return decode(encode(record))


def replay(record: dict, *, expected_sha256: str | None = None) -> dict:
    """Recompute from the bounded input and compare the entire canonical record."""
    _fields(record, "spec result verification")
    fresh = run(record["spec"])
    if (
        expected_sha256 is not None
        and fresh["verification"]["record_sha256"] != expected_sha256
    ):
        raise ValueError("external record pin mismatch")
    if encode(record) != encode(fresh):
        raise ValueError(
            "replay mismatch in specification, source, environment or output"
        )
    return fresh
