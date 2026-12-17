"""Finite formal proton-transfer compiler. Source only, with no physical verdict.

All six species and three oriented candidate edges are local declarations.
Each map uses the concatenated atom order of the two input and output graphs,
including hydrogens. An index identifies a witness, never a measured trajectory.
"""
from __future__ import annotations

from collections import Counter, deque
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

from smartchem import category, contracts, smiles
from smartchem.category import Bond
from smartchem.contracts import canonical_digest
from smartchem.identity import MatchLayer

from .principia import carrier, history, history_interface
from .principia.carrier import (
    GraphTransport,
    MarkedMolecule,
    ResearchIdentityPolicy,
    parse_marked_smiles,
    project_legacy,
)
from .principia.history import (
    EventKind,
    Inventory,
    Material,
    ReactionEvent,
    SourceRelation,
    forward_incidence,
    inventory,
    reciprocal_incidence,
)
from .principia.history_interface import compile_inventory_interface

IDENTITY = ResearchIdentityPolicy(MatchLayer.ISOTOPIC)
SCHEMA = "smartchem.research/proton-transfer-v1"
_MAX_DEPTH = 8
_MAX_WORK = 10_000
_MAX_COPIES = 10_000
_PROPOSED = frozenset({EventKind.PROPOSED})

# Species, raw atom order and rule sites form a single closed registry.
_SPECIES = (
    ("acid", "¹³C-lactic acid", "[13CH3][C@H](O)C(=O)O"),
    ("water", "Water", "O"),
    ("lactate", "¹³C-lactate", "[13CH3][C@H](O)C(=O)[O-]"),
    ("hydronium", "Hydronium", "[OH3+]"),
    ("bicarbonate", "Bicarbonate", "O=C([O-])O"),
    ("carbonic", "Carbonic acid", "O=C(O)O"),
)


@dataclass(frozen=True)
class ProtonTransfer:
    mark: str
    label: str
    inputs: tuple[str, str]
    outputs: tuple[str, str]
    donor_oxygen: int
    acceptor_oxygen: int
    received_hydrogen: int


# The transferred H is written last in the donor. Every remaining atom
# keeps its relative order inside its component. Indices here are local.
RULES = (
    ProtonTransfer("donate", "Transfer to water", ("acid", "water"), ("lactate", "hydronium"), 5, 0, 3),
    ProtonTransfer("accept", "Transfer from hydronium", ("hydronium", "bicarbonate"), ("water", "carbonic"), 0, 2, 4),
    ProtonTransfer("direct", "Direct transfer", ("acid", "bicarbonate"), ("lactate", "carbonic"), 5, 2, 4),
)
Pair = tuple[MarkedMolecule, MarkedMolecule]


def _propose(before: Pair, after: Pair, rule: ProtonTransfer) -> GraphTransport:
    hydrogen = len(before[0].atoms) - 1
    donor = rule.donor_oxygen
    acceptor = len(before[0].atoms) + rule.acceptor_oxygen
    size = sum(len(m.atoms) for m in after)
    indices = list(range(size))
    indices.insert(hydrogen, indices.pop(len(after[0].atoms) + rule.received_hydrogen))
    shifts = [0] * size
    shifts[donor], shifts[acceptor] = -1, 1
    return GraphTransport(tuple(indices), tuple(shifts),
                          ((donor, hydrogen, 1, 0), (hydrogen, acceptor, 0, 1)))


def _join(pair: Pair) -> MarkedMolecule:
    """Disjoint union for raw transport only. Identity still belongs to each component."""
    a, b = pair
    n = len(a.atoms)
    bonds = frozenset(Bond(n + e.i, n + e.j, e.order) for e in b.bonds)
    centres = tuple((n + i, sense, tuple(n + p for p in ports)) for i, sense, ports in b.tetrahedral)
    return MarkedMolecule(a.source_smiles + "." + b.source_smiles, a.atoms + b.atoms,
                          a.bonds | bonds, a.tetrahedral + centres, ())


def _valid_transfer(before: Pair, after: Pair, witness: GraphTransport) -> bool:
    """Independently recover the O–H exchange and each stereo orientation under the map."""
    if any(m.directions or any(a.aromatic_spelling for a in m.atoms) or IDENTITY.key(m) is None
           for m in before + after):
        return False
    old, new = _join(before), _join(after)
    # IDENTITY.key above re-parsed all four source declarations. The disjoint
    # unions are internal graphs, outside the single-molecule input grammar.
    if not carrier._check_edits(old, new, witness) or len(witness.bond_edits) != 2:
        return False
    (donor, h, *loss), (h2, acceptor, *gain) = witness.bond_edits
    if (loss != [1, 0] or gain != [0, 1] or h != h2 or h != len(before[0].atoms) - 1
            or acceptor <= h or old.atoms[h].element != "H" or old.atoms[h].charge
            or old.atoms[donor].element != "O" or old.atoms[acceptor].element != "O"
            or witness.charge_shifts[donor] != -1 or witness.charge_shifts[acceptor] != 1
            or sum(abs(q) for q in witness.charge_shifts) != 2):
        return False
    mapping = witness.atom_map
    if any((i < h) != (j < len(after[0].atoms)) for i, j in enumerate(mapping)):
        return False
    # Raw parity travels with a centre and its mapped ligand ports. A net
    # bond diff alone cannot detect an inverted or dropped stereo mark.
    targets = {i: (sense, ports) for i, sense, ports in new.tetrahedral}
    for i, sense, ports in old.tetrahedral:
        if mapping[i] not in targets:
            return False
        new_sense, expected = targets.pop(mapping[i])
        mapped = tuple(mapping[j] for j in ports)
        if set(mapped) != set(expected):
            return False
        permutation = [expected.index(k) for k in mapped]
        if smiles._perm_parity(permutation) != int(sense != new_sense):
            return False
    return not targets


