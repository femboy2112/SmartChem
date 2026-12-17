"""Boundaries shared by the source-only Python and CLI entry points."""
import subprocess
import sys
from copy import deepcopy
from hashlib import sha256

import pytest

from experiments import vitriol_provider as vp


def _cli(*args, raw=b""):
    return subprocess.run(
        [sys.executable, "-m", "experiments.vitriol_provider", *args],
        input=raw, capture_output=True, timeout=30, check=False,
    )


def test_cli_input_file_stdin_and_pinned_replay(tmp_path):
    request = _cli("example")
    assert request.returncode == 0 and vp.decode(request.stdout) == vp.example()
    expected = vp.run(vp.example())
    path = tmp_path / "request.json"
    path.write_bytes(request.stdout)
    record = _cli("run", str(path))
    assert record.returncode == 0 and record.stdout == vp.encode(expected) + b"\n"
    pin = expected["verification"]["record_sha256"]
    verified = _cli("replay", "-", "--pin", pin, raw=record.stdout)
    assert verified.returncode == 0 and verified.stdout == record.stdout
    for failure in (_cli("replay", "-", "--pin", "0" * 64, raw=record.stdout),
                    _cli("run", "-", raw=b'{"schema":"one","schema":"two"}')):
        assert failure.returncode == 2 and not failure.stdout and b"Traceback" not in failure.stderr


def test_rehashed_graph_and_request_substitution():
    original = vp.run(vp.example())
    pin = original["verification"]["record_sha256"]
    assert vp.replay(original, pin) == original
    for keys, replacement in [
        (("nodes", 5, "legacy", "losses"), []),
        (("nodes", 4, "configuration"), "ABSENT"),
        (("nodes", 5, "atoms", 0, "charge"), 0),
        (("nodes", 5, "atoms", 4, "isotope"), None),
        (("nodes", 5, "tetrahedral", 0, 1), 1),
        (("nodes", 5, "phase"), "aqueous"),
        (("edges", 1, "atom_map", 1), True),
        (("edges", 1, "bond_edits"), []),
        (("edges", 1, "inverse_atom_map", 4), 9),
        (("edges", 1, "evidence"), "a" * 64),
        (("frames", 1, "A/water18"), 2),
        (("required",), {}),
        (("model",), "admitted"),
        (("source_digest",), "a" * 64),
    ]:
        mutant = deepcopy(original)
        obj = mutant["result"]
        for key in keys[:-1]:
            obj = obj[key]
        obj[keys[-1]] = replacement
        payload = {k: mutant[k] for k in ("request", "result")}
        mutant["verification"]["record_sha256"] = sha256(vp.encode(payload)).hexdigest()
        with pytest.raises(ValueError, match="replay"):
            vp.replay(mutant)
    altered = vp.run({**vp.example(), "marks": ["B/move18", "A/R18"]})
    assert vp.replay(altered) == altered
    with pytest.raises(ValueError, match="external pin"):
        vp.replay(altered, expected_sha256=pin)


@pytest.mark.parametrize("raw", [
    b'{"a":1,"a":2}', br'{"a":1,"\u0061":2}', b'{"x":1.0}', b'{"x":NaN}',
    b'{"n":1e4}', b'{"n":Infinity}', b'{"n":1000000001}', b'{"n":"\xff"}', b'[]',
    b'{"n":' + b'[' * 5000, b'{"x":1} {}', br'{"x":"\ud800"}',
])
def test_bad_json(raw):
    with pytest.raises(ValueError):
        vp.decode(raw)


def test_too_large_deep_or_aliasing():
    with pytest.raises(ValueError):
        vp.decode(b" " * (vp.MAX_BYTES + 1))
    with pytest.raises(ValueError):
        vp.decode(b'{"n":' + b"9" * 50000 + b'}')
    cycle = {}
    cycle["self"] = cycle
    with pytest.raises(ValueError):
        vp.run(cycle)
    with pytest.raises(ValueError):
        vp.run({**vp.example(), "initial": {1: 1}})
    request = vp.example()
    record = vp.run(request)
    request["marks"].clear()
    assert record["request"] == vp.example()


@pytest.mark.parametrize("override", [
    {"schema": "vitriol-formal/2"}, {"operation": "run"}, {"operation": ["recompile"]},
    {"initial": {"A/fumarate": True}}, {"initial": {"A/water": 0}}, {"initial": {"A/water": -1}},
    {"initial": {"C/water": 1}}, {"initial": {"A/water": 683}}, {"initial": {"A/water": 2.0}},
    {"marks": ()}, {"marks": ["A/do"]}, {"marks": [None]}, {"marks": ["B/move18"] * 7},
    {"model": "arbitrary"}, {"provider": "__import__"}, {"final": {}},
])
def test_bad_request(override):
    with pytest.raises(ValueError):
        vp.run({**vp.example(), **override})


def test_empty_word_atom_cap_and_search_bounds():
    inventory = {"A/fumarate": 2, "A/water": 676}  # 20 + 2028 = 2048
    result = vp.run({**vp.example(), "initial": inventory, "marks": []})
    assert result["result"]["final"] == inventory
    search = {
        "schema": vp.SCHEMA, "operation": "search", "initial": inventory,
        "final": {}, "depth": 6, "work": 0,
    }
    for bad in ({"depth": True}, {"work": True}, {"work": 4097}, {"depth": 7}, {"work": -1},
                {"depth": -1}, {"final": {**inventory, "A/water": 677}}, {"marks": []}):
        with pytest.raises(ValueError):
            vp.run({**search, **bad})


def test_file_drift_even_on_cached_search(monkeypatch):
    imported = vp._PIN
    monkeypatch.setattr(vp, "_digests", lambda: (*imported[:-1], "changed"))
    with pytest.raises(ValueError, match="source changed"):
        vp.run({"schema": vp.SCHEMA, "operation": "search", "initial": {},
                "final": {}, "depth": 1, "work": 1}, indexed=True)
