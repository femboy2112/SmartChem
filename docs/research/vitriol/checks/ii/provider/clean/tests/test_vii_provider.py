"""Spec-first examples for the second, closed formal relation."""
import pytest

from experiments import vitriol_provider as vp


def test_late_water_and_full_inverse():
    request = {
        "schema": "vitriol-formal/1",
        "operation": "recompile",
        "initial": {"A/fumarate": 1, "B/water18": 1},
        "marks": ["B/move18", "A/S18"],
    }
    assert vp.example() == request
    forward = vp.run(request)
    graph = forward["result"]
    assert graph["frames"] == [
        request["initial"], {"A/fumarate": 1, "A/water18": 1}, {"A/S18": 1},
    ]
    assert graph["required"] == request["initial"]
    reverse = {**request, "operation": "decompile", "final": graph["final"]}
    del reverse["initial"]
    assert vp.run(reverse)["result"] == graph
    assert vp.replay(forward) == forward
    with pytest.raises(ValueError):
        vp.run({**request, "marks": request["marks"][::-1]})


def test_signed_stock_interface_and_all_splits():
    from experiments.principia.history import EventKind
    from experiments.principia.history_interface import compile_inventory_interface

    initial = {"B/water": 2, "A/fumarate": 2, "A/water18": 1, "B/fumarate": 1}
    word = ["B/move", "A/R", "B/move", "A/R", "A/move18", "B/S18"]
    result = vp.run({**vp.example(), "initial": initial, "marks": word})["result"]
    assert result["required"] == initial
    assert result["final"] == {"A/R": 2, "B/S18": 1}
    assert result["change"] == {**{k: -n for k, n in initial.items()}, **result["final"]}
    assert result["model"] == "NO_MODEL"
    provider, _ = vp._provider()

    def interface(letters):
        return compile_inventory_interface(
            provider.source, tuple(letters), trusted_source_digest=provider.source.digest,
            kinds=frozenset({EventKind.PROPOSED}), event_limit=6,
        )

    for cut in range(7):
        assert interface(word[:cut]).then(interface(word[cut:])) == interface(word)
    with pytest.raises(ValueError, match="missing joint"):
        vp.run({**vp.example(), "initial": {**initial, "B/water": 1}, "marks": word})
    with pytest.raises(ValueError, match="missing joint"):
        vp.run({"operation": "decompile", "schema": vp.SCHEMA, "final": {"A/R": 2}, "marks": word})
    loop = vp.run({**vp.example(), "marks": ["B/move18", "A/move18"] * 2})["result"]
    assert loop["required"] == {"B/water18": 1}
    assert loop["change"] == {}
    empty = vp.run({**vp.example(), "marks": [], "initial": {}})["result"]
    assert empty["required"] == {} and empty["frames"] == [{}]


def test_distinct_marked_but_colliding_legacy_identities():
    graph = vp.run(vp.example())["result"]
    nodes = {n["id"]: n for n in graph["nodes"]}
    malates = [nodes["A/" + name] for name in ("R", "S", "R18", "S18")]
    assert len({n["identity"] for n in malates}) == 4
    assert len({n["legacy"]["identity"] for n in malates}) == 1
    assert len({n["legacy"]["source_digest"] for n in malates}) == 4
    assert nodes["A/S"]["identity"] == nodes["B/S"]["identity"]
    assert nodes["A/water"]["legacy"]["identity"] == nodes["A/water18"]["legacy"]["identity"]
    assert nodes["A/water"]["identity"] != nodes["A/water18"]["identity"]
    assert all(n["phase"] == "UNKNOWN" for n in nodes.values())
    assert nodes["A/water"]["configuration"] == "ABSENT"
    assert nodes["A/fumarate"]["configuration"] == "DECLARED"
    assert set(nodes["A/S18"]["legacy"]["losses"]) == {
        "isotope-declarations", "per-atom-formal-charge", "localized-bond-order-authority",
        "configuration-declarations", "configuration-resolution",
    }