@dataclass
class _Provider:
    molecules: dict[str, MarkedMolecule]
    materials: dict[str, Material]
    maps: dict[str, GraphTransport]
    events: dict[str, ReactionEvent]
    source: SourceRelation

    def stock(self, counts: dict[str, int]) -> Inventory:
        if (type(counts) is not dict or len(counts) > len(self.materials)
                or any(type(k) is not str or k not in self.materials or type(n) is not int or n <= 0
                       for k, n in counts.items()) or sum(counts.values()) > _MAX_COPIES):
            raise ValueError("expected a bounded inventory of known species with positive integer counts")
        return inventory({self.materials[k]: n for k, n in counts.items()})

    def counts(self, stock: Inventory) -> dict[str, int]:
        amounts = dict(stock)
        return {k: amounts[m] for k, m in self.materials.items() if m in amounts}


def _file_digests() -> tuple[str, ...]:
    modules = (carrier, history, history_interface, category, contracts, smiles)
    files = [__file__, *(m.__file__ for m in modules)]
    return tuple(sha256(Path(f).read_bytes()).hexdigest() for f in files)


_IMPORTED_DIGESTS = _file_digests()


def _provider() -> _Provider:
    molecules = {key: parse_marked_smiles(s) for key, _, s in _SPECIES}
    materials = {}
    for key, molecule in molecules.items():
        identity = IDENTITY.key(molecule)
        if identity is None:
            raise ValueError("unresolved marked identity")
        materials[key] = Material(identity, "UNKNOWN", "closed virtual stock")
    if len(set(materials.values())) != len(materials):
        raise ValueError("registry keys must name distinct marked species")

    def side(names):
        return inventory(Counter(materials[k] for k in names))

    # The local implementation is the pin. No user-provided digest, callback,
    # reaction registration or proposed graph can confer provider authority.
    if _file_digests() != _IMPORTED_DIGESTS:
        raise ValueError("provider source changed after import, restart the Python process")
    version = canonical_digest((SCHEMA, _SPECIES, RULES, list(_IMPORTED_DIGESTS)))
    maps, events = {}, {}
    for rule in RULES:
        before = tuple(molecules[k] for k in rule.inputs)
        after = tuple(molecules[k] for k in rule.outputs)
        witness = _propose(before, after, rule)
        if not _valid_transfer(before, after, witness):
            raise ValueError(f"invalid marked proton-transfer candidate {rule.mark}")
        maps[rule.mark] = witness
        events[rule.mark] = ReactionEvent(
            rule.mark, rule.label, version, canonical_digest((rule, before, after, witness)),
            EventKind.PROPOSED, side(rule.inputs), side(rule.outputs),
        )
    source = SourceRelation(SCHEMA, version, "closed virtual stock", (), tuple(events.values()))
    return _Provider(molecules, materials, maps, events, source)


def _node(provider: _Provider, key: str, label: str, spelling: str) -> dict:
    m = provider.molecules[key]
    projection = project_legacy(m)
    return {
        "id": key, "label": label, "smiles": spelling, "identity": provider.materials[key].identity,
        "charge": m.charge, "configuration": IDENTITY.configuration(m).status.value,
        "atoms": [asdict(a) for a in m.atoms],
        "bonds": [[e.i, e.j, e.order] for e in sorted(m.bonds)],
        "tetrahedral": [[i, sign, list(ports)] for i, sign, ports in m.tetrahedral],
        "legacy": {**asdict(projection), "losses": list(projection.losses)},
    }


def _edge(provider: _Provider, rule: ProtonTransfer) -> dict:
    witness = provider.maps[rule.mark]
    return {
        "id": rule.mark, "label": rule.label, "inputs": list(rule.inputs), "outputs": list(rule.outputs),
        "atom_map": list(witness.atom_map), "charge_shifts": list(witness.charge_shifts),
        "bond_edits": [list(edit) for edit in witness.bond_edits],
        "evidence": provider.events[rule.mark].provenance,
    }


