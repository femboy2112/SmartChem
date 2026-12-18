"""Finite catalog controls. Reconstruct both sides without invoking the path builder."""

from collections import Counter
from copy import deepcopy

import pytest

from experiments import vitriol_marked as marked
from experiments import vitriol_provider as addition
from experiments.vitriol import bridge, core, discover, world

# Independent incidence, order and label expectation.
EDGES = (
    (("acid", "water"), ("lactate", "hydronium")),
    (("hydronium", "bicarbonate"), ("water", "carbonic")),
    (("acid", "bicarbonate"), ("lactate", "carbonic")),
    (("acetic_acid", "water"), ("acetate", "hydronium")),
    (("fumarate", "water"), ("R",)),
    (("fumarate", "water"), ("S",)),
    (("fumarate", "water18"), ("R18",)),
    (("fumarate", "water18"), ("S18",)),
)


def query(name):
    return discover.run({"schema": "vitriol-discover/1", "query": name})


def graph(nodes):
    atoms, bonds = [], {}
    for node in nodes:
        offset = len(atoms)
        for a, b, order in node["bonds"]:
            bonds[(a + offset, b + offset)] = order
        atoms.extend(node["atoms"])
        assert sum(x["charge"] for x in node["atoms"]) == node["charge"]
    return atoms, bonds


def check_atom_balance(path):
    p = path["proof"]
    assert p["round_trip"] is True
    assert path["reversible"] is False and path["inverse_verified"] is True
    assert path["physical_reversibility"] == "UNKNOWN"
    assert path["model"] == "NO_MODEL"
    assert p["required"] == dict(Counter(p["inputs"]))
    assert p["final"] == dict(Counter(p["outputs"]))
    assert path["required"] == dict(Counter(path["inputs"]))
    assert [n["id"] for n in p["nodes"]] == p["inputs"] + p["outputs"]
    assert [n["material"] for n in p["nodes"]] == path["inputs"] + path["outputs"]
    n = len(path["inputs"])
    src, old = graph(p["nodes"][:n])
    dst, new = graph(p["nodes"][n:])
    mapping = p["atom_map"]
    assert len(mapping) == len(src) == len(dst) == len(p["inverse_atom_map"])
    assert sum(p["charge_shifts"]) == 0
    for i, (j, delta) in enumerate(zip(mapping, p["charge_shifts"], strict=True)):
        assert p["inverse_atom_map"][j] == i
        assert {**src[i], "charge": src[i]["charge"] + delta} == dst[j]
    for a, b, before, after in p["bond_edits"]:
        assert old.pop((a, b), 0) == before
        if after:
            old[(a, b)] = after
    transported = {
        tuple(sorted((mapping[a], mapping[b]))): order for (a, b), order in old.items()
    }
    assert len(transported) == len(old) and transported == new