@pytest.mark.parametrize(("key", "smiles", "status"), [
    ("fumarate", r"[O-]C(=O)/C=C\C(=O)[O-]", "DECLARED"),  # Z
    ("fumarate", "[O-]C(=O)C=CC(=O)[O-]", "UNKNOWN"),
    ("fumarate", r"[O-]C(=O)/C(\[H])=C/C(=O)[O-]", "CONTRADICTORY"),
    ("S18", "[O-]C(=O)[C@H]([18OH])CC(=O)[O-]", "DECLARED"),
    ("S18", "[O-]C(=O)C([18OH])CC(=O)[O-]", "UNKNOWN"),
    ("S18", "[O-]C(=O)[C@@H](O)CC(=[18O])[O-]", "DECLARED"),
    ("S18", "O=C([O-])[C@@H]([18OH])CC(=O)[O-]", "DECLARED"),
    ("S", "[O-]C(=O)[C@@](O)(C)C(=O)[O-]", "UNKNOWN"),
    ("water", "[2H]O", "ABSENT"),
])
def test_registry_substitution_rejected_before_history(monkeypatch, key, smiles, status):
    m = vp.carrier.parse_marked_smiles(smiles)
    assert vp.marked.IDENTITY.configuration(m).status.value == status
    mutant = tuple((k, label, smiles if k == key else source) for k, label, source in vp._SPECIES)
    monkeypatch.setattr(vp, "_SPECIES", mutant)
    with pytest.raises(ValueError, match="incorrect atoms|unresolved identity"):
        vp.run(vp.example())


@pytest.mark.parametrize("mutation", ["omit", "append", "H", "charge", "bool"])
def test_generated_map_mutations(monkeypatch, mutation):
    from dataclasses import replace

    propose = vp._propose

    def mutant(rule):
        witness = propose(rule)
        if rule.mark != "A/S18":
            return witness
        if mutation == "omit":
            return replace(witness, bond_edits=witness.bond_edits[:-1])
        if mutation == "append":
            return replace(witness, bond_edits=witness.bond_edits + ((11, 12, 0, 1),))
        if mutation == "H":
            # Permuting both methylene H and the sites of both edits would
            # still balance the formula, charge and graph. Lineage must bind.
            mapping = list(witness.atom_map)
            mapping[9], mapping[12] = mapping[12], mapping[9]
            assert vp.carrier._check_edits(
                vp.marked._join(tuple(vp.carrier.parse_marked_smiles(vp._SPECIES[i][2]) for i in (0, 2))),
                vp.carrier.parse_marked_smiles(vp._SPECIES[5][2]), replace(witness, atom_map=tuple(mapping)),
            )
            return replace(witness, atom_map=tuple(mapping))
        if mutation == "charge":
            return replace(witness, charge_shifts=(1, -1) + (0,) * 11)
        return replace(witness, atom_map=(False, *witness.atom_map[1:]))

    monkeypatch.setattr(vp, "_propose", mutant)
    with pytest.raises(ValueError, match="atom"):
        vp.run(vp.example())


def test_wrong_location_and_prefix_verifier():
    from dataclasses import replace

    provider, rules = vp._provider()
    rule = replace(rules["B/move18"], outputs=("B/water18",))
    with pytest.raises(ValueError, match="location"):
        vp.checks.check_map(rule.mark, rule.inputs, rule.outputs, provider.maps[rule.mark])
    request = vp.example()
    graph = vp.run(request)["result"]
    marks = tuple(request["marks"])
    with pytest.raises(ValueError, match="prefix"):
        vp.checks.check_prefixes(marks, graph["frames"], {}, graph["change"])
    graph["frames"][1]["A/water18"] = 2
    with pytest.raises(ValueError, match="intermediate"):
        vp.checks.check_prefixes(marks, graph["frames"], graph["required"], graph["change"])


def test_typed_draft_requires_pinned_route_and_has_no_model():
    from experiments.principia.history import EventKind

    record = vp.run(vp.example())
    pin = record["verification"]["record_sha256"]
    draft = vp.draft(record, expected_sha256=pin)
    assert draft.model == "NO_MODEL" and draft.units == "molecule copies"
    assert all(event.kind is EventKind.PROPOSED for event in draft.events)
    assert {m.compartment for m, _ in draft.initial} == {"A", "B"}
    assert draft.final == draft.events[-1].outputs
    material, count = draft.final[0]
    assert material.phase == "UNKNOWN" and count == 1
    by_id = {n["id"]: n for n in record["result"]["nodes"]}
    assert material.identity == by_id["A/S18"]["identity"]
    with pytest.raises(ValueError):
        vp.draft(record, expected_sha256=None)
    search = vp.run({"schema": vp.SCHEMA, "operation": "search", "initial": {},
                     "final": {}, "depth": 0, "work": 0})
    with pytest.raises(ValueError, match="recompile"):
        vp.draft(search, expected_sha256=search["verification"]["record_sha256"])
