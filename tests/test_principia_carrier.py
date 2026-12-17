"""Adversarial controls for the opt-in marked identity carrier."""

from dataclasses import replace
from itertools import permutations, product

import pytest

from experiments.principia.carrier import (
    IDENTITY_SCHEMA,
    BoundaryContext,
    ChemicalCarrier,
    GraphTransport,
    Knowledge,
    MaterialAccess,
    MaterialLot,
    Phase,
    ResearchIdentityPolicy,
    SupplyStatus,
    check_graph_transport,
    match_supply,
    project_legacy,
)
from experiments.principia.carrier import parse_marked_smiles as parse
from smartchem.identity import MatchLayer
from smartchem.smiles import (
    SmilesError,
    configuration_key,
    parse_smiles,
    resonance_identity,
)

CONSTITUTION = ResearchIdentityPolicy(MatchLayer.CONSTITUTION)
CONFIGURATION = ResearchIdentityPolicy(MatchLayer.CONFIGURATION)
ISOTOPIC = ResearchIdentityPolicy(MatchLayer.ISOTOPIC)


@pytest.mark.parametrize("left,right", [
    ("CC1=C(C)C=CC=CC=C1", "CC1=CC=CC=CC=C1C"),
    ("CC1=C(C)C(C)=C(C)C=CC=C1", "CC1=CC=CC=C(C)C(C)=C1C"),
])
def test_versioned_identity_distinguishes_localized_bond_shift(left, right):
    a, b = parse(left), parse(right)
    assert project_legacy(a).identity == project_legacy(b).identity == resonance_identity(parse_smiles(left))
    assert project_legacy(a).source_digest != project_legacy(b).source_digest
    assert "localized-bond-order-authority" in project_legacy(a).losses
    assert CONSTITUTION.key(a).startswith(f"{IDENTITY_SCHEMA}:CONSTITUTION:")
    assert CONSTITUTION.key(a) != CONSTITUTION.key(b)


def test_admitted_aromatic_orbit_and_unsupported_aromatic_spelling():
    controls = [parse(s) for s in ("Cc1ccccc1C", "CC1=C(C)C=CC=C1", "CC1=CC=CC=C1C")]
    assert len({CONSTITUTION.key(m) for m in controls}) == 1
    assert len({ISOTOPIC.key(m) for m in controls}) == 1
    assert CONSTITUTION.key(parse("Cc1ccccc1C")) != CONSTITUTION.key(parse("Cc1cccc(C)c1"))
    unsupported = parse("Cc1ccccccc1C")
    assert unsupported.bonds
    assert CONSTITUTION.key(unsupported) is None
    assert ISOTOPIC.configuration(unsupported).status is Knowledge.UNKNOWN


def test_tetrahedral_witness_against_all_written_orders():
    # Independent orientation witness: compute the determinant sign of the
    # four affinely independent corners in written order. This exercises every
    # port permutation, including a change in the incoming neighbor.
    vertices = {"F": (1, 1, 1), "Cl": (1, -1, -1), "Br": (-1, 1, -1), "I": (-1, -1, 1)}

    def oriented_volume(ports):
        a, b, c, d = (vertices[p] for p in ports)
        u, v, w = ([p[i] - d[i] for i in range(3)] for p in (a, b, c))
        return (u[0] * (v[1] * w[2] - v[2] * w[1])
                - u[1] * (v[0] * w[2] - v[2] * w[0])
                + u[2] * (v[0] * w[1] - v[1] * w[0]))

    as_written = CONFIGURATION.key(parse("F[C@](Cl)(Br)I"))
    reversed_mark = CONFIGURATION.key(parse("F[C@@](Cl)(Br)I"))
    assert as_written is not None and reversed_mark is not None and as_written != reversed_mark
    for ports in permutations(vertices):
        a, b, c, d = ports
        same = oriented_volume(ports) == oriented_volume(tuple(vertices))
        expected = (as_written, reversed_mark) if same else (reversed_mark, as_written)
        assert CONFIGURATION.key(parse(f"{a}[C@]({b})({c}){d}")) == expected[0]
        assert CONFIGURATION.key(parse(f"{a}[C@@]({b})({c}){d}")) == expected[1]
    assert CONFIGURATION.key(parse("F[C@H](Cl)Br")) == CONFIGURATION.key(parse("[C@@H](F)(Cl)Br"))
    assert CONFIGURATION.key(parse("F[C@H](Cl)Br")) == CONFIGURATION.key(parse("F[C@](Cl)(Br)[H]"))


