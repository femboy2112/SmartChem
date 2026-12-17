"""Specification and hostile controls for the closed formal proton-transfer provider."""
import json
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from itertools import product

import pytest

from experiments import vitriol_marked as vm
from experiments.principia.carrier import Knowledge, parse_marked_smiles
from smartchem.contracts import canonical_digest

START = {"acid": 1, "water": 1, "bicarbonate": 1}
END = {"lactate": 1, "water": 1, "carbonic": 1}
VIA = ("donate", "accept")
STRAIGHT = ("direct",)


def test_hydronium_orbit_requires_equivalent_termini():
    assert vm.IDENTITY.configuration(parse_marked_smiles("[OH3+]")).status is Knowledge.ABSENT
    assert vm.IDENTITY.key(parse_marked_smiles("[OH3+]")) == vm.IDENTITY.key(parse_marked_smiles("[H][O+]([H])[H]"))
    assert vm.IDENTITY.key(parse_marked_smiles("[OH+]([2H])[3H]")) is None
    assert vm.IDENTITY.key(parse_marked_smiles("C[O+](CO)CC")) is None


def test_round_trip_preserves_distinct_witnesses_for_identical_net_change():
    relay = vm.demo()
    assert relay == vm.recompile(START, VIA) == vm.decompile(END, VIA)
    assert relay["initial"] == relay["required"] == START and relay["final"] == END
    assert relay["status"] == "FORMAL_CANDIDATE"
    assert vm.verify(json.loads(json.dumps(relay)), initial=START, marks=VIA)
    direct = vm.decompile(END, STRAIGHT)
    assert direct["initial"] == START and direct["required"] == {"acid": 1, "bicarbonate": 1}
    assert direct["source_digest"] == relay["source_digest"]
    assert direct["receipt_digest"] != relay["receipt_digest"]
    assert not vm.verify(direct, initial=START, marks=VIA)
    with pytest.raises(ValueError):
        vm.recompile(direct["required"], VIA)
    with pytest.raises(ValueError):
        vm.decompile({"lactate": 1, "carbonic": 1}, VIA)
    with pytest.raises(ValueError):
        vm.recompile(START, VIA[::-1])
    assert vm.recompile({}, ()) == vm.decompile({}, ())
    repeated = vm.recompile(dict(START, acid=2, bicarbonate=2), VIA * 2)
    assert repeated["final"] == dict(END, lactate=2, carbonic=2)
    assert [e["id"] for e in repeated["edges"]] == list(VIA * 2)


def test_independent_formula_graph_and_label_checks_on_emitted_maps():
    # Hand-enumerated zero-based isotope and proton anchors. These constrain
    # atom continuity across components, including the relay's same H witness.
    relay = vm.demo()
    first, second = relay["edges"]
    assert first["atom_map"][0] == 0
    assert first["atom_map"][11] - 11 == 3
    assert second["atom_map"][3] == 7
    for route in (relay, vm.recompile(START, STRAIGHT)):
        nodes = {node["id"]: node for node in route["nodes"]}
        assert nodes["acid"]["configuration"] == nodes["lactate"]["configuration"] == "DECLARED"
        assert "isotope-declarations" in nodes["acid"]["legacy"]["losses"]
        assert "per-atom-formal-charge" in nodes["lactate"]["legacy"]["losses"]

        def join(ids, nodes=nodes):
            atoms, bonds = [], {}
            for name in ids:
                group = nodes[name]
                for i, j, order in group["bonds"]:
                    bonds[i + len(atoms), j + len(atoms)] = order
                atoms.extend(group["atoms"])
            return atoms, bonds

        for edge in route["edges"]:
            old, bonds = join(edge["inputs"])
            new, expected = join(edge["outputs"])
            mapping = edge["atom_map"]
            assert sorted(mapping) == list(range(len(new))) and len(mapping) == len(old)
            for i, j in enumerate(mapping):
                atom = dict(old[i], charge=old[i]["charge"] + edge["charge_shifts"][i])
                assert atom == new[j]
            assert old[0]["isotope"] == (13 if edge["id"] != "accept" else None)
            assert sum(edge["charge_shifts"]) == 0
            for i, j, before, after in edge["bond_edits"]:
                assert bonds.pop((i, j), 0) == before
                if after:
                    bonds[i, j] = after
            remapped = {tuple(sorted((mapping[i], mapping[j]))): order for (i, j), order in bonds.items()}
            assert remapped == expected


