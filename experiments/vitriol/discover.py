"""One-step formal paths from a finite, local collection of named materials.

A text query selects reviewed declarations. No input is interpreted as a
reaction, structure, external reference or instruction for a physical solver.
"""

from collections import Counter
from pathlib import Path

from experiments import vitriol_marked as marked
from experiments import vitriol_provider as addition

from . import bridge, core, formula_card, world

SCHEMA = "vitriol-discover/1"
MAX_QUERY = 96
_SCOPE = (
    "One formal step at a time. All listed inputs are required together. "
    "The atom maps balance the drawings. They cannot tell you whether a change happens."
)

# The formulas are labels for this finite index. The marked source spellings
# below select the actual structures, including isotope and stereochemistry.
_LABELS = {
    "water": ("H2O", ()),
    "sucrose": ("C12H22O11", ("table sugar", "sugar", "saccharose")),
    "acetic_acid": ("C2H4O2", ("ethanoic acid",)),
    "acetate": ("C2H3O2-", ("ethanoate", "acetate ion")),
    "sodium_bicarbonate": (
        "NaHCO3",
        ("baking soda", "sodium hydrogen carbonate", "bicarbonate of soda"),
    ),
    "bicarbonate": ("HCO3-", ("hydrogen carbonate", "bicarbonate ion")),
    "carbonic": ("H2CO3", ()),
    "hydronium": ("H3O+", ("hydronium ion",)),
    "calcite": ("CaCO3", ("calcium carbonate",)),
    "acid": ("[13C]C2H6O3", ("13C-lactic acid",)),
    "lactate": ("[13C]C2H5O3-", ("13C-lactate",)),
    "fumarate": ("C4H2O4^2-", ("fumarate", "fumarate ion")),
    "water18": ("H2[18O]", ("18O-water", "oxygen-18 water")),
    "S": ("C4H4O5^2-", ("malate", "S-malate")),
    "R": ("C4H4O5^2-", ("malate", "R-malate")),
    "S18": ("C4H4O4[18O]^2-", ("malate", "18O-malate", "S-malate-18O")),
    "R18": ("C4H4O4[18O]^2-", ("malate", "18O-malate", "R-malate-18O")),
}
# Formula spellings must never enter the case-insensitive name index.
# CH3CoOH contains cobalt. CH3COOH contains a second carbon and oxygen.
_FORMULA_ALIASES = {
    "water": ("H₂O",),
    "acetic_acid": ("CH3COOH",),
    "acetate": ("CH3COO-",),
    "bicarbonate": ("HCO3^-",),
    "hydronium": ("H3O^+",),
    "fumarate": ("C4H2O4²⁻",),
    "water18": ("H2¹⁸O",),
    "S": ("C4H4O5²⁻",),
    "R": ("C4H4O5²⁻",),
}
_MATERIALS = (
    ("sucrose", "Sucrose", None),
    ("sodium_bicarbonate", "Sodium bicarbonate", None),
    ("calcite", "Calcite", None),
)
_DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉⁺⁻−", "0123456789+--")


def _source():
    addition._check_source()
    if bridge._source() != bridge._IMPORTED:
        raise ValueError("bridge source changed after import")
    return core._sha(
        core.encode(
            [
                core._sha(Path(__file__).read_bytes()),
                bridge._IMPORTED,
                addition._PIN,
                formula_card.source(),
            ]
        )
    )


_IMPORTED = _source()


def _check():
    if _source() != _IMPORTED:
        raise ValueError("discovery source changed after import")


def _cards():
    declarations = {}
    for key, name, smiles in (
        marked._SPECIES + bridge._CARDS + addition._SPECIES + _MATERIALS
    ):
        if declarations.setdefault(key, (name, smiles)) != (name, smiles):
            raise ValueError("providers disagree about a shared material")
    if declarations.keys() != _LABELS.keys():
        raise ValueError("incomplete discovery index")
    for key, (formula, aliases) in _LABELS.items():
        name, smiles = declarations[key]
        yield {
            "id": key,
            "name": name,
            "formula": formula,
            "aliases": list(aliases + _FORMULA_ALIASES.get(key, ())),
            "smiles": smiles,
        }


def catalog():
    """Local names, aliases, formulas and exact SMILES spellings for the selector."""
    _check()
    return {
        "schema": SCHEMA,
        "materials": list(_cards()),
        "scope": _SCOPE,
        "max_query": MAX_QUERY,
        "source_sha256": _IMPORTED,
    }