def test_joint_tetrahedral_configuration_retains_orientation_at_each_vertex():
    meso = parse("C[C@H](O)[C@H](O)C")
    mirror_meso = parse("C[C@@H](O)[C@@H](O)C")
    opposite = (parse("C[C@H](O)[C@@H](O)C"), parse("C[C@@H](O)[C@H](O)C"))
    assert CONFIGURATION.key(meso) == CONFIGURATION.key(mirror_meso)
    assert len({CONFIGURATION.key(m) for m in (meso, *opposite)}) == 3


def test_joint_stereo_against_complete_independent_dihedral_orbits():
    sites = (0, 1, 3, 4)
    automorphisms = tuple(
        image for sign in (-1, 1) for shift in range(6)
        if set(image := tuple((sign * i + shift) % 6 for i in sites)) == set(sites)
    )

    def draw(values):
        a, b, c, d = ("@@" if value else "@" for value in values)
        return f"c1([C{a}H](C)N)c([C{b}H](C)N)cc([C{c}H](C)N)c([C{d}H](C)N)c1"

    by_orbit = {}
    for values in product((0, 1), repeat=4):
        marks = dict(zip(sites, values))
        orbit = min(tuple(marks[i] for i in image) for image in automorphisms)
        digest = CONFIGURATION.key(parse(draw(values)))
        assert digest is not None
        assert by_orbit.setdefault(orbit, digest) == digest
    assert len(by_orbit) == len(set(by_orbit.values())) == 7

    # The two @ labels occupy positions three or two bonds apart on the ring.
    # Both legacy perceptions report the same configuration key.
    para, meta = draw((0, 1, 0, 1)), draw((0, 1, 1, 0))
    assert configuration_key(para) == configuration_key(meta)
    assert CONFIGURATION.key(parse(para)) != CONFIGURATION.key(parse(meta))


def test_alkene_geometry_relabeling_missing_and_contradictory_controls():
    same = [parse(s) for s in ("F/C=C/Cl", r"Cl\C=C\F", r"F\C=C\Cl")]
    assert len({CONFIGURATION.key(m) for m in same}) == 1
    assert CONFIGURATION.key(same[0]) != CONFIGURATION.key(parse(r"Cl/C=C\F"))
    for text in ("FC=CCl", "F/C=CCl", "CC(N)C(=O)O", "CC(O)CC", "FC=C=CF"):
        assert CONFIGURATION.configuration(parse(text)).status is Knowledge.UNKNOWN
        assert CONFIGURATION.key(parse(text)) is None
    bad = CONFIGURATION.configuration(parse(r"F/C(\Cl)=C/F"))
    assert bad.status is Knowledge.CONTRADICTORY
    assert "inconsistent" in bad.missing[0]
    assert CONFIGURATION.configuration(parse("CCO")).status is Knowledge.ABSENT


