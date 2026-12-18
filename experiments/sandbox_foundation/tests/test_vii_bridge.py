"""Hostile checks for formal acetic acid as a separately dosed material input."""

from copy import deepcopy
from dataclasses import replace
from fractions import Fraction
from hashlib import sha256

import pytest

from experiments import vitriol_marked as marked
from experiments.vitriol import bridge, core, world


def test_joint_inventory_and_map():
    request = bridge.example()
    request["initial"] = {"acetic_acid": 2, "water": 3}
    result = bridge.run(request)
    formal = result["formal"]
    assert formal["status"] == "FORMAL_CANDIDATE" and formal["model"] == "NO_MODEL"
    assert formal["initial"] == request["initial"]
    assert formal["required"] == {"acetic_acid": 1, "water": 1}
    assert formal["final"] == {
        "acetic_acid": 1,
        "water": 2,
        "acetate": 1,
        "hydronium": 1,
    }
    assert formal["round_trip"] and formal["units"] == "molecule copies"
    assert formal["atom_map"] == [0, 1, 2, 3, 4, 5, 6, 10, 7, 8, 9]
    assert [formal["inverse_atom_map"][j] for j in formal["atom_map"]] == list(
        range(11)
    )
    assert formal["bond_edits"] == [[3, 7, 1, 0], [7, 8, 0, 1]]
    assert formal["charge_shifts"] == [0, 0, 0, -1, 0, 0, 0, 0, 1, 0, 0]
    assert len({n["identity"] for n in formal["nodes"]}) == 4
    assert result["projection"]["marked_identity"] == formal["nodes"][0]["identity"]
    assert result["projection"]["exact_mol"] == "1/100"
    assert any("implicit solvent" in text for text in result["projection"]["losses"])
    assert any("products" in text for text in result["projection"]["losses"])
    checks = result["verification"]
    assert checks["disposition"] == "DRAFT_ONLY" and checks["empirical"] == "UNVERIFIED"
    assert checks["mechanism"] == "NO_MODEL" and checks["uncertainty"] == "UNKNOWN"
    assert checks["world_sha256"] == sha256(core.encode(result["world"])).hexdigest()
    assert (
        bridge.replay(world.decode(core.encode(result)), checks["record_sha256"])
        == result
    )


@pytest.mark.parametrize(
    "family,at,target,row",
    [
        ("exchange", "A", "HAc", 0),
        ("acetate", 8, "A", 4),
        ("acetate", 2, "A", None),
    ],
)
def test_only_selected_row_and_equivalent_units(family, at, target, row):
    request = bridge.example()
    request["world"] = world.example(family)
    original = deepcopy(request["world"])
    for amount, unit in [(10, "mmol"), (10000, "umol"), (0.01, "mol")]:
        request["stock"].update(at=at, amount=amount, unit=unit)
        result = bridge.run(request)
        assert request["world"] == original == result["request"]["world"]
        assert result["decision"] == result["admission"]["status"] == "ADMITTED"
        assert result["admission"] == world.check(result["world"]).report()
        expected = deepcopy(original)
        new = {"material": "acid", "at": at, "amount": amount, "unit": unit}
        prior = None
        if row is None:
            expected["inventory"].append(new)
        else:
            prior = expected["inventory"][row]
            expected["inventory"][row] = new
        assert core.encode(expected) == core.encode(result["world"])
        q = result["projection"]
        assert q["previous"] == prior and q["targets"] == [target]
        assert q["exact_mol"] == "1/100"
        assert Fraction(q["binary64_error_mol"]) == Fraction(0.01) - Fraction(1, 100)
        native = world.compile_spec(expected)
        if family == "exchange":
            assert native["initial"][0] == {
                "species": "HAc",
                "amount_mol": 0.01,
                "phase": "aqueous",
                "compartment": "A",
            }
        else:
            assert native["initial_mol"]["A"][at] == 0.01


def test_no_trajectory_or_inference(monkeypatch):
    def forbidden(*args):
        pytest.fail("unexpected trajectory")

    for module in (world, core, world.instrument, world.field):
        monkeypatch.setattr(module, "run", forbidden)
    request = bridge.example()
    assert bridge.run(request)["world"] is not None
    request["operation"] = "infer_rates"
    result = bridge.run(request)
    assert result["formal"]["status"] == "FORMAL_CANDIDATE"
    assert result["decision"] == "NO_MODEL"
    assert result["world"] is result["projection"] is result["admission"] is None
    assert result["verification"]["world_sha256"] is None
    assert bridge.replay(result) == result