def _lookup(query, cards):
    kind, sep, text = query.strip().partition(":")
    if not sep:
        kind, text = "", kind
    kind, text = kind.lower(), text.strip()
    if not text:
        return [], "NONE"
    matches = []
    hit = "NONE"
    # Fold subscripts and signs on both sides. Preserve element case and
    # superscript isotope digits, including when an alias mixes the two.
    formula = text.translate(_DIGITS)
    for row in cards:
        # SMILES, unlike names, are case sensitive. Never lower-case SMILES,
        # drop a stereochemical mark or erase an isotope to force a match.
        if kind in ("", "smiles") and text == row["smiles"]:
            hit = "SMILES"
        elif kind in ("", "formula") and (
            formula == row["formula"]
            or any(
                formula == spelling.translate(_DIGITS)
                for spelling in _FORMULA_ALIASES.get(row["id"], ())
            )
        ):
            hit = "FORMULA"
        elif kind in ("", "name") and text.casefold() in {
            x.casefold() for x in (row["name"], *_LABELS[row["id"]][1])
        }:
            hit = "NAME"
        else:
            continue
        matches.append(row["id"])
    return matches, hit


def _rules():
    for rule in marked.RULES:
        yield marked.SCHEMA, rule
    yield bridge.SCHEMA, bridge._RULE
    # One local compartment, no relocation steps. The two orientations
    # and oxygen labels are distinct events even when formulas coincide.
    for rule in addition._rules():
        if rule.mark.startswith("A/") and len(rule.inputs) == 2:
            yield addition.SCHEMA, rule


def _native(provider, rule):
    """Keep the provider's inventory, configuration and atom-map checks."""
    initial, final = dict(Counter(rule.inputs)), dict(Counter(rule.outputs))
    if provider == marked.SCHEMA:
        record = marked.recompile(initial, (rule.mark,))
        previous = marked.decompile(final, (rule.mark,))
    elif provider == addition.SCHEMA:
        req = {"schema": provider, "marks": [rule.mark]}
        record = addition.run({**req, "operation": "recompile", "initial": initial})[
            "result"
        ]
        previous = addition.run({**req, "operation": "decompile", "final": final})[
            "result"
        ]
    elif provider == bridge.SCHEMA:
        # This projection validates an independently tabulated map and
        # reciprocal inventory internally, with no world or stock injection.
        record = bridge._formal(initial)
        previous = None
    else:
        raise ValueError("unknown candidate provider")
    if previous is not None and core.encode(record) != core.encode(previous):
        raise ValueError("forward and backward executions disagree")
    edge = record if provider == bridge.SCHEMA else record["edges"][0]
    # A valid sibling execution cannot satisfy this question.
    if (
        record["status"] != "FORMAL_CANDIDATE"
        or record["round_trip"] is not True
        or edge["id"] != rule.mark
        or edge["inputs"] != list(rule.inputs)
        or edge["outputs"] != list(rule.outputs)
        or core.encode([record["initial"], record["required"], record["final"]])
        != core.encode([initial, initial, final])
    ):
        raise ValueError("formal provider returned a different step")
    return record, edge


def _ids(side):
    return [key.removeprefix("A/") for key in side]


def _path(provider, rule, cards):
    record, edge = _native(provider, rule)
    inputs, outputs = _ids(rule.inputs), _ids(rule.outputs)
    # Node order in the proof is exactly the component order of the map.
    # Keep native location-qualified IDs in addition to the display IDs.
    registry = {n["id"]: n for n in record["nodes"]}
    nodes = []
    for key in (*rule.inputs, *rule.outputs):
        node = registry[key]
        display = key.removeprefix("A/")
        if node["smiles"] != cards[display]["smiles"]:
            raise ValueError("provider and selector disagree on the marked structure")
        nodes.append({**node, "material": display})

    mapping = edge["atom_map"]
    size = sum(len(node["atoms"]) for node in nodes[: len(inputs)])
    if (
        len(mapping) != size
        or sum(len(node["atoms"]) for node in nodes[len(inputs) :]) != size
        or any(type(i) is not int for i in mapping)
        or sorted(mapping) != list(range(size))
    ):
        raise ValueError("incomplete atom map")
    inverse = [mapping.index(i) for i in range(size)]
    if core.encode(edge.get("inverse_atom_map", inverse)) != core.encode(inverse):
        raise ValueError("inconsistent inverse map")
    proof = {
        **edge,
        "provider": provider,
        "source_digest": record["source_digest"],
        "nodes": nodes,
        "required": record["required"],
        "final": record["final"],
        "units": "molecule copies",
        "inverse_atom_map": inverse,
        "round_trip": True,
    }
    if provider == addition.SCHEMA:
        label = "Add water across a double bond"
    else:
        label = "Pass one proton to " + cards[inputs[1]]["name"].lower()
    return {
        "id": provider + "/" + rule.mark,
        "label": label,
        "inputs": inputs,
        "outputs": outputs,
        "required": dict(Counter(inputs)),
        "proof": proof,
        "status": "FORMAL_CANDIDATE",
        "model": "NO_MODEL",
        "inverse_verified": True,
        "reversible": False,
        "physical_reversibility": "UNKNOWN",
    }


