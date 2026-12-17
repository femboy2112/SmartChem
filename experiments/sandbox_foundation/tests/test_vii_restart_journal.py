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
    # Skip durability checks on previously copied records. Only cut
    # the synchronization of the working file for the new member.
    if cut == "temporary" and Path(os.readlink(f"/proc/self/fd/{fd}")).name == ".pending":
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
    if cut == "temporary":
        assert (directory / ".pending").read_bytes() == raw
        assert not (directory / "0002.json").exists()
    assert (directory / "0001.json").read_bytes() == raw
    if cut == "pointer":
        with pytest.raises(ValueError):
            e.resume(plan(), directory, pin=first["pin"])
    state = e.recover(plan(), directory, pin=first["pin"])
    assert state["completed"] == (2 if cut == "pointer" else 1)
    assert e.resume(plan(), directory, pin=state["pin"]) == direct
    assert snapshot(directory) == snapshot(tmp_path / "direct")


@pytest.mark.parametrize(
    "attack",
    [
        "missing",
        "truncated",
        "oversized",
        "wrong",
        "noncanonical",
        "reserved",
        "symlink",
        "hardlink",
        "fifo",
        "permissions",
        "earlier",
        "later",
    ],
)
def test_recovery_rejects_before_replaying(tmp_path, fast, attack):
    directory = tmp_path / "trial"
    before = e.start(plan(), directory, limit=1)
    pin = before["pin"]
    file = directory / "prefix-0001.json"
    pointer = directory / "checkpoint.json"
    original = pointer.read_bytes()
    if attack == "missing":
        file.unlink()
    elif attack == "truncated":
        file.write_bytes(b"{")
    elif attack == "oversized":
        file.write_bytes(b" " * core.LIMIT)
    elif attack == "wrong":
        file.write_bytes((directory / "prefix-0000.json").read_bytes())
    elif attack == "noncanonical":
        member = directory / "0001.json"
        member.write_bytes(member.read_bytes() + b"\n")
    elif attack == "reserved":
        (directory / ".pending").symlink_to(file)
    elif attack == "symlink":
        file.unlink()
        file.symlink_to(pointer)
    elif attack == "hardlink":
        os.link(file, tmp_path / "outside")
    elif attack == "fifo":
        os.mkfifo(directory / "0002.json")
    elif attack == "permissions":
        directory.chmod(0o755)
    elif attack == "earlier":
        pointer.write_bytes((directory / "prefix-0000.json").read_bytes())
    elif attack == "later":
        (directory / "prefix-0002.json").write_bytes(original)
    current = pointer.read_bytes()
    with pytest.raises(ValueError):
        e.recover(plan(), directory, pin=pin)
    assert fast == ["run"]
    assert current == pointer.read_bytes()


def test_rehash_everything_still_fails_reexecution(tmp_path, raw, monkeypatch):
    directory = tmp_path / "trial"
    with monkeypatch.context() as patch:
        patch.setattr(e.server, "execute", lambda *_: raw)
        e.start(plan(), directory, limit=1)
    forged = core.decode(raw)
    forged["verification"].pop("record_sha256")
    forged["verification"]["empirical"] = "validated"
    forged["verification"]["record_sha256"] = hashlib.sha256(
        core.encode(forged)
    ).hexdigest()
    data = core.encode(forged)
    (directory / "0001.json").write_bytes(data)
    state = e._checkpoint(e._context(plan()), [hashlib.sha256(data).hexdigest()])
    (directory / "prefix-0001.json").write_bytes(core.encode(state))
    (directory / "checkpoint.json").unlink()
    before = snapshot(directory)
    with pytest.raises(ValueError, match="replay mismatch"):
        e.recover(plan(), directory, pin=e.initial_pin(plan()))
    assert snapshot(directory) == before


@pytest.mark.parametrize("cut", [0, 1, 12, -1, None])
def test_lost_bootstrap(tmp_path, fast, cut):
    directory = tmp_path / "trial"
    anchor = e.initial_pin(plan())
    directory.mkdir(mode=0o700)
    initial = core.encode(e._checkpoint(e._context(plan()), []))
    (directory / ".pending").write_bytes(initial[:cut])
    with pytest.raises(ValueError):
        e.recover(plan(), directory, pin="0" * 64)
    assert (directory / ".pending").exists()
    empty = e.recover(plan(), directory, pin=anchor)
    assert empty["pin"] == anchor and empty["completed"] == 0
    assert fast == []
    e.resume(plan(), directory, pin=anchor, limit=1)
    assert fast == ["run"]
    assert not (directory / ".pending").exists()


def test_failed_directory_sync_loses_notice(tmp_path, fast, monkeypatch):
    directory = tmp_path / "trial"
    pins = {}
    sync = os.fsync

    def fail_after_replacement(fd):
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            pointer = directory / "checkpoint.json"
            if pointer.exists() and core.decode(pointer.read_bytes())["completed"] == 1:
                raise OSError("simulated I/O error")
        sync(fd)

    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", fail_after_replacement)
        with pytest.raises(OSError, match="simulated"):
            e.start(plan(), directory, notify=pins.__setitem__)
    assert pins == {0: e.initial_pin(plan())}
    state = e.recover(plan(), directory, pin=pins[0])
    assert state["completed"] == 1
    assert fast == ["run", "replay"]


