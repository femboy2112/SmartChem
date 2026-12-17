"""Marked molecular identity and finite inventory matching for Principia Chemicae."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from enum import Enum

from smartchem.category import (
    Bond,
    Molecule,
    _canonical_by_individualisation,
    _CanonicalMeter,
    _wl_colours,
)
from smartchem.contracts import canonical_digest, canonical_payload
from smartchem.identity import MatchLayer
from smartchem.smiles import (
    _AROMATIC,
    SmilesError,
    _aromatic_matchings,
    _cip_ring_edges,
    _fill_hydrogens,
    _parse_skeleton_stereo,
    _perm_parity,
    parse_smiles,
    resonance_identity,
)

IDENTITY_SCHEMA = "smartchem.research/marked-identity-v2alpha2"
CARRIER_SCHEMA = "smartchem.research/chemical-carrier-v1alpha1"
_AROMATIC_ORDER = 4  # Research bond label. It is never passed to the V1 molecule.
_MAX_SMILES_LENGTH = 16_384


class Knowledge(str, Enum):
    ABSENT = "ABSENT"
    DECLARED = "DECLARED"
    UNKNOWN = "UNKNOWN"
    CONTRADICTORY = "CONTRADICTORY"


@dataclass(frozen=True)
class AtomMark:
    element: str
    charge: int
    isotope: int | None
    aromatic_spelling: bool = False


@dataclass(frozen=True)
class MarkedMolecule:
    """An indexed graph and source-order witnesses. `None` isotope means unlabelled."""

    source_smiles: str
    atoms: tuple[AtomMark, ...]
    bonds: frozenset[Bond]
    tetrahedral: tuple[tuple[int, int, tuple[int, ...]], ...]
    directions: tuple[tuple[int, int, bool], ...]

    @property
    def charge(self) -> int:
        return sum(atom.charge for atom in self.atoms)


def parse_marked_smiles(text: str) -> MarkedMolecule:
    """Read the V1 grammar before its resonance, charge and stereo projections."""
    if not isinstance(text, str):
        raise SmilesError("SMILES input must be a string")
    if len(text) > _MAX_SMILES_LENGTH:
        raise SmilesError(f"research SMILES exceeds {_MAX_SMILES_LENGTH:,} characters")
    atoms, raw, directions, written = _parse_skeleton_stereo(text.strip())
    work = [bond.copy() for bond in raw]
    # A Kekulé witness supplies hydrogen counts only. The marked graph retains
    # the aromatic edge label and every explicitly localized multiple bond.
    aromatic, matchings = _aromatic_matchings(atoms, work)
    for i in aromatic:
        work[i][2] = 2 if i in matchings[0] else 1
    symbols, filled = _fill_hydrogens(atoms, work)
    atom_marks = tuple(AtomMark(a.element, a.charge, a.isotope or None, a.aromatic) for a in atoms)
    atom_marks += tuple(AtomMark(symbol, 0, None) for symbol in symbols[len(atoms):])
    hydrogen_indices = defaultdict(list)
    for bond in filled[len(raw):]:
        hydrogen_indices[bond.i].append(bond.j)
    tetrahedral = []
    for i, atom in enumerate(atoms):
        if atom.chirality:
            hydrogens = iter(hydrogen_indices[i])
            ports = tuple(next(hydrogens) if neighbor is None else neighbor for neighbor in written[i])
            tetrahedral.append((i, atom.chirality, ports))
    bond_marks = [Bond(a, b, _AROMATIC_ORDER if order == _AROMATIC else order) for a, b, order in raw]
    bond_marks.extend(filled[len(raw):])
    bonds = frozenset(bond_marks)
    # Reuse the existing connected-graph and endpoint invariants.
    Molecule(tuple(symbols), bonds, sum(a.charge for a in atoms))
    return MarkedMolecule(
        text.strip(), atom_marks, bonds, tuple(tetrahedral),
        tuple((a, b, direction) for (a, b), direction in sorted(directions.items())),
    )


def _require_source(molecule: MarkedMolecule) -> None:
    """Check the indexed declaration before projecting or normalizing any marks.

    Frozen dataclasses can still be constructed with unrelated spelling and
    fields. Typed comparison catches True masquerading as the integer 1.
    """
    if type(molecule) is not MarkedMolecule or type(molecule.source_smiles) is not str:
        raise ValueError("a marked molecule with a source spelling is required")
    expected = parse_marked_smiles(molecule.source_smiles)
    if canonical_payload(molecule) != canonical_payload(expected):
        raise ValueError("marked graph and declarations disagree with their source spelling")


def _adjacency(size: int, bonds: frozenset[Bond]) -> list[dict[int, int]]:
    adjacent = [{} for _ in range(size)]
    for bond in bonds:
        adjacent[bond.i][bond.j] = adjacent[bond.j][bond.i] = bond.order
    return adjacent


def _ring_pairs(size: int, bonds: frozenset[Bond]) -> frozenset[tuple[int, int]]:
    indexed = [(bond.i, bond.j, bond.order) for bond in sorted(bonds)]
    return frozenset(indexed[i][:2] for i in _cip_ring_edges(size, indexed))


def _research_bonds(molecule: MarkedMolecule) -> frozenset[Bond] | None:
    """Admit the declared resonance orbit of isolated neutral six-carbon rings."""
    _require_source(molecule)
    size = len(molecule.atoms)
    adjacent = _adjacency(size, molecule.bonds)
    ring_pairs = _ring_pairs(size, molecule.bonds)
    cyclic = _adjacency(size, frozenset(Bond(*pair) for pair in ring_pairs))
    result = set(molecule.bonds)
    visited = set()
    admitted = set()
    for v in range(size):
        if v in visited or not cyclic[v]:
            continue
        component = {v}
        stack = [v]
        while stack:
            for w in cyclic[stack.pop()]:
                if w not in component:
                    component.add(w)
                    stack.append(w)
        visited.update(component)
        if len(component) != 6 or any(len(cyclic[i]) != 2 for i in component):
            continue
        for i in component:
            atom = molecule.atoms[i]
            ring_orders = sorted(adjacent[i][j] for j in cyclic[i])
            external_orders = [order for j, order in adjacent[i].items() if j not in cyclic[i]]
            allowed_ring_orders = ([1, 2], [_AROMATIC_ORDER, _AROMATIC_ORDER]) if atom.aromatic_spelling else ([1, 2],)
            if atom.element != "C" or atom.charge or ring_orders not in allowed_ring_orders or external_orders != [1]:
                break
        else:
            admitted.update(component)
            for i in component:
                for j in cyclic[i]:
                    result.discard(Bond(i, j, adjacent[i][j]))
                    result.add(Bond(i, j, _AROMATIC_ORDER))
    if any(atom.aromatic_spelling and i not in admitted for i, atom in enumerate(molecule.atoms)):
        return None
    return frozenset(result)


@dataclass(frozen=True)
class StereoResolution:
    status: Knowledge
    tetrahedral: tuple[tuple[int, int], ...] = ()
    alkenes: tuple[tuple[int, int, int], ...] = ()
    missing: tuple[str, ...] = ()


def _atom_colours(molecule: MarkedMolecule, *, with_isotopes: bool) -> tuple[str, ...]:
    return tuple(
        f"{atom.element}:{atom.charge}:{(atom.isotope or 0) if with_isotopes else 0}"
        for atom in molecule.atoms
    )


def _stereo_resolution(
    molecule: MarkedMolecule, bonds: frozenset[Bond], *, with_isotopes: bool,
) -> StereoResolution:
    size = len(molecule.atoms)
    adjacent = _adjacency(size, bonds)
    wl = _wl_colours(_atom_colours(molecule, with_isotopes=with_isotopes), bonds, _CanonicalMeter(charge=True))
    ring_pairs = _ring_pairs(size, bonds)
    aromatic = {i for b in bonds if b.order == _AROMATIC_ORDER for i in (b.i, b.j)}
    marks = {i: (sense, ports) for i, sense, ports in molecule.tetrahedral}
    directions = {(a, b): value for a, b, value in molecule.directions}
    consumed = set()
    tetrahedral = []
    alkenes = []
    missing = []
    conflicts = []

    def identical_terminal_ports(end: int, ports: list[int]) -> bool:
        # Exchange of two identically marked leaves is an actual automorphism.
        leaves = [(molecule.atoms[i], adjacent[end][i]) for i in ports if len(adjacent[i]) == 1]
        return len(leaves) != len(set(leaves))

    for i, atom in enumerate(molecule.atoms):
        orders = list(adjacent[i].values())
        sp3_carbon = atom.element == "C" and atom.charge == 0 and orders == [1, 1, 1, 1]
        quaternary_nitrogen = atom.element == "N" and atom.charge == 1 and orders == [1, 1, 1, 1]
        if sp3_carbon or quaternary_nitrogen:
            if i in marks:
                sense, ports = marks[i]
                colours = [wl[j] for j in ports]
                if len(colours) == 4 and set(ports) == set(adjacent[i]) and len(set(colours)) == 4:
                    tetrahedral.append((i, _perm_parity(colours) ^ (sense - 1)))
                else:
                    missing.append(f"atom {i}: four distinct ordered ligands")
            elif not identical_terminal_ports(i, list(adjacent[i])):
                missing.append(f"atom {i}: tetrahedral configuration or an achirality witness")
        elif i in marks:
            missing.append(f"atom {i}: unsupported tetrahedral environment")
        elif i in aromatic:
            if any(order == 1 and j in aromatic for j, order in adjacent[i].items()):
                missing.append(f"atom {i}: aromatic inter-ring axial configuration")
        elif atom.element == "C" and (atom.charge or sum(orders) != 4 or orders.count(2) > 1):
            missing.append(f"atom {i}: unsupported carbon configuration")
        elif atom.element == "N" and len(orders) >= 3 and not identical_terminal_ports(i, list(adjacent[i])):
            missing.append(f"atom {i}: nitrogen configuration or an achirality witness")
        elif (atom.element == "O" and atom.charge == 1 and orders == [1, 1, 1]
              and all(molecule.atoms[j].element == "H" and not molecule.atoms[j].charge
                      and len(adjacent[j]) == 1 for j in adjacent[i])
              and identical_terminal_ports(i, list(adjacent[i]))):
            # Hydronium with two exchangeable identical H leaves. No such
            # witness follows for three distinguishable isotope declarations.
            continue
        elif atom.element not in {"C", "N", "O", "H", "F", "Cl", "Br", "I"} or (
            atom.element == "O" and (len(orders) > 2 or sum(orders) > 2)
        ) or (
            atom.element in {"H", "F", "Cl", "Br", "I"} and sum(orders) > 1
        ):
            missing.append(f"atom {i}: unsupported element or coordination for configuration")

    def reference_side(end: int, ports: list[int]) -> tuple[bool | None, bool]:
        reference = min(ports, key=lambda j: wl[j])
        sides = set()
        for j in ports:
            if (min(end, j), max(end, j)) in ring_pairs:
                continue  # Directional ring-closure witnesses have a separate orientation convention.
            if (end, j) in directions:
                consumed.add((end, j))
                sides.add(directions[end, j] ^ (j != reference))
            if (j, end) in directions:
                consumed.add((j, end))
                sides.add((not directions[j, end]) ^ (j != reference))
        return (next(iter(sides)) if len(sides) == 1 else None, len(sides) > 1)

    for bond in sorted(bonds):
        if bond.order != 2:
            continue
        a, b = bond.i, bond.j
        ports_a = [j for j in adjacent[a] if j != b]
        ports_b = [j for j in adjacent[b] if j != a]
        if any(molecule.atoms[i].element == "O" and len(adjacent[i]) == 1 for i in (a, b)):
            continue  # A terminal carbonyl oxygen has no second directional port.
        if identical_terminal_ports(a, ports_a) or identical_terminal_ports(b, ports_b):
            continue
        if ((a, b) in ring_pairs or len(ports_a) != 2 or len(ports_b) != 2
                or any(molecule.atoms[i].element != "C" or molecule.atoms[i].charge for i in (a, b))
                or any(adjacent[a][j] != 1 for j in ports_a)
                or any(adjacent[b][j] != 1 for j in ports_b)
                or len({wl[j] for j in ports_a}) != 2 or len({wl[j] for j in ports_b}) != 2):
            missing.append(f"bond {a}-{b}: unsupported or unresolved alkene geometry")
            continue
        side_a, conflict_a = reference_side(a, ports_a)
        side_b, conflict_b = reference_side(b, ports_b)
        if conflict_a or conflict_b:
            conflicts.append(f"bond {a}-{b}: inconsistent directional marks")
        elif side_a is None or side_b is None:
            missing.append(f"bond {a}-{b}: directional marks at both ends")
        else:
            alkenes.append((a, b, int(side_a == side_b)))
    if directions.keys() - consumed:
        missing.append("one or more directional marks could not be assigned to a supported alkene")
    if conflicts:
        return StereoResolution(Knowledge.CONTRADICTORY, missing=tuple(sorted(conflicts + missing)))
    if missing:
        return StereoResolution(Knowledge.UNKNOWN, tuple(tetrahedral), tuple(alkenes), tuple(sorted(missing)))
    status = Knowledge.DECLARED if tetrahedral or alkenes else Knowledge.ABSENT
    return StereoResolution(status, tuple(tetrahedral), tuple(alkenes))


@dataclass(frozen=True)
class ResearchIdentityPolicy:
    """Explicit V2 policy for graph, configuration and isotope declarations."""

    layer: MatchLayer

    def __post_init__(self) -> None:
        if not isinstance(self.layer, MatchLayer) or self.layer is MatchLayer.FORMULA:
            raise ValueError("select CONSTITUTION, CONFIGURATION or ISOTOPIC explicitly")

    def configuration(self, molecule: MarkedMolecule) -> StereoResolution:
        bonds = _research_bonds(molecule)
        if bonds is None:
            return StereoResolution(Knowledge.UNKNOWN, missing=("aromatic normalization outside the admitted orbit",))
        return _stereo_resolution(molecule, bonds, with_isotopes=self.layer is MatchLayer.ISOTOPIC)

    def key(self, molecule: MarkedMolecule) -> str | None:
        """Return the namespaced identity or `None` when the layer is unresolved."""
        bonds = _research_bonds(molecule)
        if bonds is None:
            return None
        with_isotopes = self.layer is MatchLayer.ISOTOPIC
        colours = list(_atom_colours(molecule, with_isotopes=with_isotopes))
        if self.layer is not MatchLayer.CONSTITUTION:
            configuration = _stereo_resolution(molecule, bonds, with_isotopes=with_isotopes)
            if configuration.status in (Knowledge.UNKNOWN, Knowledge.CONTRADICTORY):
                return None
            for i, parity in configuration.tetrahedral:
                colours[i] += f":tetrahedral:{parity}"
            for i, j, geometry in configuration.alkenes:
                colours[i] += f":alkene:{geometry}"
                colours[j] += f":alkene:{geometry}"
        symbols, edges = _canonical_by_individualisation(tuple(colours), bonds, meter=_CanonicalMeter(charge=True))
        digest = canonical_digest((IDENTITY_SCHEMA, self.layer.value, symbols, edges, molecule.charge))
        return f"{IDENTITY_SCHEMA}:{self.layer.value}:{digest}"


@dataclass(frozen=True)
class LegacyProjection:
    identity: str
    source_digest: str
    losses: tuple[str, ...]


def project_legacy(molecule: MarkedMolecule) -> LegacyProjection:
    """Produce a V1 migration receipt via the original parsing and identity path."""
    _require_source(molecule)
    losses = ["configuration-resolution", "localized-bond-order-authority"]
    if molecule.tetrahedral or molecule.directions:
        losses.append("configuration-declarations")
    if any(atom.isotope is not None for atom in molecule.atoms):
        losses.append("isotope-declarations")
    if any(atom.charge for atom in molecule.atoms):
        losses.append("per-atom-formal-charge")
    return LegacyProjection(
        resonance_identity(parse_smiles(molecule.source_smiles)),
        canonical_digest((IDENTITY_SCHEMA, molecule)),
        tuple(sorted(losses)),
    )


@dataclass(frozen=True)
class GraphTransport:
    """A witness with a source-indexed atom bijection and exact local edits.

    `charge_shifts` uses one entry per source atom. Each entry in `bond_edits`
    is (source i, source j, old order, new order). Order zero is absence.
    """

    atom_map: tuple[int, ...]
    charge_shifts: tuple[int, ...]
    bond_edits: tuple[tuple[int, int, int, int], ...]


def check_graph_transport(before: MarkedMolecule, after: MarkedMolecule, witness: GraphTransport) -> bool:
    """Check source-bound element, isotope, charge and bond edits.

    Configuration transport remains a separate provider obligation.
    """
    try:
        _require_source(before)
        _require_source(after)
    except (TypeError, ValueError, RecursionError):
        return False
    return _check_edits(before, after, witness)


def _check_edits(before: MarkedMolecule, after: MarkedMolecule, witness: GraphTransport) -> bool:
    """Check edits on validated graphs or their provider-built disjoint unions."""
    if (type(witness) is not GraphTransport or type(witness.atom_map) is not tuple
            or type(witness.charge_shifts) is not tuple or type(witness.bond_edits) is not tuple
            or any(type(edit) is not tuple or len(edit) != 4 for edit in witness.bond_edits)):
        return False
    size = len(before.atoms)
    if (len(after.atoms) != size or len(witness.atom_map) != size or len(witness.charge_shifts) != size
            or any(type(i) is not int for i in witness.atom_map + witness.charge_shifts)
            or set(witness.atom_map) != set(range(size)) or sum(witness.charge_shifts) != 0):
        return False
    for i, j in enumerate(witness.atom_map):
        x, y = before.atoms[i], after.atoms[j]
        if (x.element, x.isotope, witness.charge_shifts[i]) != (y.element, y.isotope, y.charge - x.charge):
            return False
    inverse = {j: i for i, j in enumerate(witness.atom_map)}
    old = {(b.i, b.j): b.order for b in before.bonds}
    new = {tuple(sorted((inverse[b.i], inverse[b.j]))): b.order for b in after.bonds}
    differences = tuple(
        (i, j, old.get((i, j), 0), new.get((i, j), 0))
        for i, j in sorted(old.keys() | new.keys()) if old.get((i, j), 0) != new.get((i, j), 0)
    )
    return all(type(value) is int for edit in witness.bond_edits for value in edit) and differences == witness.bond_edits


class Phase(str, Enum):
    SOLID = "SOLID"
    LIQUID = "LIQUID"
    GAS = "GAS"
    AQUEOUS = "AQUEOUS"
    UNKNOWN = "UNKNOWN"


class MaterialAccess(str, Enum):
    SEPARATE = "SEPARATE"
    MIXTURE_COMPONENT = "MIXTURE_COMPONENT"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class MaterialLot:
    """A counted lot with a source identifier unique in the inventory."""

    molecule: MarkedMolecule
    count: int
    phase: Phase
    compartment: str
    source: str
    access: MaterialAccess = MaterialAccess.UNKNOWN

    def __post_init__(self) -> None:
        _require_source(self.molecule)
        if type(self.count) is not int or self.count <= 0:
            raise ValueError("lot count must be a positive integer")
        if (not isinstance(self.phase, Phase) or not isinstance(self.access, MaterialAccess)
                or not isinstance(self.compartment, str) or not self.compartment.strip()
                or not isinstance(self.source, str) or not self.source.strip()):
            raise ValueError("lot requires phase and access statuses, a compartment and a source")


@dataclass(frozen=True)
class BoundaryContext:
    model: str
    exchange_contract: str
    temperature_millikelvin: int | None = None
    pressure_pascal: int | None = None

    def __post_init__(self) -> None:
        if any(not isinstance(label, str) or not label.strip() for label in (self.model, self.exchange_contract)):
            raise ValueError("boundary context requires a model and exchange contract")
        for coordinate in (self.temperature_millikelvin, self.pressure_pascal):
            if coordinate is not None and (type(coordinate) is not int or coordinate < 0):
                raise ValueError("boundary coordinates must be nonnegative integers or unknown")


@dataclass(frozen=True)
class ChemicalCarrier:
    inventory: tuple[MaterialLot, ...]
    boundary: BoundaryContext
    history: tuple[str, ...]

    def digest(self) -> str:
        """Bind the full ordered context, including provenance and raw spellings."""
        return canonical_digest((CARRIER_SCHEMA, self.inventory, self.boundary, self.history))


class SupplyStatus(str, Enum):
    SATISFIED = "SATISFIED"
    INSUFFICIENT = "INSUFFICIENT"
    UNRESOLVED = "UNRESOLVED"


def match_supply(
    target: MarkedMolecule, demand: int, inventory: tuple[MaterialLot, ...], policy: ResearchIdentityPolicy,
    *, phase: Phase | None = None, compartment: str | None = None,
) -> SupplyStatus:
    """Terminal demand against one stock inventory using one identity authority.

    Omitted phase/compartment constraints widen the query. UNKNOWN lot phase
    supplies only possible stock when the query requires a concrete phase.
    """
    if type(demand) is not int or demand <= 0:
        raise ValueError("demand must be a positive integer")
    if phase is Phase.UNKNOWN or (phase is not None and not isinstance(phase, Phase)):
        raise ValueError("a phase constraint must be concrete or omitted")
    if len({lot.source for lot in inventory}) != len(inventory):
        raise ValueError("lot source identifiers must be unique within the inventory")
    target_key = policy.key(target)
    if target_key is None:
        return SupplyStatus.UNRESOLVED
    target_composition = Counter(atom.element for atom in target.atoms)
    constitution = ResearchIdentityPolicy(MatchLayer.CONSTITUTION)
    target_constitution = constitution.key(target)
    certain = possible = 0
    for lot in inventory:
        if lot.access is MaterialAccess.MIXTURE_COMPONENT:
            continue  # Component accounting alone cannot satisfy demand for an accessible lot.
        if compartment is not None and compartment != lot.compartment:
            continue
        if phase is not None and lot.phase not in (phase, Phase.UNKNOWN):
            continue
        if target.charge != lot.molecule.charge or target_composition != Counter(a.element for a in lot.molecule.atoms):
            continue
        lot_key = policy.key(lot.molecule)
        if lot_key is None:
            lot_constitution = constitution.key(lot.molecule)
            if lot_constitution is not None and lot_constitution != target_constitution:
                continue
        if lot_key is None or lot_key == target_key:
            possible += lot.count
        if lot_key == target_key and lot.access is MaterialAccess.SEPARATE and (phase is None or lot.phase is phase):
            certain += lot.count
    if certain >= demand:
        return SupplyStatus.SATISFIED
    return SupplyStatus.UNRESOLVED if possible >= demand else SupplyStatus.INSUFFICIENT
