"""A local experiment dispatcher and closed, bulk-mixed aqueous fields.

Identical pairwise exchange of every dissolved species commutes with taking
linear component totals. Evolve those totals, then equilibrate each cell.
Nothing here models charged diffusion or finite-rate acid-base kinetics.
"""

import math
from fractions import Fraction
from pathlib import Path

from experiments.sandbox_foundation import coupled_equilibrium as laws
from experiments.sandbox_foundation import general_equilibrium as eq

from . import core, field

_LAWS = {"acetate-ideal": "ideal", "acetate-davies": "davies"}
_DOMAIN = (
    "Sealed, isothermal solution. A = total acetate, B = total inorganic carbon "
    "and equimolar Na+. Equal bulk exchange, instantaneous local equilibrium, "
    "implicit water. No gas, solid or thermal transport."
)
_CHARGE = {
    "H+": 1,
    "OH-": -1,
    "HAc": 0,
    "Ac-": -1,
    "HCO3-": -1,
    "CO3-2": -2,
    "CO2(aq)": 0,
    "Na+": 1,
}


def _source():
    return core._sha(
        core.encode(
            {
                "transport": field._source_pin(),
                "instrument.py": core._sha(Path(__file__).read_bytes()),
            }
        )
    )


_IMPORTED = _source()


def aqueous_example():
    """Two separated compartments joined through a valve after two seconds."""
    spec = field.example()
    spec.update(
        model="acetate-ideal",
        initial_mol={
            "A": [0.01, 0.01, 0, 0] * 3,
            "B": [0, 0, 0.005, 0.005] * 3,
            "S": [0] * 12,
        },
        conductance_L_s={"A": 0.25, "B": 0.25},
        reactive_cells=[],
        forward_s=0,
        reverse_s=0,
        dissolution_s=0,
    )
    return spec


def _child(native, dispatch):
    """Bind each delegated solve to the pre-dispatch input and expected authority."""
    expected = core.encode(native)
    if native["schema"] == field.SCHEMA:
        source = field._IMPORTED_SOURCE if native["model"] == "tracer" else _IMPORTED
    else:
        source = core._IMPORTED_SOURCE
    # Preserve the parent's declaration even if a solver mutates its input.
    child = dispatch(core.decode(expected))
    core._fields(child, "spec result verification")
    checks = child["verification"]
    if (
        type(checks) is not dict
        or type(child["result"]) is not dict
        or core.encode(child["spec"]) != expected
    ):
        raise ValueError("native child differs from the requested experiment")
    scope = {
        "source_sha256": source,
        "spec_sha256": core._sha(expected),
        "empirical": "UNVERIFIED",
        "uncertainty": "UNKNOWN",
        "disposition": "MODELED",
    }
    if any(checks.get(k) != v for k, v in scope.items()):
        raise ValueError("native child has incorrect source, specification or scope")
    own = dict(checks)
    pin = own.pop("record_sha256", None)
    if pin != core._sha(core.encode({**child, "verification": own})):
        raise ValueError("native child record digest mismatch")
    return child


def _check_initial(s, volume):
    # Exact wire decimals. Multiplying 0.025 by binary64 volume can admit
    # the first excess or refuse equality. Sampled solves have separate slack.
    if any(
        40 * Fraction(str(n)) > volume
        for key in ("A", "B")
        for n in s["initial_mol"][key]
    ):
        raise ValueError("component input exceeds 0.025 M")


def _transport(s):
    if s.get("model") not in tuple(_LAWS):
        raise ValueError("unsupported liquid model")
    projected = field.admit({**s, "model": "tracer"})
    if (
        any(s["initial_mol"]["S"])
        or s["reactive_cells"]
        or s["forward_s"]
        or s["reverse_s"]
        or s["dissolution_s"]
        or any(s["inlet_mol_s"])
        or any(s["outlet_L_s"])
        or s["conductance_L_s"]["A"] != s["conductance_L_s"]["B"]
    ):
        raise ValueError(
            "liquid fields require equal bulk exchange, sealed boundaries, zero solids and no kinetic terms"
        )
    _check_initial(s, Fraction(str(s["cell_volume_L"])))
    return projected


