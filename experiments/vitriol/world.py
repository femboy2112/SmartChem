"""Compile a bounded, unit-explicit world to one existing laboratory law.

The registry is closed. Its material IDs describe inputs, not post-equilibrium
species. The formal search provider grants no physical model by implication.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

from . import core, field, geometry, instrument

SCHEMA = "vitriol-world/1"
_UNITS = {"mol": 1, "mmol": 1000, "umol": 1000000}
_GRID = ("tracer", "acetate")
_WORLD = {"exchange": core.EXCHANGE, "calcite": core.CALCITE}
_FIELDS = (
    "schema family model temperature_K inventory system schedule observe uncertainty"
)
_DIMENSIONS = ("edge_m", "thickness_m", "diffusivity_m2_s")


@dataclass(frozen=True)
class Material:
    label: str
    identity: str
    phase: str
    compartment: str
    min_mol: float
    max_mol: float
    targets: tuple[str, ...]

    def description(self):
        return {**asdict(self), "fixed": self.min_mol == self.max_mol}


@dataclass(frozen=True)
class Family:
    label: str
    scope: str
    models: tuple[str, ...]
    materials: dict[str, Material]


def _native(world, label, phase, *targets):
    identity, compartment, lo, hi = core._MATERIALS[world][targets[0]]
    return Material(label, identity, phase, compartment, lo, hi, targets)


def _registry():
    acid = _native(core.EXCHANGE, "Acetic acid", "aqueous", "HAc")
    bicarbonate = Material(
        "Dissolved sodium bicarbonate",
        "formula:NaHCO3",
        "aqueous",
        "B",
        0,
        0.05,
        ("Na+", "HCO3-"),
    )
    return {
        "calcite": Family(
            "Closed calcite",
            "One litre, converted molar basis. Fixed water and initial ions.",
            ("nominal", "phreeqc_effective"),
            {
                "calcite": _native(core.CALCITE, "Calcite", "solid", "CaCO3(s)"),
                "water": _native(core.CALCITE, "Water", "pure_liquid", "H2O"),
                "proton": _native(core.CALCITE, "Hydrogen ion", "aqueous", "H+"),
                "hydroxide": _native(core.CALCITE, "Hydroxide", "aqueous", "OH-"),
            },
        ),
        "exchange": Family(
            "Carbonate exchange",
            "Two liquids with headspace. Sodium is paired with initial bicarbonate.",
            ("ideal", "davies"),
            {
                "acid": acid,
                "solid": _native(
                    core.EXCHANGE, "Sodium bicarbonate", "solid", "NaHCO3(s)"
                ),
                "bicarbonate": bicarbonate,
            },
        ),
        "tracer": Family(
            "Switched tracer",
            "Illustrative A and B conversion and release from S. Synthetic rates.",
            ("tracer",),
            {
                k: Material(
                    "Tracer " + k,
                    "illustrative:" + k,
                    "solid" if k == "S" else "aqueous",
                    "grid",
                    0,
                    0.1,
                    (k,),
                )
                for k in ("A", "B", "S")
            },
        ),
        "acetate": Family(
            "Equilibrated liquids",
            instrument._DOMAIN,
            tuple(instrument._LAWS),
            {
                "acid": Material(
                    acid.label, acid.identity, "aqueous", "grid", 0, 0.05, ("A",)
                ),
                "bicarbonate": Material(
                    bicarbonate.label,
                    bicarbonate.identity,
                    "aqueous",
                    "grid",
                    0,
                    0.05,
                    ("B",),
                ),
            },
        ),
    }


@dataclass(frozen=True)
class Decision:
    stage: str
    status: str
    detail: str


@dataclass(frozen=True)
class Admission:
    decisions: tuple[Decision, ...]
    target_schema: str | None

    @property
    def accepted(self):
        return self.target_schema is not None

    def report(self):
        return {
            "status": "ADMITTED" if self.accepted else "REFUSED",
            "decisions": [asdict(d) for d in self.decisions],
            "target_schema": self.target_schema,
        }


def example(family):
    """An editable declaration, independent of any previous execution."""
    registry = _registry()
    if type(family) is not str or family not in registry:
        raise ValueError("unknown family")
    inventory = []

    def add(key, at, x):
        inventory.append({"material": key, "at": at, "amount": x, "unit": "mol"})

    if family in _GRID:
        native = field.example() if family == "tracer" else instrument.aqueous_example()
        amounts = native.pop("initial_mol")
        for key, item in registry[family].materials.items():
            for i, n in enumerate(amounts[item.targets[0]]):
                if n:
                    add(key, i, n)
        schedule = native.pop("stages")
        system = {
            k: v
            for k, v in native.items()
            if k not in ("schema", "model", "temperature_K")
        }
    else:
        native = next(
            x["spec"] for x in core.demos() if x["spec"]["world"] == _WORLD[family]
        )
        amounts = {r["species"]: r["amount_mol"] for r in native["initial"]}
        for key, item in registry[family].materials.items():
            add(key, item.compartment, amounts[item.targets[0]])
        schedule = native["schedule"]
        system = {k: native[k] for k in ("scheme", "volumes_L")}
    return {
        "schema": SCHEMA,
        "family": family,
        "model": native["model"],
        "temperature_K": 298.15,
        "inventory": inventory,
        "system": system,
        "schedule": schedule,
        "observe": "all-samples",
        "uncertainty": "unknown",
    }


def catalog():
    return {
        "schema": "vitriol-world-catalog/1",
        "families": {
            name: {
                "label": f.label,
                "scope": f.scope,
                "models": list(f.models),
                "materials": {
                    key: item.description() for key, item in f.materials.items()
                },
                "example": example(name),
            }
            for name, f in _registry().items()
        },
    }


def _source():
    return core._sha(
        core.encode(
            {
                "geometry": geometry._source(),
                "world": core._sha(Path(__file__).read_bytes()),
            }
        )
    )


_IMPORTED = _source()


def decode(raw: bytes) -> dict:
    """Accept decimals whose magnitude is recovered by the native JSON writer.

    In particular, the admission test may not first round an over-limit value
    down to its boundary. Python callers supplying floats have already chosen
    represented values. Use this entry point for untrusted text.
    """
    if type(raw) is not bytes or len(raw) > core.LIMIT:
        raise ValueError("expected at most one MiB of JSON bytes")

    def number(token):
        if len(token) > 128:
            raise ValueError("numeric token too long")
        value = core._finite(token)
        try:
            if Decimal(token) != Decimal(str(value)):
                raise ValueError("excess decimal precision for the native wire")
        except InvalidOperation as error:
            raise ValueError("invalid decimal value") from error
        return value

    def integer(token):
        if len(token) > 21:
            raise ValueError("integer token too long")
        return int(token)

    try:
        data = json.loads(
            raw.decode("utf-8"),
            parse_float=number,
            parse_int=integer,
            parse_constant=core._finite,
            object_pairs_hook=core._unique,
        )
    except RecursionError as error:
        raise ValueError("excessive JSON nesting") from error
    return _snapshot(data)


def _snapshot(data):
    # A bounded tree walk before encoding prevents exponential Python aliases.
    left = 150_000

    def visit(x, depth=0):
        nonlocal left
        left -= 1
        if depth > 30 or left < 0:
            raise ValueError("world exceeds size or nesting budget")
        if type(x) is dict:
            for k, v in x.items():
                if type(k) is not str:
                    raise ValueError("expected text keys")
                visit(k, depth + 1)
                visit(v, depth + 1)
        elif type(x) is list:
            for v in x:
                visit(v, depth + 1)
        elif type(x) is str:
            left -= len(x) // 8
            if left < 0:
                raise ValueError("world text too long")
        elif x is not None and type(x) not in (int, float, bool):
            raise ValueError("expected plain data")
        elif type(x) is int and x.bit_length() > 64:
            raise ValueError("expected bounded integer")

    visit(data)
    return core.decode(core.encode(data))


def _parse(data):
    s = _snapshot(data)
    core._fields(s, _FIELDS)
    if s["schema"] != SCHEMA or type(s["system"]) is not dict:
        raise ValueError("expected vitriol-world/1 system")
    if type(s["inventory"]) is not list or len(s["inventory"]) > 108:
        raise ValueError("expected up to 108 initial material entries")
    if type(s["schedule"]) is not list or not 1 <= len(s["schedule"]) <= 4:
        raise ValueError("expected one to four stages")
    for row in s["inventory"]:
        core._fields(row, "material at amount unit")
        if (
            type(row["unit"]) is not str
            or row["unit"] not in _UNITS
            or type(row["amount"]) not in (float, int)
        ):
            raise ValueError("expected numeric mol, mmol or umol")
    return s


def _identify(s):
    family = s["family"]
    reg = _registry()
    if type(family) is not str or family not in reg:
        raise ValueError("unknown family")
    materials = reg[family].materials
    grid = family in _GRID
    if grid:
        nx, ny = (field._integer(s["system"].get(k), 1, 8, k) for k in ("nx", "ny"))
        if nx * ny > 36:
            raise ValueError("at most 36 cells")
    stock = {}
    for row in s["inventory"]:
        key, at = row["material"], row["at"]
        if type(key) is not str or key not in materials:
            raise ValueError("unregistered material")
        item = materials[key]
        if grid:
            field._integer(at, 0, nx * ny - 1, "material location")
        elif at != item.compartment:
            raise ValueError("material not admitted in this compartment")
        if (key, at) in stock:
            raise ValueError("duplicate material and location")
        exact = Fraction(str(row["amount"])) / _UNITS[row["unit"]]
        if not Fraction(str(item.min_mol)) <= exact <= Fraction(str(item.max_mol)):
            raise ValueError(f"amount outside admitted molar inventory for {key}")
        if grid and 0 < exact < Fraction(1, 100000000):
            raise ValueError("grid inventory below 1e-8 mol")
        if family == "exchange" and 0 < exact <= Fraction("2e-14"):
            raise ValueError("input below exchange resolution")
        value = float(exact)
        if exact and not value:
            raise ValueError("unit projection underflow")
        stock[key, at] = exact
    bindings = {}
    for key, item in materials.items():
        if item.min_mol and (key, item.compartment) not in stock:
            raise ValueError(f"required material missing: {key}")
        binding = {
            "identity": item.identity,
            "phase": item.phase,
            "targets": list(item.targets),
        }
        if family == "tracer":
            binding["identity_layer"] = "ILLUSTRATIVE"
        else:
            identity = core.resolve_identity(item.identity)
            binding.update(
                identity_layer=identity.receipt.identity_layer,
                elements=dict(identity.formula.counts),
                charge=identity.formula.charge,
            )
        bindings[key] = binding
    return reg[family], stock, bindings


def _admit(s, family, stock):
    name, model, sys = s["family"], s["model"], s["system"]
    if model not in family.models:
        raise ValueError("unsupported model for this family")
    if s["observe"] != "all-samples" or s["uncertainty"] != "unknown":
        raise ValueError("only complete samples and unknown uncertainty supported")
    if s["temperature_K"] != 298.15:
        raise ValueError("requires isothermal 298.15 K")
    base = {"model": model, "temperature_K": 298.15}
    if name in _WORLD:
        core._fields(sys, "scheme volumes_L")
        if type(sys["scheme"]) is not str:
            raise ValueError("unsupported solver scheme")
        for stage in s["schedule"]:
            core._fields(stage, "name duration_s n_steps transport_mode vented")
            if (
                type(stage["transport_mode"]) is not str
                or type(stage["vented"]) is not bool
            ):
                raise ValueError(
                    "expected a declared transport mode and a boolean vent"
                )
        catalog = core.sim._species_catalog(_WORLD[name])
        initial = []
        for key, item in family.materials.items():
            amount = float(stock.get((key, item.compartment), 0))
            for k in item.targets:
                initial.append(
                    {
                        "compartment": item.compartment,
                        "species": k,
                        "phase": item.phase,
                        "amount_mol": amount,
                    }
                )
        native = dict(
            **base,
            **sys,
            schema="vitriol/1",
            world=_WORLD[name],
            initial=initial,
            schedule=s["schedule"],
        )
        core._compile_materials(core.compile_spec(native), catalog)
        return native, None
    fields = set(field.example()) - {
        "schema",
        "temperature_K",
        "model",
        "initial_mol",
        "stages",
    }
    dimensional = any(k in sys for k in _DIMENSIONS)
    if dimensional:
        fields = (fields - {"cell_volume_L", "conductance_L_s"}) | set(_DIMENSIONS)
    core._fields(sys, " ".join(sorted(fields)))
    amounts = {k: [0.0] * (sys["nx"] * sys["ny"]) for k in ("A", "B", "S")}
    for (key, i), exact in stock.items():
        amounts[family.materials[key].targets[0]][i] = float(exact)
    native = dict(
        **base,
        schema=field.SCHEMA,
        initial_mol=amounts,
        stages=s["schedule"],
        **{k: v for k, v in sys.items() if k not in _DIMENSIONS},
    )
    metrics = None
    if dimensional:
        shape = {
            "schema": geometry.SCHEMA,
            "field": native,
            **{k: sys[k] for k in _DIMENSIONS},
        }
        native = geometry.compile_spec(shape)
        metrics = geometry.metrics(shape)
    if name == "acetate":
        instrument._transport(native)
        volume = Fraction(str(native["cell_volume_L"]))
        if dimensional:
            volume = (
                1000
                * Fraction(str(sys["edge_m"])) ** 2
                * Fraction(str(sys["thickness_m"]))
            )
        if any(q > volume / 40 for q in stock.values()):
            raise ValueError("exact component concentration exceeds 0.025 M")
    else:
        field.admit(native)
    return native, metrics


def _plan(data):
    decisions = []
    stage = "schema"
    try:
        s = _parse(data)
        decisions.append(Decision(stage, "PASS", "Bounded world and amount units"))
        stage = "identity"
        family, stock, bindings = _identify(s)
        decisions.append(
            Decision(
                stage,
                "PASS",
                "Registered inputs and locations. Formula matches do not imply structure.",
            )
        )
        stage = "admission"
        native, metrics = _admit(s, family, stock)
        decisions.append(Decision(stage, "PASS", family.scope))
    except ValueError as error:
        decisions.append(Decision(stage, "REFUSED", str(error)[:240]))
        return Admission(tuple(decisions), None), None
    projection = [
        {
            "material": key,
            "at": at,
            "exact_mol": str(q),
            "binary64_error_mol": str(Fraction(float(q)) - q),
        }
        for (key, at), q in sorted(stock.items())
    ]
    return Admission(tuple(decisions), native["schema"]), (
        s,
        native,
        metrics,
        bindings,
        projection,
    )


def check(data) -> Admission:
    """Stop before integration. A positive decision does not certify a solve."""
    return _plan(data)[0]


@dataclass(frozen=True)
class _PlannedAdmission(Admission):
    """Private binding for the returned native specification and its derived metadata."""

    plan_sha256: str


def _require(data):
    status, plan = _plan(data)
    if plan is None:
        refusal = status.decisions[-1]
        raise ValueError(f"{refusal.stage}: {refusal.detail}")
    bound = _PlannedAdmission(
        status.decisions, status.target_schema, core._sha(core.encode(plan))
    )
    return bound, plan


def _bound_require(data):
    """Check the declaration on both sides of the delegated admission.

    The detached input protects callers from in-place edits. A second
    admission can legitimately change the acid stock, so each call must
    take its own snapshot before any lowering or inventory processing.
    """
    try:
        submitted = _snapshot(data)
    except ValueError as error:
        raise ValueError(f"schema: {str(error)[:240]}") from error
    expected = core.encode(submitted)
    status, plan = _require(submitted)
    declaration, native, _, _, _ = plan
    if (
        core.encode(submitted) != expected
        or core.encode(declaration) != expected
        or type(status) is not _PlannedAdmission
        or status.plan_sha256 != core._sha(core.encode(plan))
        or not status.accepted
        or status.target_schema != native["schema"]
        or any(d.status != "PASS" for d in status.decisions)
    ):
        raise ValueError("world admission differs from the requested declaration")
    return status, plan


def compile_spec(data):
    """Lower an admitted declaration to existing vessel or field input."""
    return _bound_require(data)[1][1]


def run(data):
    """Return both the original declaration and the complete native receipt."""
    if _source() != _IMPORTED:
        raise ValueError("world source changed since import")
    status, (s, native, metrics, bindings, projection) = _bound_require(data)
    try:
        child = instrument._child(native, instrument.run)
    except (ValueError, ArithmeticError, RuntimeError) as error:
        raise ValueError(f"solve refused: {error}") from error
    if _source() != _IMPORTED:
        raise ValueError("world source changed while running")
    verification = {
        "schema": "vitriol-world-receipt/1",
        "source_sha256": _IMPORTED,
        "world_sha256": core._sha(core.encode(s)),
        "native_record_sha256": child["verification"]["record_sha256"],
        "decisions": status.report()["decisions"]
        + [asdict(Decision("solve", "PASS", "Native record returned"))],
        "bindings": bindings,
        "amount_projection": projection,
        "geometry": metrics,
        "observation": "all-samples",
        "disposition": "MODELED",
        "uncertainty": "UNKNOWN",
        "empirical": "UNVERIFIED",
    }
    record = {"world": s, "record": child, "verification": verification}
    verification["record_sha256"] = core._sha(core.encode(record))
    return _snapshot(record)


def replay(record, *, expected_sha256=None):
    saved = _snapshot(record)
    core._fields(saved, "world record verification")
    fresh = run(saved["world"])
    if expected_sha256 is not None and (
        type(expected_sha256) is not str
        or fresh["verification"]["record_sha256"] != expected_sha256
    ):
        raise ValueError("world record pin mismatch")
    if core.encode(saved) != core.encode(fresh):
        raise ValueError("world record mismatch")
    return fresh
