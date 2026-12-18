"""Source-tree API and CLI for a finite, model-free marked addition relation.

All external data are bounded JSON. A replay constructs the relation from this
checkout and recomputes the full result. A supplied pin must be held separately
to bind the intended request. Neither a hash nor replay authenticates an author.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, deque
from dataclasses import asdict, dataclass
from functools import lru_cache
from hashlib import sha256
from importlib import import_module
from pathlib import Path

from smartchem import atoms, verification
from smartchem.contracts import canonical_digest
from smartchem.data import periodic_table

from . import vitriol_marked as marked
from . import vitriol_provider_checks as checks
from .principia import carrier, history, history_interface
from .principia.carrier import GraphTransport

SCHEMA = "vitriol-formal/1"
MAX_BYTES = 1 << 20
MAX_DEPTH = 6
MAX_WORK = 4096
MAX_ATOMS = 2048

_SPECIES = (
    ("fumarate", "(E)-fumarate", "[O-]C(=O)/C=C/C(=O)[O-]"),
    ("water", "Water", "O"),
    ("water18", "¹⁸O-water", "[18OH2]"),
    ("S", "(S)-malate", "[O-]C(=O)[C@@H](O)CC(=O)[O-]"),
    ("R", "(R)-malate", "[O-]C(=O)[C@H](O)CC(=O)[O-]"),
    ("S18", "(S)-malate · ¹⁸OH", "[O-]C(=O)[C@@H]([18OH])CC(=O)[O-]"),
    ("R18", "(R)-malate · ¹⁸OH", "[O-]C(=O)[C@H]([18OH])CC(=O)[O-]"),
)
_SCOPE = "Formal inventory only. Unknown phase and feasibility. No law or time trajectory."


def example() -> dict:
    """A one-copy witness borrowing labelled water from the other location."""
    return {
        "schema": SCHEMA,
        "operation": "recompile",
        "initial": {"A/fumarate": 1, "B/water18": 1},
        "marks": ["B/move18", "A/S18"],
    }


def _digests() -> tuple[str, ...]:
    files = [__file__, checks.__file__, atoms.__file__, import_module("smartchem.identity").__file__,
             verification.__file__, periodic_table.__file__]
    return (*marked._file_digests(), *(sha256(Path(f).read_bytes()).hexdigest() for f in files))


_PIN = _digests()


def _check_source() -> None:
    if _digests() != _PIN or marked._file_digests() != marked._IMPORTED_DIGESTS:
        raise ValueError("source changed after import, restart from a trusted checkout")


@dataclass(frozen=True)
class _Rule:
    mark: str
    label: str
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]


def _rules():
    for here, there in (("A/", "B/"), ("B/", "A/")):
        for isotope in ("", "18"):
            water = "water" + isotope
            yield _Rule(here + "move" + isotope, "Relocate water", (here + water,), (there + water,))
            for hand in ("R", "S"):
                product = here + hand + isotope
                yield _Rule(product, f"Formal addition · {hand}", (here + "fumarate", here + water), (product,))


def _propose(rule: _Rule) -> GraphTransport:
    if len(rule.inputs) == 1:
        return GraphTransport((0, 1, 2), (0,) * 3, ())
    # Source indices 0..9 are fumarate. Water contributes O10, H11, H12.
    return GraphTransport(
        (0, 1, 2, 3, 5, 6, 7, 8, 9, 11, 4, 10, 12), (0,) * 13,
        ((3, 4, 2, 1), (3, 10, 0, 1), (4, 12, 0, 1), (10, 12, 1, 0)),
    )


def _provider():
    _check_source()
    molecules, materials, rules, maps, events = {}, {}, {}, {}, {}
    for name, _, spelling in _SPECIES:
        molecule = carrier.parse_marked_smiles(spelling)
        key = marked.IDENTITY.key(molecule)
        if key is None:
            raise ValueError(f"unresolved identity for {name}")
        checks.check_molecule(name, molecule)
        for location in ("A", "B"):
            sid = location + "/" + name
            molecules[sid] = molecule
            materials[sid] = history.Material(key, "UNKNOWN", location)
    if len(set(materials.values())) != 14:
        raise ValueError("missing or colliding marked materials")

    def side(keys):
        return history.inventory(Counter(materials[k] for k in keys))

    version = canonical_digest((SCHEMA, _PIN, _SPECIES))
    for rule in _rules():
        mark = rule.mark
        before = tuple(molecules[k] for k in rule.inputs)
        after = molecules[rule.outputs[0]]
        witness = _propose(rule)
        inverse = checks.check_map(mark, rule.inputs, rule.outputs, witness)
        # All source declarations, including stereo, were verified above. The
        # raw union exists only for the element, isotope, charge and bond diff.
        old = marked._join(before) if len(before) == 2 else before[0]
        if not carrier._check_edits(old, after, witness):
            raise ValueError(f"invalid atom transport for {mark}")
        events[mark] = history.ReactionEvent(
            mark, rule.label, version, canonical_digest((asdict(rule), before, after, witness, inverse)),
            history.EventKind.PROPOSED, side(rule.inputs), side(rule.outputs),
        )
        rules[mark], maps[mark] = rule, witness
    if len(events) != 12:
        raise ValueError("incomplete mark registry")
    source = history.SourceRelation(SCHEMA, version, "closed A+B", (), tuple(events.values()))
    return marked._Provider(molecules, materials, maps, events, source), rules


def _stock(provider, counts):
    stock = provider.stock(counts)
    if sum(n * len(provider.molecules[k].atoms) for k, n in counts.items()) > MAX_ATOMS:
        raise ValueError("inventory exceeds 2048 explicit atoms")
    return stock


def _nodes(provider):
    for location in ("A", "B"):
        for name, label, spelling in _SPECIES:
            key = location + "/" + name
            yield {
                **marked._node(provider, key, f"{location} · {label}", spelling),
                "compartment": location, "phase": "UNKNOWN",
                "directions": [list(d) for d in provider.molecules[key].directions],
            }


def _edge(provider, rule):
    edge = marked._edge(provider, rule)
    mapping = edge["atom_map"]
    addition = len(rule.inputs) == 2
    return {
        **edge, "inverse_atom_map": [mapping.index(i) for i in range(len(mapping))],
        "configuration_edit": (
            {"consumed_E": [3, 4], "created": [3, rule.mark[2]]} if addition else {}
        ),
        "lineage": "DECLARED_WITNESS", "uniqueness": "AMBIGUOUS",
    }


def _route(provider, rules, request):
    marks = request["marks"]
    if (type(marks) is not list or len(marks) > MAX_DEPTH
            or any(type(k) is not str or k not in rules for k in marks)):
        raise ValueError("expected at most six declared marks in chronological order")
    interface = history_interface.compile_inventory_interface(
        provider.source, tuple(marks), trusted_source_digest=provider.source.digest,
        kinds=frozenset({history.EventKind.PROPOSED}), event_limit=MAX_DEPTH,
    )

    def traverse(stock, ordered, step):
        states = [stock]
        for key in ordered:
            stock = step(provider.events[key], stock)
            if stock is None:
                raise ValueError(f"missing joint inventory for {key}")
            states.append(stock)
        return states

    if request["operation"] == "decompile":
        backward = traverse(_stock(provider, request["final"]), reversed(marks), history.reciprocal_incidence)
        forward = traverse(backward[-1], marks, history.forward_incidence)
    else:
        forward = traverse(_stock(provider, request["initial"]), marks, history.forward_incidence)
        backward = traverse(forward[-1], reversed(marks), history.reciprocal_incidence)
    if forward != backward[::-1] or interface.apply(forward[0]) != forward[-1]:
        raise ValueError("inconsistent partial inverse or prefix interface")
    frames = [provider.counts(state) for state in forward]
    required, change = provider.counts(interface.required), provider.counts(interface.change)
    checks.check_prefixes(tuple(marks), frames, required, change)
    return {
        "title": "Formal addition across a double bond", "status": "FORMAL_CANDIDATE",
        "scope": _SCOPE, "model": "NO_MODEL", "units": "molecule copies",
        "source_digest": provider.source.digest,
        "nodes": list(_nodes(provider)), "edges": [_edge(provider, rules[k]) for k in marks],
        "initial": frames[0], "final": frames[-1], "frames": frames,
        "required": required, "change": change, "round_trip": True,
    }


def _search(provider, request, step):
    start = _stock(provider, request["initial"])
    target = _stock(provider, request["final"])
    depth, work = request["depth"], request["work"]
    if (type(depth) is not int or not 0 <= depth <= MAX_DEPTH
            or type(work) is not int or not 0 <= work <= MAX_WORK):
        raise ValueError("depth must be 0..6 and work 0..4096")
    routes = [[]] if start == target else []
    pending = deque([(start, [])])
    used = 0

    def result(status):
        return {
            "status": status, "scope": _SCOPE, "model": "NO_MODEL",
            "depth": depth, "work": used, "routes": routes, "source_digest": provider.source.digest,
        }

    while pending:
        stock, word = pending.popleft()
        if len(word) == depth:
            continue
        for event in provider.source.events:
            if used == work:
                return result("INCOMPLETE")
            used += 1
            after = step(event, stock)
            if after is not None:
                path = word + [event.mark]
                pending.append((after, path))
                if after == target:
                    routes.append(path)
    return result("EXHAUSTED")


def encode(value: dict) -> bytes:
    """Canonical JSON for this bounded integer-only wire, without a newline."""
    remaining = MAX_BYTES

    def visit(item, depth):
        nonlocal remaining
        remaining -= 1
        if depth > 16 or remaining <= 0:
            raise ValueError("JSON nesting or size exceeds bound")
        if type(item) is dict:
            for key, child in item.items():
                if type(key) is not str:
                    raise ValueError("expected a text key")
                visit(key, depth + 1)
                visit(child, depth + 1)
        elif type(item) is list:
            for child in item:
                visit(child, depth + 1)
        elif type(item) is str:
            remaining -= len(item)
            if remaining < 0:
                raise ValueError("text exceeds bound")
        elif type(item) is int:
            if abs(item) > 10**9:
                raise ValueError("integer exceeds bound")
        elif item is not None and type(item) is not bool:
            raise ValueError("unsupported JSON value")

    if type(value) is not dict:
        raise ValueError("expected a JSON object")
    visit(value, 0)
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    if len(raw) >= MAX_BYTES:
        raise ValueError("JSON exceeds bound")
    return raw


def decode(raw: bytes) -> dict:
    """Require UTF-8 with one object. Refuse duplicate keys before they collapse."""
    def pairs(items):
        obj = dict(items)
        if len(items) != len(obj):
            raise ValueError("duplicate JSON key")
        return obj

    def reject(_):
        raise ValueError("only integer numbers are supported")

    def integer(token):
        # Bound conversion cost even on interpreters without a digit guard.
        if len(token) > 11:
            raise ValueError("integer exceeds bound")
        return int(token)

    if type(raw) is not bytes or len(raw) > MAX_BYTES:
        raise ValueError("expected at most one MiB of UTF-8")
    try:
        result = json.loads(raw.decode(), object_pairs_hook=pairs, parse_int=integer,
                            parse_float=reject, parse_constant=reject)
    except RecursionError as exc:
        raise ValueError("excessive JSON nesting") from exc
    encode(result)
    return result


def run(request: dict, *, indexed: bool = False) -> dict:
    """Execute an exact route or bounded search. Optional reuse is confined to one call."""
    request = json.loads(encode(request))
    op = request.get("operation")
    fields = {
        "recompile": {"initial", "marks"}, "decompile": {"final", "marks"},
        "search": {"initial", "final", "depth", "work"},
    }
    if (request.get("schema") != SCHEMA or type(op) is not str or op not in fields
            or set(request) != fields[op] | {"schema", "operation"} or type(indexed) is not bool):
        raise ValueError("unsupported schema, operation or request fields")
    provider, rules = _provider()
    if op == "search":
        step = history.forward_incidence
        if indexed:
            step = lru_cache(maxsize=1024)(step)
        result = _search(provider, request, step)
    else:
        result = _route(provider, rules, request)
    _check_source()
    payload = {"request": request, "result": result}
    return {**payload, "verification": {"record_sha256": sha256(encode(payload)).hexdigest()}}


def replay(record: dict, expected_sha256: str | None = None) -> dict:
    """Rebuild with direct execution and require exact canonical agreement."""
    wire = encode(record)
    fresh = run(record.get("request"))
    if encode(fresh) != wire:
        raise ValueError("record disagrees with trusted source replay")
    if expected_sha256 is not None and (
        type(expected_sha256) is not str or expected_sha256 != fresh["verification"]["record_sha256"]
    ):
        raise ValueError("record differs from external pin")
    return fresh


@dataclass(frozen=True)
class FormalDraft:
    """Model-neutral material ledger, with no phase or time inference."""
    record_sha256: str
    source_digest: str
    initial: history.Inventory
    events: tuple[history.ReactionEvent, ...]
    final: history.Inventory
    model: str = "NO_MODEL"
    units: str = "molecule copies"


def draft(record: dict, *, expected_sha256: str) -> FormalDraft:
    """Extract a pinned chronological candidate for separate model admission."""
    if type(expected_sha256) is not str:
        raise ValueError("a separately retained record pin is required")
    fresh = replay(record, expected_sha256)
    if fresh["request"]["operation"] == "search":
        raise ValueError("select and recompile one ordered word before drafting")
    provider, _ = _provider()
    graph = fresh["result"]
    if graph["source_digest"] != provider.source.digest:
        raise ValueError("formal relation changed during projection")
    return FormalDraft(
        expected_sha256, provider.source.digest,
        provider.stock(graph["initial"]),
        tuple(provider.events[k] for k in fresh["request"]["marks"]),
        provider.stock(graph["final"]),
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("example")
    for name in ("run", "replay"):
        command = commands.add_parser(name, allow_abbrev=False)
        command.add_argument("file", help="UTF-8 JSON file or - for stdin")
        if name == "replay":
            command.add_argument("--pin", help="separately retained record SHA-256")
    args = parser.parse_args(argv)
    try:
        if args.command == "example":
            value = example()
        else:
            if args.file == "-":
                raw = sys.stdin.buffer.read(MAX_BYTES + 1)
            else:
                with Path(args.file).open("rb") as stream:
                    raw = stream.read(MAX_BYTES + 1)
            data = decode(raw)
            value = run(data) if args.command == "run" else replay(data, args.pin)
        sys.stdout.buffer.write(encode(value) + b"\n")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