def _cell(op, v, a, b):
    if not (0 <= a / v <= 0.025 + 1e-14 and 0 <= b / v <= 0.025 + 1e-14):
        raise ValueError("transported component outside dilute liquid scope")
    state = op.speciate(
        {"acetate": a, "carbon": b, "sodium": b}, volume_L=v, temperature_K=298.15
    )
    accepted = (
        laws.SOLVED_WITHIN_IDEAL_MODEL
        if op.activity_model == "ideal"
        else laws.SOLVED_WITHIN_ADMITTED_ACTIVITY_MODEL
    )
    if (
        state.structural_tier != eq.STRUCTURALLY_CONSERVING
        or state.solver_verdict != accepted
    ):
        raise ValueError("unresolved local equilibrium")
    c = {k: x / v for k, x in state.species_amounts.items()}
    if c.keys() != _CHARGE.keys() or not all(
        math.isfinite(x) and x >= 0 for x in c.values()
    ):
        raise ValueError("invalid aqueous species")
    residual = math.fsum(z * c[k] for k, z in _CHARGE.items())
    if (
        abs(residual) > 1e-10
        or abs(c["HAc"] + c["Ac-"] - a / v) > 1e-11
        or abs(c["CO2(aq)"] + c["HCO3-"] + c["CO3-2"] - b / v) > 1e-11
        or abs(c["Na+"] - b / v) > 1e-11
    ):
        raise ValueError("liquid component or charge mismatch")
    d = {
        key: state.derived[key]
        for key in (
            "pH_activity",
            "pH_concentration",
            "ionic_strength_M",
            "gamma_monovalent",
        )
    }
    if (
        not all(math.isfinite(x) for x in d.values())
        or not 0 <= d["ionic_strength_M"] <= 0.5
    ):
        raise ValueError("invalid local diagnostics")
    return c, {**d, "charge_residual_M": residual}


def _aqueous(s):
    if _source() != _IMPORTED:
        raise ValueError("source changed after import")
    # Enrich a private copy only after authenticating the complete tracer receipt.
    transported = field._snapshot(_child(_transport(s), field.run))
    v = s["cell_volume_L"]
    op = eq.MixedAcetateCarbonateEquilibriumOperator(activity_model=_LAWS[s["model"]])
    result = transported["result"]
    result["model_domain"] = _DOMAIN
    initial = {k: math.fsum(s["initial_mol"][k]) for k in ("A", "B")}
    cache = {}
    for frame in result["frames"]:
        amounts = frame["amounts_mol"]
        frame["component_change_mol"] = {
            k: math.fsum(amounts[k]) - initial[k] for k in initial
        }
        if any(abs(x) > 1e-11 for x in frame["component_change_mol"].values()) or any(
            amounts["S"]
        ):
            raise ValueError("component changed in sealed field")
        cells = []
        for pair in zip(amounts["A"], amounts["B"], strict=True):
            if pair not in cache:
                cache[pair] = _cell(op, v, *pair)
            cells.append(cache[pair])
        frame["aqueous"] = {
            "species_mol_L": {k: [c[k] for c, d in cells] for k in _CHARGE},
            **{k: [d[k] for c, d in cells] for k in cells[0][1]},
        }
    verification = transported["verification"]
    transport_pin = verification.pop("record_sha256")
    descriptor = op.descriptor()
    verification.update(
        spec_sha256=core._sha(core.encode(s)),
        source_sha256=_IMPORTED,
        transport_record_sha256=transport_pin,
        model_sha256=core._sha(core.encode([verification["model_sha256"], descriptor])),
        equilibrium=descriptor,
        parameters="Declared exchange and kernel equilibrium constants at 298.15 K",
        material="A and B conserved separately, Na tracks B. X is the redundant transport checksum A+B.",
        solid="S is constrained to zero",
        boundary="sealed",
        conversion="Instantaneous local aqueous equilibrium on the transported component totals",
        concentration=f"well-mixed cell, mol/L, {s['model']}",
        state_error_method=verification["state_error_method"]
        + " Only transported totals, no pH or aqueous species error bound.",
    )
    if _source() != _IMPORTED:
        raise ValueError("source changed during computation")
    record = {"spec": s, "result": result, "verification": verification}
    verification["record_sha256"] = core._sha(core.encode(record))
    return field._snapshot(record)


def _schema(obj):
    if type(obj) is not dict or obj.get("schema") not in ("vitriol/1", field.SCHEMA):
        raise ValueError("unsupported experiment schema")
    return obj["schema"]


def run(spec):
    """Run an admitted experiment without inferring a model from chemical names."""
    if _schema(spec) == "vitriol/1":
        return core.run(spec)
    s = field._snapshot(spec)
    return field.run(s) if s.get("model") == "tracer" else _aqueous(s)


def replay(record, *, expected_sha256=None):
    """Recompute the full experiment, optionally with an external identity pin."""
    core._fields(record, "spec result verification")
    if _schema(record["spec"]) == "vitriol/1":
        return core.replay(record, expected_sha256=expected_sha256)
    saved = field._snapshot(record)
    fresh = run(saved["spec"])
    if expected_sha256 is not None and (
        type(expected_sha256) is not str
        or fresh["verification"]["record_sha256"] != expected_sha256
    ):
        raise ValueError("external record pin mismatch")
    if core.encode(saved) != core.encode(fresh):
        raise ValueError("field record differs from recomputation")
    return fresh
