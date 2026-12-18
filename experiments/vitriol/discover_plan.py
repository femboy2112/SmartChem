"""Joint material accounting for a chosen path through the Playground.

All events are interpreted at one explicitly hypothetical location.
This projection contains no physical process, rate law or transport.
"""

from collections import Counter
from dataclasses import asdict
from pathlib import Path

from experiments import vitriol_marked as marked
from experiments import vitriol_provider as addition
from experiments.principia import history as h
from experiments.principia.history_interface import compile_inventory_interface

from . import bridge, core, discover, world

SCHEMA = "vitriol-discover-plan/1"
MAX_STEPS = 8
_PLACE = "One shared formal stock, phase unknown"
_KINDS = frozenset({h.EventKind.PROPOSED})


def _source():
    discover._check()
    return core._sha(
        core.encode([discover._IMPORTED, core._sha(Path(__file__).read_bytes())])
    )


_IMPORTED = _source()


def _select(req, cards):
    core._fields(req, "schema start direction steps")
    steps, current = req["steps"], req["start"]
    if (
        req["schema"] != SCHEMA
        or type(current) is not str
        or current not in cards
        or req["direction"] not in ("from", "into")
        or type(steps) is not list
        or not 1 <= len(steps) <= MAX_STEPS
    ):
        raise ValueError(
            "Select a listed material, a direction and one to eight paths."
        )
    reverse = req["direction"] == "into"
    allowed = {
        provider + "/" + rule.mark: (provider, rule)
        for provider, rule in discover._rules()
    }
    word = []
    for step in steps:
        core._fields(step, "path next")
        key, target = step["path"], step["next"]
        if type(key) is not str or key not in allowed or type(target) is not str:
            raise ValueError(
                "Choose an available path and a material on the other side."
            )
        _, rule = allowed[key]
        before, after = (
            (rule.outputs, rule.inputs) if reverse else (rule.inputs, rule.outputs)
        )
        if current not in discover._ids(before) or target not in discover._ids(after):
            raise ValueError("The selected path does not connect these two entries.")
        word.append(key)
        current = target
    if reverse:
        word.reverse()
    return tuple(word), allowed


def _identity(card):
    # Parse only literal provider declarations, never the user's text.
    m = marked.parse_marked_smiles(card["smiles"])
    identity = marked.IDENTITY.key(m)
    if identity is None:
        raise ValueError("Unresolved marked structure.")
    return {
        "identity": identity,
        "smiles": card["smiles"],
        "charge": m.charge,
        "configuration": marked.IDENTITY.configuration(m).status.value,
        "atoms": [asdict(a) for a in m.atoms],
        "bonds": [[b.i, b.j, b.order] for b in sorted(m.bonds)],
        "tetrahedral": m.tetrahedral,
        "directions": m.directions,
    }


def _bind(path, provider, rule, cards, seen):
    """Check the shared-stock embedding, including each provider's native address."""
    proof = path["proof"]
    prefix = "A/" if provider == addition.SCHEMA else ""
    native = rule.inputs + rule.outputs
    names = discover._ids(native)
    if (
        provider not in (addition.SCHEMA, marked.SCHEMA, bridge.SCHEMA)
        or proof["provider"] != provider
        or proof["id"] != rule.mark
        or path["id"] != provider + "/" + rule.mark
        or path["model"] != "NO_MODEL"
        or path["status"] != "FORMAL_CANDIDATE"
        or proof["round_trip"] is not True
        or path["inputs"] != discover._ids(rule.inputs)
        or path["outputs"] != discover._ids(rule.outputs)
        or proof["inputs"] != list(rule.inputs)
        or proof["outputs"] != list(rule.outputs)
        or core.encode(proof["required"]) != core.encode(dict(Counter(rule.inputs)))
        or core.encode(proof["final"]) != core.encode(dict(Counter(rule.outputs)))
    ):
        raise ValueError("Inconsistent formal event or stock.")
    for key, address, node in zip(names, native, proof["nodes"], strict=True):
        if (
            node["material"] != key
            or address != prefix + key
            or node["id"] != address
            or node.get("compartment") != (prefix[:-1] or None)
            or node.get("phase", "UNKNOWN") != "UNKNOWN"
        ):
            raise ValueError(
                "Cannot merge this location or phase into one formal stock."
            )
        if key not in seen:
            seen[key] = _identity(cards[key])
        reference = seen[key]
        actual = {k: node[k] for k in reference if k in node}
        actual.setdefault("directions", [])
        if core.encode(reference) != core.encode(actual):
            raise ValueError("The marked forms of a shared material differ.")