@pytest.mark.parametrize(
    "initial",
    [
        {"acetic_acid": 1},
        {"water": 1},
        {"acid": 1, "water": 1},
        {"acetic_acid": True, "water": 1},
        {"acetic_acid": 1, "water": 0},
        {"acetic_acid": 10000, "water": 1},
        {"acetic_acid": 1, "water": 1, "hydronium": 1},
    ],
)
def test_refuse_untyped_or_incomplete_inventory(initial):
    with pytest.raises(ValueError):
        bridge.run({**bridge.example(), "initial": initial})


@pytest.mark.parametrize(
    "field,value",
    [
        ("identity", "acid"),
        ("identity", "formula:C2H4O2"),
        ("identity", "smiles:COC=O"),
        ("identity", "smiles:[13CH3]C(=O)O"),
        ("identity", "smiles:" + marked._SPECIES[0][2]),
        ("identity", "smiles:CC(=O)[O-]"),
        ("phase", "gas"),
        ("unit", "g"),
        ("amount", 0),
        ("amount", True),
        ("amount", 25.000001),
        ("amount", 1e-40),
        ("at", False),
        ("at", 0.0),
        ("at", 12),
        ("at", "A"),
        ("rate_s", 0.1),
    ],
)
def test_refuse_unsupported_draft(field, value):
    request = bridge.example()
    request["stock"][field] = value
    with pytest.raises(ValueError):
        bridge.run(request)


def test_refuse_original_even_if_edit_would_repair_it():
    request = bridge.example()
    request["world"]["inventory"][0]["amount"] = 0.026
    with pytest.raises(ValueError):
        bridge.run(request)
    for family in ("calcite", "tracer", "exchange"):
        with pytest.raises(ValueError):
            bridge.run({**request, "world": world.example(family)})


@pytest.mark.parametrize(
    "alteration",
    [
        {"atom_map": (0, 1, 2, 3, 4, 5, 6, 10, 7, 8, 8)},
        {"charge_shifts": (0, 0, -1, 0, 0, 0, 0, 0, 1, 0, 0)},
        {"bond_edits": ((2, 7, 1, 0), (7, 8, 0, 1))},
    ],
)
def test_hand_map_even_if_provider_were_permissive(monkeypatch, alteration):
    propose = marked._propose
    monkeypatch.setattr(
        marked, "_propose", lambda *a: replace(propose(*a), **alteration)
    )
    monkeypatch.setattr(marked, "_valid_transfer", lambda *a: True)
    with pytest.raises(ValueError, match="witness"):
        bridge.run(bridge.example())


def test_refuse_isotope_and_same_formula_registry_drift(monkeypatch):
    parse = marked.parse_marked_smiles
    with monkeypatch.context() as patch:
        patch.setattr(
            marked,
            "parse_marked_smiles",
            lambda s: parse("[13CH3]C(=O)O" if s == "CC(=O)O" else s),
        )
        with pytest.raises(ValueError, match="marked graph"):
            bridge.run(bridge.example())
    resolve = core.resolve_identity
    monkeypatch.setattr(
        core,
        "resolve_identity",
        lambda s: resolve("smiles:COC=O" if s == "smiles:CC(=O)O" else s),
    )
    with pytest.raises(ValueError, match="constitution"):
        bridge.run(bridge.example())


def test_refuse_unrelated_dose_or_stale_pin(monkeypatch):
    result = bridge.run(bridge.example())
    changed = deepcopy(result["request"])
    changed["stock"]["amount"] = 11
    with pytest.raises(ValueError, match="pin"):
        bridge.replay(bridge.run(changed), result["verification"]["record_sha256"])
    for key, field, new in [
        ("formal", "model", "KINETIC"),
        ("projection", "phase", "gas"),
        ("world", "model", "bogus"),
    ]:
        fake = deepcopy(result)
        fake[key][field] = new
        checks = fake["verification"]
        del checks["record_sha256"]
        checks["record_sha256"] = sha256(core.encode(fake)).hexdigest()
        with pytest.raises(ValueError, match="replay"):
            bridge.replay(fake)
    monkeypatch.setattr(marked, "_file_digests", lambda: ("stale",))
    with pytest.raises(ValueError, match="dependency changed"):
        bridge.replay(result)