def test_isotopic_perception_controls():
    usual, labelled = parse("C"), parse("[2H]C([2H])([2H])[2H]")
    assert CONFIGURATION.key(usual) == CONFIGURATION.key(labelled)
    assert ISOTOPIC.key(usual) != ISOTOPIC.key(labelled)
    assert ISOTOPIC.key(parse("[13CH3]C")) == ISOTOPIC.key(parse("C[13CH3]"))
    assert ISOTOPIC.key(parse("[13CH3]CC")) != ISOTOPIC.key(parse("C[13CH2]C"))
    isotopic_center = parse("F[C@](Cl)([2H])[3H]")
    assert CONFIGURATION.key(isotopic_center) is None
    assert ISOTOPIC.key(isotopic_center) != ISOTOPIC.key(parse("F[C@@](Cl)([2H])[3H]"))
    assert "isotope-declarations" in project_legacy(labelled).losses


def test_per_atom_charge_survives_and_rule_transport_checks_every_edit():
    # A formal dot-free graph control with identical V1 atom and bond labels.
    charge_separated, charge_unmarked = parse("[O-][O+]"), parse("[O][O]")
    assert project_legacy(charge_separated).identity == project_legacy(charge_unmarked).identity
    assert CONSTITUTION.key(charge_separated) != CONSTITUTION.key(charge_unmarked)
    before, after = parse("C[N+](=O)[O-]"), parse("CN(=O)=O")
    assert before.charge == after.charge == 0
    assert [a.charge for a in before.atoms][:4] == [0, 1, 0, -1]
    assert CONSTITUTION.key(before) != CONSTITUTION.key(after)
    ion, neutral = parse("[NH3+]CC(=O)[O-]"), parse("NCC(=O)O")
    assert project_legacy(ion).identity != project_legacy(neutral).identity  # distinct proton locations
    assert "per-atom-formal-charge" in project_legacy(ion).losses
    witness = GraphTransport(tuple(range(len(before.atoms))), (0, -1, 0, 1, 0, 0, 0), ((1, 3, 1, 2),))
    assert check_graph_transport(before, after, witness)
    assert not check_graph_transport(before, after, replace(witness, charge_shifts=(0,) * len(before.atoms)))
    assert not check_graph_transport(before, after, replace(witness, bond_edits=()))
    assert not check_graph_transport(before, after, replace(witness, atom_map=(0,) * len(before.atoms)))
    assert not check_graph_transport(before, parse("[13CH3]N(=O)=O"), witness)


def test_one_identity_policy_for_terminal_stock_and_demand():
    target = parse("C[C@H](N)C(=O)O")
    other = parse("C[C@@H](N)C(=O)O")
    unresolved = parse("CC(N)C(=O)O")
    stock = MaterialLot(other, 2, Phase.SOLID, "A", "batch:other", MaterialAccess.SEPARATE)
    rest = MaterialLot(target, 1, Phase.SOLID, "A", "batch:target", MaterialAccess.SEPARATE)
    ambiguous = MaterialLot(unresolved, 1, Phase.SOLID, "A", "batch:ambiguous", MaterialAccess.SEPARATE)
    unknown_phase = replace(rest, phase=Phase.UNKNOWN)
    assert match_supply(target, 1, (stock,), CONFIGURATION) is SupplyStatus.INSUFFICIENT
    assert match_supply(target, 2, (stock,), CONSTITUTION) is SupplyStatus.SATISFIED
    assert match_supply(target, 1, (stock, rest), CONFIGURATION) is SupplyStatus.SATISFIED
    assert match_supply(target, 2, (stock, rest, ambiguous), CONFIGURATION) is SupplyStatus.UNRESOLVED
    assert match_supply(target, 3, (stock, rest, ambiguous), CONFIGURATION) is SupplyStatus.INSUFFICIENT
    assert match_supply(target, 1, (unknown_phase,), CONFIGURATION, phase=Phase.SOLID) is SupplyStatus.UNRESOLVED
    assert match_supply(target, 1, (unknown_phase,), CONFIGURATION) is SupplyStatus.SATISFIED
    assert match_supply(target, 1, (rest,), CONFIGURATION, compartment="B") is SupplyStatus.INSUFFICIENT
    assert match_supply(target, 1, (replace(rest, access=MaterialAccess.UNKNOWN),), CONFIGURATION) is SupplyStatus.UNRESOLVED
    racemate = tuple(replace(lot, access=MaterialAccess.MIXTURE_COMPONENT) for lot in (stock, rest))
    assert match_supply(target, 1, racemate, CONFIGURATION) is SupplyStatus.INSUFFICIENT
    with pytest.raises(ValueError, match="source identifiers must be unique"):
        match_supply(target, 2, (rest, rest), CONFIGURATION)
    assert "configuration-declarations" in project_legacy(target).losses


