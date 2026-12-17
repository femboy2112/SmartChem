"""Journal acceptance frozen in docs/research/vitriol/recovery/SCOPE.md."""

import copy
import hashlib
import os
import signal
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from experiments.vitriol import core
from experiments.vitriol import ensemble as e

pytestmark = pytest.mark.skipif(
    sys.platform != "linux", reason="Linux durability scope"
)


def plan():
    spec = e.example()["specs"][0]
    spec["schedule"][0]["n_steps"] = 2
    return {"schema": "vitriol-ensemble/1", "specs": [spec, copy.deepcopy(spec)]}


@pytest.fixture(scope="module")
def raw():
    return core.encode(core.run(plan()["specs"][0]))


@pytest.fixture
def fast(monkeypatch, raw):
    calls = []

    def recorded(op, data, **kwargs):
        calls.append(op)
        if op == "run":
            assert data == core.encode(plan()["specs"][0])
        else:
            assert op == "replay" and data == raw
        return raw

    monkeypatch.setattr(e.server, "execute", recorded)
    return calls


def snapshot(directory):
    return {p.name: p.read_bytes() for p in directory.iterdir()}


def test_sync_order(tmp_path, fast, monkeypatch):
    events = []
    directory = tmp_path / "trial"
    sync, link, replace = os.fsync, os.link, os.replace

    def sync_call(fd):
        sync(fd)
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            events.append(
                "parent" if os.fstat(fd).st_ino == tmp_path.stat().st_ino else "dir"
            )
        else:
            events.append("data")

    def link_call(src, dst, **kwargs):
        link(src, dst, **kwargs)
        events.append(Path(dst).name)

    def replace_call(src, dst, **kwargs):
        replace(src, dst, **kwargs)
        events.append(Path(dst).name)

    monkeypatch.setattr(os, "fsync", sync_call)
    monkeypatch.setattr(os, "link", link_call)
    monkeypatch.setattr(os, "replace", replace_call)
    e.start(
        plan(), directory, limit=1, notify=lambda i, _: events.append(f"notice {i}")
    )
    assert events == [
        "parent",
        "data",
        "prefix-0000.json",
        "dir",
        "data",
        "checkpoint.json",
        "dir",
        "notice 0",
        "data",
        "0001.json",
        "dir",
        "data",
        "prefix-0001.json",
        "dir",
        "data",
        "checkpoint.json",
        "dir",
        "notice 1",
    ]


def test_reject_legacy_checkpoint(tmp_path, fast):
    directory = tmp_path / "trial"
    state = e.start(plan(), directory, limit=1)
    state["schema"] = "vitriol-checkpoint/1"
    del state["pin"]
    state["pin"] = hashlib.sha256(core.encode(state)).hexdigest()
    (directory / "checkpoint.json").write_bytes(core.encode(state))
    before = snapshot(directory)
    with pytest.raises(ValueError, match="legacy|original"):
        e.resume(plan(), directory, pin=state["pin"])
    assert snapshot(directory) == before


def test_reject_visible_unrelated_file(tmp_path, fast):
    directory = tmp_path / "trial"
    state = e.start(plan(), directory, limit=1)
    (directory / "0003.json").write_bytes(b"{}")
    before = snapshot(directory)
    with pytest.raises(ValueError):
        e.resume(plan(), directory, pin=state["pin"])
    assert snapshot(directory) == before


def test_serialized_access(tmp_path, fast):
    directory = tmp_path / "trial"

    def observe(i, pin):
        with pytest.raises((ValueError, BlockingIOError), match="busy|lock"):
            e.resume(plan(), directory, pin=pin)

    e.start(plan(), directory, limit=1, notify=observe)
    assert fast == ["run"]


def test_symlink_root(tmp_path, fast):
    directory = tmp_path / "trial"
    state = e.start(plan(), directory, limit=1)
    linked = tmp_path / "link"
    linked.symlink_to(directory, target_is_directory=True)
    with pytest.raises((OSError, ValueError)):
        e.resume(plan(), linked, pin=state["pin"])
    assert not (directory / "0002.json").exists()


def test_lost_pointer_trusted_earlier_prefix(tmp_path, fast):
    directory = tmp_path / "trial"
    before = e.start(plan(), directory, limit=1)
    end = e.resume(plan(), directory, pin=before["pin"])
    original = snapshot(directory)
    (directory / "checkpoint.json").unlink()
    with pytest.raises(ValueError):
        e.recover(plan(), directory, pin="0" * 64)
    assert not (directory / "checkpoint.json").exists()
    assert e.recover(plan(), directory, pin=before["pin"]) == end
    assert fast == ["run", "run", "replay", "replay"]
    assert snapshot(directory) == original


# A whole interpreter dies while writing. The parent then recovers the same
# files, exercising a separate process from the crashed writer.
_CHILD = """
import os, signal, sys
from pathlib import Path
from experiments.vitriol import core, ensemble as e
root, pin, cut = sys.argv[1:]
directory = Path(root) / "trial"
plan = core.decode((Path(root) / "plan.json").read_bytes())
if cut != "pointer":
    e.server.execute = lambda *a, **k: (directory / "0001.json").read_bytes()
sync, link, replace = os.fsync, os.link, os.replace
def die():
    os.kill(os.getpid(), signal.SIGKILL)
def after_sync(fd):
    sync(fd)
    import stat
    if cut == "temporary" and stat.S_ISREG(os.fstat(fd).st_mode):
        die()
def after_link(src,dst,**kw):
    link(src,dst,**kw)
    if Path(dst).name == cut:
        die()
def after_replace(src,dst,**kw):
    replace(src,dst,**kw)
    if cut == "pointer":
        die()
os.fsync,os.link,os.replace = after_sync,after_link,after_replace
e.resume(plan, directory, pin=pin)
"""


@pytest.mark.parametrize(
    "cut", ["temporary", "0002.json", "prefix-0002.json", "pointer"]
)
def test_abrupt_death_and_restart(tmp_path, raw, cut, monkeypatch):
    directory = tmp_path / "trial"
    (tmp_path / "plan.json").write_bytes(core.encode(plan()))
    with monkeypatch.context() as patch:
        patch.setattr(e.server, "execute", lambda *_: raw)
        direct = e.start(plan(), tmp_path / "direct")
        first = e.start(plan(), directory, limit=1)
    proc = subprocess.run(
        [sys.executable, "-c", _CHILD, str(tmp_path), first["pin"], cut],
        check=False,
        timeout=90,
    )
    assert proc.returncode == -signal.SIGKILL
    assert (directory / "0001.json").read_bytes() == raw
    if cut == "pointer":
        with pytest.raises(ValueError):
            e.resume(plan(), directory, pin=first["pin"])
    state = e.recover(plan(), directory, pin=first["pin"])
    assert state["completed"] == (2 if cut == "pointer" else 1)
    assert e.resume(plan(), directory, pin=state["pin"]) == direct
    assert snapshot(directory) == snapshot(tmp_path / "direct")
