"""Ordered series under stops, worker errors, drift and hostile record replacement."""

import copy
import hashlib
from pathlib import Path

import pytest

from experiments.vitriol import core
from experiments.vitriol import ensemble as e


def _plan():
    plan = e.example()
    plan["specs"] = [plan["specs"][0]]
    plan["specs"][0]["schedule"][0]["n_steps"] = 2
    return plan


def test_lab_does_not_stamp_an_edited_file_over_imported_code(monkeypatch):
    # Equivalent to adding a comment to a source file in a running notebook.
    # The loaded implementation can no longer assert identity with disk.
    original = Path.read_bytes

    def edited(path):
        raw = original(path)
        return raw + b"# changed" if path == Path(core.__file__) else raw

    monkeypatch.setattr(Path, "read_bytes", edited)
    with pytest.raises(ValueError, match="source"):
        core.run(_plan()["specs"][0])


@pytest.fixture(scope="module")
def reference():
    spec = _plan()["specs"][0]
    return core.encode(core.run(spec))


def test_prefix_resumes_after_interruption_without_skipping_any_member(
    tmp_path, monkeypatch, reference
):
    plan = _plan()
    plan["specs"] *= 3
    first, second = tmp_path / "first", tmp_path / "second"
    calls = []

    def worker(op, data):
        assert op == "run" and data == core.encode(plan["specs"][0])
        calls.append(op)
        if len(calls) == 2:
            raise InterruptedError("stopped")
        return reference

    monkeypatch.setattr(e.server, "execute", worker)
    pins = {}
    with pytest.raises(InterruptedError):
        e.start(plan, first, notify=pins.__setitem__)
    assert set(pins) == {0, 1}
    assert not (first / "0002.json").exists()
    resumed = e.resume(plan, first, pin=pins[1])
    assert len(calls) == 4 and resumed["complete"]
    assert e.start(plan, second) == resumed
    assert len(calls) == 7
    assert {p.name: p.read_bytes() for p in first.iterdir()} == {
        p.name: p.read_bytes() for p in second.iterdir()
    }
    assert e.resume(plan, second, pin=resumed["pin"]) == resumed
    assert len(calls) == 7


def test_interruption_at_checkpoint_publication(tmp_path, reference, monkeypatch):
    plan, directory = _plan(), tmp_path / "run"
    saved = {}
    calls = []

    def worker(*args):
        calls.append(args)
        return reference

    def fail(*args):
        raise OSError("simulated interrupted rename")

    monkeypatch.setattr(e.server, "execute", worker)
    with monkeypatch.context() as patch:
        patch.setattr(e.os, "replace", fail)
        with pytest.raises(OSError):
            e.start(plan, directory, notify=saved.__setitem__)
    assert e.verify(plan, directory, pin=saved[0])["completed"] == 0
    assert (directory / "0001.json").read_bytes() == reference
    assert e.resume(plan, directory, pin=saved[0])["complete"]
    assert len(calls) == 2


def test_resuming_never_overwrites_an_unrelated_file(tmp_path, monkeypatch, reference):
    directory = tmp_path / "run"
    plan = _plan()
    plan["specs"] *= 2
    monkeypatch.setattr(e.server, "execute", lambda *_: reference)
    partial = e.start(plan, directory, limit=1)
    with pytest.raises(FileExistsError):
        e.start(plan, directory)
    path = directory / "0002.json"
    path.write_bytes(b"{}")
    with pytest.raises(ValueError):
        e.resume(plan, directory, pin=partial["pin"])
    assert path.read_bytes() == b"{}"


def test_full_replay_even_if_untrusted_author_recomputes_all_hashes(
    tmp_path, monkeypatch, reference
):
    directory = tmp_path / "run"
    plan = _plan()
    with monkeypatch.context() as patch:
        patch.setattr(e.server, "execute", lambda *_: reference)
        e.start(plan, directory)
    forged = core.decode(reference)
    forged["verification"].pop("record_sha256")
    forged["verification"]["empirical"] = "PASS"
    digest = hashlib.sha256(core.encode(forged)).hexdigest()
    forged["verification"]["record_sha256"] = digest
    data = core.encode(forged)
    state = e._checkpoint(e._context(plan), [hashlib.sha256(data).hexdigest()])
    (directory / "0001.json").write_bytes(data)
    (directory / "checkpoint.json").write_bytes(core.encode(state))
    with pytest.raises(ValueError, match="replay mismatch"):
        e.verify(plan, directory, pin=state["pin"])


def test_runtime_mismatch_before_work(tmp_path, reference, monkeypatch):
    plan, directory = _plan(), tmp_path / "run"
    plan["specs"] *= 2
    with monkeypatch.context() as patch:
        patch.setattr(e.server, "execute", lambda *_: reference)
        state = e.start(plan, directory, limit=1)
    monkeypatch.setattr(e.platform, "python_version", lambda: "other")
    monkeypatch.setattr(
        e.server, "execute", lambda *_: pytest.fail("unexpected execution")
    )
    with pytest.raises(ValueError):
        e.resume(plan, directory, pin=state["pin"])


def test_plan_members_are_checked_up_front(tmp_path):
    plan = _plan()
    bad = copy.deepcopy(plan["specs"][0])
    bad["model"] = "arbitrary"
    plan["specs"].append(bad)
    with pytest.raises(ValueError):
        e.start(plan, tmp_path / "run", limit=1)
    assert not (tmp_path / "run").exists()