def test_same_edit_graph_cannot_erase_invert_or_relabel_the_centre():
    before = ("[13CH3][C@H](O)C(=O)O", "O")
    after = ("[13CH3][C@H](O)C(=O)[O-]", "[OH3+]")
    source = tuple(map(parse_marked_smiles, before))
    target = tuple(map(parse_marked_smiles, after))
    witness = vm._propose(source, target, vm.RULES[0])
    assert vm._valid_transfer(source, target, witness)
    for spelling in (
        after[0].replace("@", "@@"), after[0].replace("@", ""),
        after[0].replace("13", "12"), after[0].replace("[O-]", "[O]"),
    ):
        assert not vm._valid_transfer(source, (parse_marked_smiles(spelling), target[1]), witness)
    for mutation in (
        replace(witness, atom_map=witness.atom_map[::-1]),
        replace(witness, bond_edits=witness.bond_edits[:1]),
        replace(witness, atom_map=(False,) + witness.atom_map[1:]),
        replace(witness, charge_shifts=(0,) * len(witness.atom_map)),
    ):
        assert not vm._valid_transfer(source, target, mutation)


def test_rehashing_forgeries_cannot_supply_source_authority():
    for path, value in (
        (("nodes", 0, "identity"), "claimed"),
        (("edges", 0, "atom_map", 0), False),
        (("edges", 0, "evidence"), "declared"),
        (("source_digest",), "forged"),
        (("final", "water"), 0),
        (("status",), "VOUCH"),
    ):
        mutated = deepcopy(vm.demo())
        target = mutated
        for name in path[:-1]:
            target = target[name]
        target[path[-1]] = value
        mutated.pop("receipt_digest")
        mutated["receipt_digest"] = canonical_digest(mutated)
        assert not vm.verify(mutated, initial=START, marks=VIA)


def test_search_prefixes_and_independent_ordered_words():
    # Enumerate every bounded word independently of the source objects.
    alphabet = {"donate": ("acid water", "lactate hydronium"),
                "accept": ("hydronium bicarbonate", "water carbonic"),
                "direct": ("acid bicarbonate", "lactate carbonic")}
    valid = []
    for depth in range(4):
        for word in product(alphabet, repeat=depth):
            bag = Counter(START)
            for mark in word:
                take, give = alphabet[mark]
                bag.subtract(take.split())
                if min(bag.values()) < 0:
                    break
                bag.update(give.split())
            else:
                if bag == Counter(END):
                    valid.append(word)
    complete = vm.search(START, END, depth=3, work=100)
    assert complete.status == "EXHAUSTED" and complete.routes == tuple(valid) == (STRAIGHT, VIA)
    assert complete.work == 12
    for cap in range(complete.work):
        partial = vm.search(START, END, depth=3, work=cap)
        assert partial.status == "INCOMPLETE" and partial.work == cap
        assert partial.routes == tuple(valid[:len(partial.routes)])
        assert vm.verify_search(partial, START, END, depth=3, work=cap)
    at_limit = vm.search(START, END, depth=3, work=complete.work)
    assert at_limit.request_digest != complete.request_digest
    assert at_limit == replace(complete, request_digest=at_limit.request_digest, work_limit=complete.work)
    assert vm.verify_search(at_limit, START, END, depth=3, work=complete.work)
    assert vm.verify_search(complete, START, END, depth=3, work=100)
    assert not vm.verify_search(complete, START, END, depth=3, work=complete.work)
    for forged in (
        replace(complete, routes=complete.routes[::-1]),
        replace(complete, routes=(VIA, VIA)),
        replace(complete, work=11), replace(complete, work=12.0),
        replace(complete, status="INCOMPLETE"), replace(complete, request_digest="claimed"),
    ):
        assert not vm.verify_search(forged, START, END, depth=3, work=100)
    assert vm.search(START, START, depth=0, work=0).routes == ((),)
    assert vm.search({}, END, depth=1, work=3).routes == ()


def test_out_of_contract_inputs_fail_closed():
    for stock in ({"acid": True}, {"unknown": 2}, {"water": 0}, {"acid": -1}, {"water": 10**60}, []):
        with pytest.raises(ValueError):
            vm.recompile(stock, ())
    for marks in (["direct"], ("unknown",), VIA * 100):
        with pytest.raises(ValueError):
            vm.recompile(START, marks)
    for depth, work in ((True, 0), (0, False), (-1, 0), (100, 1), (1, -2), (2, 10**8)):
        with pytest.raises(ValueError):
            vm.search(START, END, depth=depth, work=work)


def test_refuse_provider_files_changed_since_import(monkeypatch):
    original = vm.Path.read_bytes

    def edited(path):
        data = original(path)
        return data + b"# edited carrier" if path == vm.Path(vm.carrier.__file__) else data

    monkeypatch.setattr(vm.Path, "read_bytes", edited)
    with pytest.raises(ValueError, match="source"):
        vm.demo()
