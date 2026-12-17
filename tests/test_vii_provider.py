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
