"""One formal proton relocation and an optional, independent aqueous stock draft."""

from dataclasses import asdict
from fractions import Fraction
from pathlib import Path

from experiments import vitriol_marked as marked
from experiments.principia import history, history_interface
from smartchem.contracts import canonical_digest
from smartchem.smiles import resonance_identity

from . import core, world

SCHEMA = "vitriol-bridge/1"
_CARDS = (
    ("acetic_acid", "Acetic acid", "CC(=O)O"),
    ("water", "Water", "O"),
    ("acetate", "Acetate", "CC(=O)[O-]"),
    ("hydronium", "Hydronium", "[OH3+]"),
)
_RULE = marked.ProtonTransfer(
    "transfer",
    "Formal relocation to water",
    ("acetic_acid", "water"),
    ("acetate", "hydronium"),
    3,
    0,
    3,
)


def _source():
    pins = marked._file_digests()
    physical = world._source()
    if pins != marked._IMPORTED_DIGESTS or physical != world._IMPORTED:
        raise ValueError("bridge dependency changed after import")
    return core._sha(
        core.encode(
            {
                "bridge": core._sha(Path(__file__).read_bytes()),
                "marked": pins,
                "world": physical,
            }
        )
    )


_IMPORTED = _source()


def example():
    """The dose is supplied independently of the formal molecular coefficients."""
    return {
        "schema": SCHEMA,
        "operation": "set_acid_stock",
        "initial": {"acetic_acid": 1, "water": 1},
        "stock": {
            "identity": "smiles:CC(=O)O",
            "phase": "aqueous",
            "at": 0,
            "amount": 10,
            "unit": "mmol",
        },
        "world": world.example("acetate"),
    }


def _check_graphs(molecules, witness):
    # Explicit-H reference in local component order, independent of the parser
    # and the proposal routine. Bond edit sites use concatenated input indices.
    acetate = ((0, 1, 1), (0, 4, 1), (0, 5, 1), (0, 6, 1), (1, 2, 2), (1, 3, 1))
    water = ((0, 1, 1), (0, 2, 1))
    reference = (
        ("CCOOHHHH", {}, acetate + ((3, 7, 1),)),
        ("OHH", {}, water),
        ("CCOOHHH", {3: -1}, acetate),
        ("OHHH", {0: 1}, water + ((0, 3, 1),)),
    )
    for m, (elements, charges, edges) in zip(molecules, reference, strict=True):
        atoms = [(a.element, a.charge, a.isotope) for a in m.atoms]
        expected = [(el, charges.get(i, 0), None) for i, el in enumerate(elements)]
        bonds = sorted((b.i, b.j, b.order) for b in m.bonds)
        if (
            m.tetrahedral
            or m.directions
            or any(a.aromatic_spelling for a in m.atoms)
            or core.encode([atoms, bonds]) != core.encode([expected, edges])
        ):
            raise ValueError("marked graph differs from reference")
    expected_map = marked.GraphTransport(
        (0, 1, 2, 3, 4, 5, 6, 10, 7, 8, 9),
        (0, 0, 0, -1, 0, 0, 0, 0, 1, 0, 0),
        ((3, 7, 1, 0), (7, 8, 0, 1)),
    )
    if core.encode(asdict(witness)) != core.encode(asdict(expected_map)):
        raise ValueError("unexpected proton transfer witness")


def _formal(initial):
    core._fields(initial, "acetic_acid water")
    molecules = {key: marked.parse_marked_smiles(s) for key, _, s in _CARDS}
    before = tuple(molecules[k] for k in _RULE.inputs)
    after = tuple(molecules[k] for k in _RULE.outputs)
    witness = marked._propose(before, after, _RULE)
    _check_graphs(before + after, witness)
    if not marked._valid_transfer(before, after, witness):
        raise ValueError("invalid marked transfer")

    materials = {}
    for key, molecule in molecules.items():
        identity = marked.IDENTITY.key(molecule)
        if identity is None:
            raise ValueError("unresolved marked identity")
        materials[key] = history.Material(identity, "UNKNOWN", "closed virtual stock")
    if len(set(materials.values())) != 4:
        raise ValueError("aliased material identities")

    def side(names):
        return history.inventory({materials[k]: 1 for k in names})

    version = canonical_digest((SCHEMA, _CARDS, _RULE, _IMPORTED))
    event = history.ReactionEvent(
        _RULE.mark,
        _RULE.label,
        version,
        canonical_digest((_RULE, before, after, witness)),
        history.EventKind.PROPOSED,
        side(_RULE.inputs),
        side(_RULE.outputs),
    )
    source = history.SourceRelation(
        SCHEMA, version, "closed virtual stock", (), (event,)
    )
    provider = marked._Provider(
        molecules, materials, {event.mark: witness}, {event.mark: event}, source
    )
    interface = history_interface.compile_inventory_interface(
        source,
        (event.mark,),
        trusted_source_digest=source.digest,
        kinds=frozenset({history.EventKind.PROPOSED}),
        event_limit=1,
    )
    stock = provider.stock(initial)
    final = history.forward_incidence(event, stock)
    if (
        final is None
        or history.reciprocal_incidence(event, final) != stock
        or interface.apply(stock) != final
        or interface.required != event.inputs
    ):
        raise ValueError("inconsistent joint inventory")
    return dict(
        **marked._edge(provider, _RULE),
        status="FORMAL_CANDIDATE",
        model="NO_MODEL",
        source_digest=source.digest,
        nodes=[marked._node(provider, *row) for row in _CARDS],
        inverse_atom_map=[
            witness.atom_map.index(i) for i in range(len(witness.atom_map))
        ],
        initial=provider.counts(stock),
        required=provider.counts(interface.required),
        final=provider.counts(final),
        units="molecule copies",
        round_trip=True,
    )