def test_all_oriented_paths_include_each_other_stock_and_coproduct():
    found = {}
    cards = discover.catalog()["materials"]
    assert len({m["id"] for m in cards}) == len(cards) == 17
    for row in cards:
        sid = row["id"]
        record = query(row["name"])
        assert len(core.encode(record)) < core.LIMIT
        result = record["result"]
        assert result["matches"] == [sid] and result["status"] == "MATCH"
        assert record["verification"]["empirical"] == "UNVERIFIED"
        assert record["verification"]["mechanism"] == "NO_MODEL"
        expected = [(a, b) for a, b in EDGES if sid in a + b]
        paths = result["paths"]
        assert [(tuple(p["inputs"]), tuple(p["outputs"])) for p in paths] == expected
        for path in paths:
            assert found.setdefault(path["id"], path) == path
            check_atom_balance(path)
    assert len(found) == len(EDGES)
    for path in found.values():
        p = path["proof"]
        if p["provider"] == marked.SCHEMA:
            native = marked.decompile(p["final"], (p["id"],))
            assert marked.verify(native, initial=p["required"], marks=(p["id"],))
        elif p["provider"] == addition.SCHEMA:
            native = addition.run(
                {
                    "schema": addition.SCHEMA,
                    "operation": "decompile",
                    "final": p["final"],
                    "marks": [p["id"]],
                }
            )["result"]
            assert (
                native["edges"][0]["configuration_edit"]["created"][1]
                == path["outputs"][0][0]
            )
        else:
            assert p["provider"] == bridge.SCHEMA
            native = bridge.run(bridge.example())["formal"]
        edge = native["edges"][0] if "edges" in native else native
        assert (
            native["initial"] == p["required"]
            and native["source_digest"] == p["source_digest"]
        )
        # The presentation adds one local material ID per native node.
        nodes = {n["id"]: n for n in native["nodes"]}
        assert [n["id"] for n in p["nodes"]] == edge["inputs"] + edge["outputs"]
        for node in p["nodes"]:
            assert {k: v for k, v in node.items() if k != "material"} == nodes[
                node["id"]
            ]
        for k, v in edge.items():
            if k != "nodes":
                assert core.encode(p[k]) == core.encode(v)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("   WaTer  ", "water"),
        ("table sugar", "sucrose"),
        ("C₁₂H₂₂O₁₁", "sucrose"),
        ("Baking soda", "sodium_bicarbonate"),
        ("NaHCO3", "sodium_bicarbonate"),
        ("HCO₃⁻", "bicarbonate"),
        ("CaCO3", "calcite"),
        ("SMILES: [OH3+]", "hydronium"),
        ("CC(=O)O", "acetic_acid"),
        ("name: ethanoate", "acetate"),
        ("[18OH2]", "water18"),
        ("[13CH3][C@H](O)C(=O)[O-]", "lactate"),
        ("[O-]C(=O)[C@H](O)CC(=O)[O-]", "R"),
        ("[O-]C(=O)[C@@H](O)CC(=O)[O-]", "S"),
    ],
)
def test_name_and_exact_graph_lookup(text, expected):
    result = query(text)["result"]
    assert result["matches"] == [expected]
    if expected == "sodium_bicarbonate":
        assert result["paths"] == [] and "Bicarbonate" in result["message"]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("malate", ["S", "R", "S18", "R18"]),
        ("formula:C4H4O5^2-", ["S", "R"]),
        ("18O-malate", ["S18", "R18"]),
    ],
)
def test_multiple_marked_forms_need_a_choice(text, expected):
    result = query(text)["result"]
    assert result["status"] == "AMBIGUOUS"
    assert result["matches"] == expected and result["paths"] == []


def test_composition_cannot_identify_an_isomer():
    result = query("formula:C2H4O2")["result"]
    assert result["matches"] == ["acetic_acid"]
    assert "Other structures" in result["message"]
    assert query("smiles:COC=O")["result"]["paths"] == []


@pytest.mark.parametrize(
    "text",
    [
        "",
        " ",
        "o",
        "smiles:o",
        "smiles:water",
        "formula:O",
        "vinegar",
        "lactate",
        "C3H6O3",
        "lactic acid",
        "[13CH3][C@@H](O)C(=O)O",
        "smiles:[O-]C(=O)/C=C\\C(=O)[O-]",
        "source:water",
        "../water",
        "file:///tmp/lookup",
        "<script>lookup()</script>",
    ],
)
def test_no_user_text_reaches_molecule_parser(text, monkeypatch):
    def forbidden(*args):
        raise AssertionError("query was parsed as molecule")

    monkeypatch.setattr(marked, "parse_marked_smiles", forbidden)
    monkeypatch.setattr(addition.carrier, "parse_marked_smiles", forbidden)
    result = query(text)["result"]
    assert result["status"] == "UNKNOWN" and result["matches"] == result["paths"] == []


@pytest.mark.parametrize(
    "bad", [1, True, None, [], {}, "water\n", "x" * 97, "\u202ewater", "\ud800"]
)
def test_bad_inputs(bad):
    with pytest.raises(ValueError):
        query(bad)


def test_hostile_fields_and_decode():
    with pytest.raises(ValueError):
        discover.run(
            {"schema": discover.SCHEMA, "query": "water", "provider": "untrusted"}
        )
    with pytest.raises(ValueError):
        discover.run({"schema": "discover/2", "query": "water"})
    with pytest.raises(ValueError):
        world.decode(
            b'{"schema":"vitriol-discover/1","query":"water","query":"calcite"}'
        )
    cycle = {}
    cycle["spec"] = cycle
    with pytest.raises(ValueError):
        discover.replay(cycle)


