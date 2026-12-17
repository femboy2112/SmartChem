"""Direct oracle and mutation controls. No donor checkout required by the suite."""
from dataclasses import dataclass, field, replace

import pytest

from experiments import principia_event_control as audit


@dataclass(frozen=True)
class _Advisory:
    rank: int
    note: str = field(compare=False)


def test_literal_mutations_are_visible_even_for_equal_values():
    a = _Advisory(1, "first")
    b = _Advisory(1, "second")
    assert a == b and audit.digest(a) != audit.digest(b)
    assert audit.digest((a, b)) != audit.digest((b, a))
    assert audit.digest((a, a, b)) != audit.digest((a, b))
    assert audit.digest((1,)) != audit.digest((True,))
    assert audit.digest((1,)) != audit.digest(frozenset({1}))
    assert audit.digest(frozenset({2, 3})) == audit.digest(frozenset({3, 2}))
    with pytest.raises(TypeError, match="unfrozen"):
        audit.digest({"x": 1})


def test_literal_result_detects_changed_work_multiplicity_and_truncation():
    from smartchem.experiment.event_search import search_event_routes
    from smartchem.verification import VerificationContext, VerificationPolicy

    target, options = audit._inputs("ring")
    context = VerificationContext(VerificationPolicy())
    with context.activate():
        result = search_event_routes(target, **options)
    ledger = context.meter.snapshot()
    original = audit._contract(result, ledger)
    assert original["canonical_work"] > 1 and len(result.routes) == 1
    changed = replace(ledger, canonical_work=ledger.canonical_work + 1)
    assert audit._contract(result, changed)["work"] != original["work"]
    duplicate = replace(result, routes=result.routes * 2)
    tracked = audit._contract(duplicate, ledger)
    assert tracked["ordered_routes"] == original["ordered_routes"] * 2
    assert tracked["literal"] != original["literal"]
    assert tracked["recognition"] != original["recognition"]
    receipt = replace(result.receipt, result_limit_saturated=True)
    assert audit.digest(replace(result, receipt=receipt)) != original["literal"]
    assert target != audit._inputs("reversed")[0]


def test_scope_independent_of_order_and_stop_reasons():
    data = audit._worker("direct", "check")
    assert data["return"] == data["ring"]
    assert data["cap"]["receipt"]["max_routes"] == 1
    assert data["cap"]["ordered_routes"] == data["ring"]["ordered_routes"]
    assert not data["cap"]["receipt"]["result_limit_saturated"]
    assert data["starved"]["receipt"]["lateral_match_truncated"] > 0
    assert not data["starved"]["complete"]
    assert data["tiny"]["receipt"]["expansions_attempted"] == 0
    assert data["changed_stock"]["ordered_routes"] != data["ring"]["ordered_routes"]
    assert data["reversed"]["literal"] != data["ring"]["literal"]


def test_export_stays_inside_private_root(tmp_path):
    with pytest.raises(ValueError, match="tracked path"):
        audit._export(tmp_path, {"smartchem/../unexpected": b""})
    assert not list(tmp_path.iterdir())


def test_overflow_requires_ordered_prefix_and_untruncated_restore():
    both = {"receipt": {"result_limit_saturated": False}, "ordered_routes": ["a", "b"]}
    first = {"receipt": {"result_limit_saturated": True}, "ordered_routes": ["a"], "complete": False}
    rows = {"both": both, "first": first, "restore": both}
    audit._check_overflow(rows)
    for mutation in [
        {"first": {**first, "ordered_routes": ["b"]}},
        {"first": {**first, "complete": True}},
        {"restore": first},
        {"both": {**both, "ordered_routes": ["a", "a"]}, "restore": {**both, "ordered_routes": ["a", "a"]}},
    ]:
        with pytest.raises(ValueError):
            audit._check_overflow({**rows, **mutation})