def _project(request, formal):
    # Admit the original first. Never repair an invalid declaration by overwriting it.
    _, (draft, _, _, bindings, _) = world._bound_require(request["world"])
    family = draft["family"]
    if family not in ("acetate", "exchange"):
        raise ValueError("expected an acetate or exchange world")
    stock = request["stock"]
    core._fields(stock, "identity phase at amount unit")
    acid = formal["nodes"][0]
    binding = bindings["acid"]
    if not (
        acid["id"] == formal["inputs"][0] == "acetic_acid"
        and stock["identity"]
        == binding["identity"]
        == "smiles:" + acid["smiles"]
        == "smiles:CC(=O)O"
        and stock["phase"] == binding["phase"] == "aqueous"
        and binding["identity_layer"] == "CONSTITUTION"
        and binding["elements"] == {"C": 2, "H": 4, "O": 2}
        and binding["charge"] == acid["charge"] == 0
        and binding["targets"] == (["A"] if family == "acetate" else ["HAc"])
    ):
        raise ValueError("expected the unlabelled aqueous acetic acid input")
    # Also compare the actual registry constitution to the lossy legacy
    # projection. A same-formula isomer may pass element and charge checks.
    molecule = core.resolve_identity(binding["identity"]).molecule
    if molecule is None or resonance_identity(molecule) != acid["legacy"]["identity"]:
        raise ValueError("registry constitution does not match the marked acid")
    if type(stock["amount"]) not in (int, float) or stock["amount"] <= 0:
        raise ValueError("supply an independent positive amount")
    at = stock["at"]
    row = {
        "material": "acid",
        "at": at,
        "amount": stock["amount"],
        "unit": stock["unit"],
    }
    rows = draft["inventory"]
    previous = None
    for index, old in enumerate(rows):
        if old["material"] == "acid" and old["at"] == at:
            previous = old
            rows[index] = row
            break
    else:
        rows.append(row)

    status, (projected, native, _, matched, quantities) = world._bound_require(draft)
    q = next(x for x in quantities if x["material"] == "acid" and x["at"] == at)
    received = (
        native["initial_mol"]["A"][at]
        if family == "acetate"
        else next(r["amount_mol"] for r in native["initial"] if r["species"] == "HAc")
    )
    exact = (
        Fraction(str(stock["amount"]))
        / {"mol": 1, "mmol": 1000, "umol": 1000000}[stock["unit"]]
    )
    if (
        matched != bindings
        or received != float(exact)
        or q["exact_mol"] != str(exact)
        or q["binary64_error_mol"] != str(Fraction(received) - exact)
    ):
        raise ValueError("inconsistent native stock projection")
    projection = dict(
        **q,
        identity=stock["identity"],
        marked_identity=acid["identity"],
        phase=stock["phase"],
        amount=stock["amount"],
        unit=stock["unit"],
        previous=previous,
        targets=binding["targets"],
        losses=[
            "Water becomes implicit solvent. Its formal count is discarded.",
            "The formal products and atom map are omitted. The user supplies the dose and phase.",
            "World identity retains constitution only. No isotope labels are admitted.",
        ],
    )
    return projected, status.report(), projection


def run(request):
    """Validate both domains. Never solve or infer physical laws from a formal map."""
    if _source() != _IMPORTED:
        raise ValueError("bridge source changed after import")
    req = world._snapshot(request)
    requested = core.encode(req)
    core._fields(req, "schema operation initial stock world")
    if req["schema"] != SCHEMA or req["operation"] not in (
        "set_acid_stock",
        "infer_rates",
    ):
        raise ValueError("unsupported bridge operation")
    formal = _formal(req["initial"])
    projected, admission, projection = _project(req, formal)
    if core.encode(req) != requested:
        raise ValueError("bridge request changed during validation")
    decision = "ADMITTED"
    if req["operation"] == "infer_rates":
        projected = admission = projection = None
        decision = "NO_MODEL"
    checks = {
        "schema": SCHEMA,
        "source_sha256": _IMPORTED,
        "request_sha256": core._sha(requested),
        "world_sha256": core._sha(core.encode(projected))
        if projected is not None
        else None,
        "mechanism": "NO_MODEL",
        "uncertainty": "UNKNOWN",
        "empirical": "UNVERIFIED",
        "disposition": "DRAFT_ONLY",
    }
    result = {
        "request": req,
        "formal": formal,
        "decision": decision,
        "admission": admission,
        "projection": projection,
        "world": projected,
        "verification": checks,
    }
    if _source() != _IMPORTED:
        raise ValueError("bridge source changed during projection")
    checks["record_sha256"] = core._sha(core.encode(result))
    return world._snapshot(result)


def replay(record, expected_sha256=None):
    """Regenerate the entire draft and optionally compare to a separately held pin."""
    saved = world._snapshot(record)
    core._fields(
        saved, "request formal decision admission projection world verification"
    )
    fresh = run(saved["request"])
    if expected_sha256 is not None and (
        type(expected_sha256) is not str
        or expected_sha256 != fresh["verification"]["record_sha256"]
    ):
        raise ValueError("bridge record pin mismatch")
    if core.encode(saved) != core.encode(fresh):
        raise ValueError("bridge record replay mismatch")
    return fresh