def test_context_digest_binds_source_lot_phase_boundary_and_ordered_history():
    lot = MaterialLot(parse("O"), 1, Phase.LIQUID, "A", "source:one")
    boundary = BoundaryContext("model:v1", "closed", 298_150, 101_325)
    carrier = ChemicalCarrier((lot,), boundary, ("step:one", "step:two"))
    for other in (
        replace(carrier, inventory=(replace(lot, source="source:other"),)),
        replace(carrier, inventory=(replace(lot, phase=Phase.UNKNOWN),)),
        replace(carrier, boundary=replace(boundary, pressure_pascal=None)),
        replace(carrier, history=tuple(reversed(carrier.history))),
    ):
        assert carrier.digest() != other.digest()


def test_malformed_and_overlong_inputs_refuse():
    for text in ("C=#C", "C1C1", "C.O", "C" * 16_385):
        with pytest.raises(SmilesError):
            parse(text)


def test_source_binding_refuses_a_relabelled_graph_for_identity_supply_and_projection():
    water = parse("O")
    forged = replace(water, source_smiles="C")
    for consume in (
        ISOTOPIC.key, ISOTOPIC.configuration, project_legacy,
        lambda m: MaterialLot(m, 1, Phase.LIQUID, "A", "lot", MaterialAccess.SEPARATE),
        lambda m: match_supply(m, 1, (), ISOTOPIC),
    ):
        with pytest.raises(ValueError, match="source"):
            consume(forged)
    witness = GraphTransport((0, 1, 2), (0, 0, 0), ())
    assert check_graph_transport(water, water, witness)
    assert not check_graph_transport(forged, water, witness)
    assert not check_graph_transport(water, forged, witness)


def test_duplicate_or_type_aliased_declarations_cannot_overwrite_a_parsed_mark():
    left, right = parse("C[C@H](N)C(=O)O"), parse("C[C@@H](N)C(=O)O")
    index, sense, ports = left.tetrahedral[0]
    assert sense == 1
    alkene = parse(r"F/C=C/Cl")
    a, b, side = alkene.directions[0]
    for forged in (
        replace(left, tetrahedral=left.tetrahedral + right.tetrahedral),
        replace(left, tetrahedral=((index, True, ports),)),
        replace(left, atoms=(replace(left.atoms[0], charge=False), *left.atoms[1:])),
        replace(alkene, directions=(*alkene.directions, (a, b, not side))),
    ):
        with pytest.raises(ValueError, match="source"):
            ISOTOPIC.key(forged)
    # Authentic alternate source orders are allowed. The source digests remain distinct.
    lhs, rhs = parse("F[C@H](Cl)Br"), parse("[C@@H](F)(Cl)Br")
    assert ISOTOPIC.key(lhs) is not None and ISOTOPIC.key(lhs) == ISOTOPIC.key(rhs)
    assert project_legacy(lhs).source_digest != project_legacy(rhs).source_digest


def test_transport_refuses_mixed_shape_or_aliased_integer_fields():
    water = parse("O")
    witness = GraphTransport((0, 1, 2), (0, 0, 0), ())
    for mutant in (
        replace(witness, atom_map=[0, 1, 2]),
        replace(witness, charge_shifts=(0, False, 0)),
        replace(witness, bond_edits=(None,)),
    ):
        assert not check_graph_transport(water, water, mutant)