def _execute(word, allowed, cards):
    # Repeated occurrences reuse only the witness, never the transition.
    paths, seen = {}, {}
    for key in dict.fromkeys(word):
        provider, rule = allowed[key]
        path = discover._path(provider, rule, cards)
        _bind(path, provider, rule, cards, seen)
        paths[key] = path
    slots = {
        k: h.Material(row["identity"], "UNKNOWN", _PLACE) for k, row in seen.items()
    }
    labels = {v: k for k, v in slots.items()}
    if len(labels) != len(slots):
        raise ValueError("The selected labels alias the same material.")

    def side(names):
        return h.inventory(Counter(slots[k] for k in names))

    def counts(stock):
        return {labels[m]: n for m, n in stock}

    events = {
        k: h.ReactionEvent(
            k,
            path["label"],
            _IMPORTED,
            core._sha(core.encode(path)),
            h.EventKind.PROPOSED,
            side(path["inputs"]),
            side(path["outputs"]),
        )
        for k, path in paths.items()
    }
    source = h.SourceRelation(SCHEMA, _IMPORTED, _PLACE, (), tuple(events.values()))
    interface = compile_inventory_interface(
        source,
        word,
        trusted_source_digest=source.digest,
        kinds=_KINDS,
        event_limit=MAX_STEPS,
    )
    states = [interface.required]
    for key in word:
        stock = h.forward_incidence(events[key], states[-1])
        if stock is None:
            raise ValueError("The proposed stock is insufficient.")
        if h.reciprocal_incidence(events[key], stock) != states[-1]:
            raise ValueError("The whole inventory failed inverse replay.")
        states.append(stock)
    if interface.apply(states[0]) != states[-1]:
        raise ValueError("The composed stock change disagrees with replay.")

    # Exhibit why each positive component is essential. Entry i is the
    # first chronological step that fails when one such copy is removed.
    shortage = {}
    for material, _ in interface.required:
        reduced = Counter(dict(interface.required))
        reduced[material] -= 1
        stock = h.inventory(+reduced)
        for i, key in enumerate(word, start=1):
            stock = h.forward_incidence(events[key], stock)
            if stock is None:
                shortage[labels[material]] = i
                break
        else:
            raise ValueError("The proposed stock is not minimal.")
    return {
        "status": "FORMAL_CANDIDATE",
        "model": "NO_MODEL",
        "units": "molecule copies",
        "scope": _PLACE,
        "source_digest": source.digest,
        "round_trip": True,
        "paths": [paths[key] for key in word],
        "frames": [counts(state) for state in states],
        "required": counts(states[0]),
        "final": counts(states[-1]),
        "shortage_step": shortage,
    }


def run(spec):
    """Return the least stock and all chronological states for this exact proposed word."""
    if _source() != _IMPORTED:
        raise ValueError("Plan source changed after import.")
    req = world._snapshot(spec)
    cards = {row["id"]: row for row in discover._cards()}
    word, allowed = _select(req, cards)
    result = _execute(word, allowed, cards)
    checks = {
        "source_sha256": _IMPORTED,
        "spec_sha256": core._sha(core.encode(req)),
        "disposition": "FORMAL_ONLY",
        "mechanism": "NO_MODEL",
        "uncertainty": "UNKNOWN",
        "empirical": "UNVERIFIED",
    }
    record = {"spec": req, "result": result, "verification": checks}
    if _source() != _IMPORTED:
        raise ValueError("Plan source changed during execution.")
    checks["record_sha256"] = core._sha(core.encode(record))
    return world._snapshot(record)


def replay(record, *, expected_sha256=None):
    saved = world._snapshot(record)
    core._fields(saved, "spec result verification")
    fresh = run(saved["spec"])
    if expected_sha256 is not None and (
        type(expected_sha256) is not str
        or expected_sha256 != fresh["verification"]["record_sha256"]
    ):
        raise ValueError("Plan pin mismatch.")
    if core.encode(saved) != core.encode(fresh):
        raise ValueError("Plan replay mismatch.")
    return fresh