def _message(query, matches, hit, paths):
    if not matches:
        if query.strip().casefold() == "vinegar":
            return "Vinegar is a mixture. Look up Acetic acid to explore one component."
        if query.strip().casefold() in ("lactic acid", "lactate"):
            return "This collection only has carbon-13 examples. Choose ¹³C-lactic acid or ¹³C-lactate."
        return "I couldn't find that in this collection. Choose a listed name or try its exact formula or SMILES."
    if len(matches) > 1:
        return "Several entries match. Choose one to keep the shape and isotope label clear."
    (key,) = matches
    if key == "sodium_bicarbonate":
        return "Baking soda is a salt. Look up Bicarbonate to explore one of its ions separately."
    if key == "calcite":
        return "Calcite is one form of calcium carbonate. The workbench has a separate model for it."
    if not paths:
        return "Only sucrose is listed here for this formula. Explore its sugar and water model."
    if hit == "FORMULA":
        return "One entry here has that formula. Other structures can share a formula. Check the selected name."
    return _SCOPE


def run(spec):
    """List the incident edges for one unambiguous catalog hit, keeping both sides intact."""
    _check()
    req = world._snapshot(spec)
    core._fields(req, "schema query")
    query = req["query"]
    if (
        req["schema"] != SCHEMA
        or type(query) is not str
        or len(query) > MAX_QUERY
        or not query.isprintable()
    ):
        raise ValueError(
            "expected vitriol-discover/1 and up to 96 printable characters"
        )
    cards = {card["id"]: card for card in _cards()}
    matches, hit = _lookup(query, cards.values())
    paths = []
    if len(matches) == 1:
        paths = [
            _path(provider, rule, cards)
            for provider, rule in _rules()
            if matches[0] in _ids(rule.inputs + rule.outputs)
        ]
    result = {
        "status": "UNKNOWN"
        if not matches
        else "MATCH"
        if len(matches) == 1
        else "AMBIGUOUS",
        "matches": matches,
        "match_by": hit,
        "paths": paths,
        "message": _message(query, matches, hit, paths),
        "scope": _SCOPE,
    }
    # Only a composition, never a new catalog identity or an edge. In
    # particular the listed SMILES O is water, but formula:O is oxygen.
    token = query.strip()
    kind, separator, formula = token.partition(":")
    composition = None
    if separator and kind.casefold() == "formula":
        composition = formula_card.read(formula.strip())
    elif not separator and (not matches or hit == "FORMULA"):
        composition = formula_card.read(token)
    if composition is not None:
        result["composition"] = composition
        if not matches:
            result["message"] = (
                "Read as a formula only. The same counts can describe different "
                "structures. I have no checked reaction or mixture for this entry."
            )
    checks = {
        "source_sha256": _IMPORTED,
        "spec_sha256": core._sha(core.encode(req)),
        "disposition": "FORMAL_ONLY",
        "empirical": "UNVERIFIED",
        "mechanism": "NO_MODEL",
        "uncertainty": "UNKNOWN",
    }
    record = {"spec": req, "result": result, "verification": checks}
    _check()
    checks["record_sha256"] = core._sha(core.encode(record))
    return world._snapshot(record)


def replay(record, *, expected_sha256=None):
    """Recompute the complete response, optionally against a separately saved record pin."""
    saved = world._snapshot(record)
    core._fields(saved, "spec result verification")
    fresh = run(saved["spec"])
    if expected_sha256 is not None and (
        type(expected_sha256) is not str
        or expected_sha256 != fresh["verification"]["record_sha256"]
    ):
        raise ValueError("discovery pin mismatch")
    if core.encode(saved) != core.encode(fresh):
        raise ValueError("discovery replay mismatch")
    return fresh