def test_canonical_record_identity_and_rehashed_mutations():
    first = query("Acetate")
    pin = first["verification"]["record_sha256"]
    assert (
        discover.replay(world.decode(core.encode(first)), expected_sha256=pin) == first
    )
    with pytest.raises(ValueError, match="pin"):
        discover.replay(query("Acetic acid"), expected_sha256=pin)
    for mutate in (
        lambda p: p["proof"]["atom_map"].reverse(),
        lambda p: p["proof"]["inverse_atom_map"].reverse(),
        lambda p: p["proof"]["required"].clear(),
        lambda p: p["outputs"].pop(),
        lambda p: p["proof"]["nodes"][0].update(identity="swapped"),
        lambda p: p.update(model="KNOWN"),
        lambda p: p.update(inverse_verified=1),
        lambda p: p["proof"]["charge_shifts"].__setitem__(0, False),
    ):
        record = deepcopy(first)
        mutate(record["result"]["paths"][0])
        checks = record["verification"]
        del checks["record_sha256"]
        checks["record_sha256"] = core._sha(core.encode(record))
        with pytest.raises(ValueError, match="replay mismatch"):
            discover.replay(record)


def test_provider_cannot_substitute_a_sibling(monkeypatch):
    foreign = marked.recompile({"acid": 1, "water": 1}, ("donate",))
    monkeypatch.setattr(marked, "decompile", lambda *a: foreign)
    monkeypatch.setattr(marked, "recompile", lambda *a: foreign)
    with pytest.raises(ValueError, match="different step"):
        query("bicarbonate")


def test_stale_source_guard(monkeypatch):
    record = query("calcite")
    monkeypatch.setattr(discover, "_IMPORTED", "0" * 64)
    for fn in (
        discover.catalog,
        lambda: query("water"),
        lambda: discover.replay(record),
    ):
        with pytest.raises(ValueError, match="source"):
            fn()


@pytest.mark.parametrize("text", [
    "CH3CoOH", "CH3CoO-", "name:CH3CoOH", "name:CH3CoO-",
    "h₂o", "HCo3^-", "h3o^+", "C4H2o4²⁻", "H2¹⁸o", "C4H4o5²⁻",
])
def test_formula_alias_must_retain_element_case(text):
    result = query(text)["result"]
    assert result["status"] == "UNKNOWN"
    assert result["matches"] == result["paths"] == []
    if text == "CH3CoOH":
        assert result["composition"]["atoms"] == {"C": 1, "Co": 1, "H": 4, "O": 1}


@pytest.mark.parametrize(("text", "matches"), [
    ("CH3COOH", ["acetic_acid"]), ("CH3COO-", ["acetate"]),
    ("H₂O", ["water"]), ("HCO3^-", ["bicarbonate"]), ("H3O^+", ["hydronium"]),
    ("C4H2O4²⁻", ["fumarate"]), ("H2¹⁸O", ["water18"]), ("C4H4O5²⁻", ["S", "R"]),
])
def test_exact_alias_is_a_formula(text, matches):
    for prefix in ("", "formula:"):
        result = query(prefix + text)["result"]
        assert result["matches"] == matches
        assert result["match_by"] == "FORMULA"
    assert not query("name:" + text)["result"]["matches"]


@pytest.mark.parametrize(("typed", "plain"), [
    ("CH₃COOH", "CH3COOH"),
    ("CH₃COO⁻", "CH3COO-"),
    ("H₂¹⁸O", "H2¹⁸O"),
    ("HCO₃^−", "HCO3^-"),
    ("C₄H₂O₄²⁻", "C4H2O4²⁻"),
    ("C₄H₄O₅²⁻", "C4H4O5²⁻"),
])
def test_subscripted_alias_keeps_all_paths_and_ambiguity(typed, plain):
    reference = query(plain)["result"]
    assert reference["match_by"] == "FORMULA"
    for prefix in ("", "formula:"):
        record = query(prefix + typed)
        assert record["spec"]["query"] == prefix + typed
        assert record["result"] == reference
    for prefix in ("name:", "smiles:"):
        assert query(prefix + typed)["result"]["matches"] == []


@pytest.mark.parametrize("typed", ["CH₃CoOH", "CH₃CoO⁻", "H₂¹⁸o", "H₂18O"])
def test_typography_cannot_replace_an_element_or_isotope(typed):
    for prefix in ("", "formula:"):
        result = query(prefix + typed)["result"]
        assert result["matches"] == result["paths"] == []
        if typed == "CH₃CoOH":
            assert result["composition"]["atoms"] == {"C": 1, "Co": 1, "H": 4, "O": 1}