def _route(counts: dict[str, int], marks: tuple[str, ...], *, reverse: bool) -> dict:
    provider = _provider()
    interface = compile_inventory_interface(
        provider.source, marks, trusted_source_digest=provider.source.digest, kinds=_PROPOSED, event_limit=_MAX_DEPTH,
    )
    requested = provider.stock(counts)
    events = [provider.events[k] for k in marks]

    def traverse(stock, ordered, incidence):
        frames = [stock]
        for event in ordered:
            stock = incidence(event, stock)
            if stock is None:
                raise ValueError(f"missing joint inventory for {event.mark}")
            frames.append(stock)
        return frames

    if reverse:
        backward = traverse(requested, reversed(events), reciprocal_incidence)
        forward = traverse(backward[-1], events, forward_incidence)
    else:
        forward = traverse(requested, events, forward_incidence)
        backward = traverse(forward[-1], reversed(events), reciprocal_incidence)
    if forward != backward[::-1] or interface.apply(forward[0]) != forward[-1]:
        raise ValueError("inconsistent marked inventory replay")
    rules = {r.mark: r for r in RULES}
    nodes = [_node(provider, *row) for row in _SPECIES]
    edges = [_edge(provider, rules[k]) for k in marks]
    frames = [provider.counts(x) for x in forward]
    record = {
        "schema": SCHEMA, "title": "A proton relay" if marks == ("donate", "accept") else "Formal transfer",
        "status": "FORMAL_CANDIDATE", "source_digest": provider.source.digest,
        "scope": "Exact marked inventory only. Phase and physical feasibility are unknown.",
        "nodes": nodes, "edges": edges, "round_trip": True, "frames": frames,
        "initial": frames[0], "final": frames[-1], "required": provider.counts(interface.required),
    }
    return {**record, "receipt_digest": canonical_digest(record)}


def recompile(initial: dict[str, int], marks: tuple[str, ...]) -> dict:
    """Apply one ordered word to exact counts and check every inverse step."""
    return _route(initial, marks, reverse=False)


def decompile(final: dict[str, int], marks: tuple[str, ...]) -> dict:
    """Invert a known word on the *whole* final stock, including all coproducts."""
    return _route(final, marks, reverse=True)


def verify(record: dict, *, initial: dict[str, int], marks: tuple[str, ...]) -> bool:
    """Bind a JSON-like Python record to a separately supplied initial inventory and word."""
    try:
        return type(record) is dict and canonical_digest(record) == canonical_digest(recompile(initial, marks))
    except (TypeError, ValueError, RecursionError):
        return False


@dataclass(frozen=True)
class SearchResult:
    status: str
    work: int
    routes: tuple[tuple[str, ...], ...]
    request_digest: str
    work_limit: int
    depth: int
    source_digest: str


def _request(initial, final, depth, work):
    if type(depth) is not int or not 0 <= depth <= _MAX_DEPTH or type(work) is not int or not 0 <= work <= _MAX_WORK:
        raise ValueError("invalid bounded search request")
    provider = _provider()
    start, target = provider.stock(initial), provider.stock(final)
    digest = canonical_digest((provider.source.digest, start, target, depth, work))
    return provider, start, target, digest


def search(initial: dict[str, int], final: dict[str, int], *, depth: int, work: int) -> SearchResult:
    """Enumerate all admitted words up to depth in BFS registry order.

    One work unit attempts one edge, even on insufficient stock. Exhaustion
    is relative to the finite source, exact end inventory and requested depth.
    """
    provider, start, target, digest = _request(initial, final, depth, work)
    queue = deque([(start, ())])
    routes = [()] if start == target else []
    used = 0
    while queue:
        stock, prefix = queue.popleft()
        if len(prefix) == depth:
            continue
        for event in provider.events.values():
            if used == work:
                return SearchResult("INCOMPLETE", used, tuple(routes), digest, work, depth, provider.source.digest)
            used += 1
            after = forward_incidence(event, stock)
            if after is not None:
                word = prefix + (event.mark,)
                queue.append((after, word))
                if after == target:
                    routes.append(word)
    return SearchResult("EXHAUSTED", used, tuple(routes), digest, work, depth, provider.source.digest)


def verify_search(result: SearchResult, initial: dict[str, int], final: dict[str, int], *, depth: int, work: int) -> bool:
    """Derive the exact stopped prefix layer by layer with a separate integer stock check."""
    if type(result) is not SearchResult:
        return False
    try:
        provider, start, target, digest = _request(initial, final, depth, work)
    except (TypeError, ValueError):
        return False
    layer = [((), start)]
    solutions = [()] if start == target else []
    checked = 0

    def matches(status):
        expected = SearchResult(status, checked, tuple(solutions), digest, work, depth, provider.source.digest)
        try:
            return canonical_digest(expected) == canonical_digest(result)
        except (TypeError, ValueError, RecursionError):
            return False

    for _ in range(depth):
        following = []
        for word, stock in layer:
            for rule in RULES:
                if checked == work:
                    return matches("INCOMPLETE")
                checked += 1
                image = history._checked_image(stock, provider.events[rule.mark])
                if image is None:
                    continue
                extension = (*word, rule.mark)
                following.append((extension, image))
                if image == target:
                    solutions.append(extension)
        layer = following
    return matches("EXHAUSTED")


def demo() -> dict:
    return recompile({"acid": 1, "water": 1, "bicarbonate": 1}, ("donate", "accept"))