def test_cancel_real_supervised_process(tmp_path, monkeypatch):
    directory = tmp_path / "trial"
    jobs = []
    popen = subprocess.Popen

    def track(*args, **kwargs):
        jobs.append(popen(*args, **kwargs))
        return jobs[-1]

    pins = {}
    with monkeypatch.context() as patch:
        patch.setattr(e.server.subprocess, "Popen", track)
        with pytest.raises(InterruptedError):
            e.start(
                plan(), directory, notify=pins.__setitem__, cancelled=lambda: bool(jobs)
            )
    assert pins == {0: e.initial_pin(plan())}
    assert len(jobs) == 1
    assert jobs[0].returncode == -signal.SIGKILL
    assert not (directory / "0001.json").exists()
    assert e.verify(plan(), directory, pin=pins[0])["completed"] == 0


def test_cancel_after_worker_before_commit(tmp_path, fast):
    directory = tmp_path / "trial"
    with pytest.raises(InterruptedError):
        e.start(plan(), directory, cancelled=lambda: bool(fast))
    assert fast == ["run"]
    assert e.verify(plan(), directory, pin=e.initial_pin(plan()))["completed"] == 0
    assert not (directory / "0001.json").exists()


def test_cancel_replay_without_writing(tmp_path, fast):
    directory = tmp_path / "trial"
    first = e.start(plan(), directory, limit=1)
    e.resume(plan(), directory, pin=first["pin"])
    (directory / "checkpoint.json").unlink()
    before = snapshot(directory)
    with pytest.raises(InterruptedError):
        e.recover(
            plan(), directory, pin=first["pin"], cancelled=lambda: "replay" in fast
        )
    assert fast == ["run", "run", "replay"]
    assert snapshot(directory) == before


def test_full_bound_keeps_order_and_multiplicity(tmp_path, fast):
    directory = tmp_path / "trial"
    longest = plan()
    longest["specs"] *= 8
    anchor = e.initial_pin(longest)
    first = e.start(longest, directory, limit=1)
    assert fast == ["run"]
    final = e.resume(longest, directory, pin=first["pin"], limit=15)
    assert final["completed"] == 16 and final["complete"]
    assert e.recover(longest, directory, pin=anchor) == final
    assert fast == ["run"] * 16 + ["replay"] * 16
    assert len(list(directory.iterdir())) == 16 + 17 + 1


def test_reordered_distinct_experiments_never_promoted(tmp_path, monkeypatch):
    varied = plan()
    varied["specs"][1]["schedule"][0]["n_steps"] += 1

    def run(op, data):
        assert op == "run"
        return core.encode(core.run(core.decode(data)))

    monkeypatch.setattr(e.server, "execute", run)
    directory = tmp_path / "trial"
    state = e.start(varied, directory)
    first, second = (directory / "0001.json", directory / "0002.json")
    a, b = first.read_bytes(), second.read_bytes()
    assert a != b
    first.write_bytes(b)
    second.write_bytes(a)
    with pytest.raises(ValueError, match="wrong experiment"):
        e.recover(varied, directory, pin=state["pin"])


def test_restore_each_synchronized_directory_image(tmp_path, fast, monkeypatch):
    # Simulate losing every change after the previous successful directory
    # fsync. This is a filesystem model, separate from the SIGKILL trials.
    direct = tmp_path / "direct"
    sync = os.fsync
    images = []

    def retain(fd):
        sync(fd)
        info = os.fstat(fd)
        if stat.S_ISDIR(info.st_mode) and info.st_ino == direct.stat().st_ino:
            images.append(snapshot(direct))

    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", retain)
        end = e.start(plan(), direct)
    assert len(images) == 2 + 3 * 2
    anchor = e.initial_pin(plan())
    # Empty journal, empty pointer, then member/journal/pointer for each
    # experiment. A still-visible old pointer stays authoritative.
    for i, (files, count) in enumerate(
        zip(images, (0, 0, 0, 0, 1, 1, 1, 2), strict=True)
    ):
        copy = tmp_path / f"cut-{i}"
        copy.mkdir(mode=0o700)
        for name, content in files.items():
            (copy / name).write_bytes(content)
        fast.clear()
        recovered = e.recover(plan(), copy, pin=anchor)
        assert recovered["completed"] == count
        assert e.resume(plan(), copy, pin=recovered["pin"]) == end
        assert fast == ["replay"] * count + ["run"] * (2 - count)
        assert snapshot(copy) == snapshot(direct)


def test_cancel_on_progress_before_next_worker(tmp_path, fast):
    directory = tmp_path / "trial"
    pins = {}
    with pytest.raises(InterruptedError):
        e.start(plan(), directory, notify=pins.__setitem__, cancelled=lambda: 1 in pins)
    assert fast == ["run"] and set(pins) == {0, 1}
    assert e.resume(plan(), directory, pin=pins[1])["complete"]
    assert fast == ["run", "run"]


def test_unknown_private_directory_never_discards_unrelated_data(tmp_path):
    # Before even the first journal entry exists the working name is
    # ambiguous. Only torn prefixes of the expected initialization bytes
    # can be recovered automatically.
    directory = tmp_path / "other"
    directory.mkdir(mode=0o700)
    (directory / ".pending").write_bytes(b"unrelated work")
    old = snapshot(directory)
    with pytest.raises(ValueError, match="initial"):
        e.recover(plan(), directory, pin=e.initial_pin(plan()))
    assert snapshot(directory) == old
