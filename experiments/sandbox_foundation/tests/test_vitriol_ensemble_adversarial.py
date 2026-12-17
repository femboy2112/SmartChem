"""An externally pinned ordered prefix must survive copying, never substitution."""

import copy
import hashlib
import re
import shutil

import pytest

from experiments.vitriol import core
from experiments.vitriol import ensemble as e


@pytest.fixture(scope="module")
def prefix(tmp_path_factory):
    spec = core.demos()[0]["spec"]
    spec["schedule"][0]["n_steps"] = 2
    plan = {"schema": "vitriol-ensemble/1", "specs": [spec, copy.deepcopy(spec)]}
    directory = tmp_path_factory.mktemp("ensemble") / "run"
    partial = e.start(plan, directory, limit=1)
    assert partial["complete"] is False and partial["completed"] == 1
    assert re.fullmatch("[a-f0-9]{64}", partial["pin"])
    assert not (directory / "0002.json").exists()
    return plan, directory, partial["pin"]


def test_portable_prefix_preserves_equal_members_and_rejects_stale_pin(prefix, tmp_path):
    plan, directory, pin = prefix
    copied = shutil.copytree(directory, tmp_path / "copy")
    complete = e.resume(plan, copied, pin=pin, limit=1)
    assert complete["complete"] is True and complete["completed"] == 2
    assert complete["pin"] != pin
    for name in ("0001.json", "0002.json"):
        record = core.decode((copied / name).read_bytes())
        assert record["spec"] == plan["specs"][0]
    with pytest.raises((ValueError, OSError)):
        e.verify(plan, copied, pin=pin)
    verified = e.verify(plan, copied, pin=complete["pin"])
    assert verified["complete"] is True and verified["completed"] == 2


@pytest.mark.parametrize("attack", ["tail", "missing", "redigest", "premature", "pin"])
def test_refuse_changed_prefix_before_advancing(prefix, tmp_path, attack):
    original, directory, pin = prefix
    plan = copy.deepcopy(original)
    copied = shutil.copytree(directory, tmp_path / "copy")
    member = copied / "0001.json"
    checkpoint = copied / "checkpoint.json"
    if attack == "tail":
        plan["specs"][1]["schedule"][0]["n_steps"] += 1
    elif attack == "missing":
        member.unlink()
    elif attack == "redigest":
        record = core.decode(member.read_bytes())
        record["verification"]["empirical"] = "VALIDATED"
        del record["verification"]["record_sha256"]
        digest = hashlib.sha256(core.encode(record)).hexdigest()
        record["verification"]["record_sha256"] = digest
        member.write_bytes(core.encode(record))
    elif attack == "premature":
        state = core.decode(checkpoint.read_bytes())
        state["complete"] = True
        checkpoint.write_bytes(core.encode(state))
    else:
        pin = "0" * 64
    before = checkpoint.read_bytes()
    for operation in (e.resume, e.verify):
        with pytest.raises((ValueError, OSError)):
            operation(plan, copied, pin=pin)
        assert checkpoint.read_bytes() == before
        assert not (copied / "0002.json").exists()


@pytest.mark.parametrize("bad", [True, False, 0, -1, 1.0, 17])
def test_exact_work_limits(tmp_path, bad):
    with pytest.raises((ValueError, OSError)):
        e.start(e.example(), tmp_path / "bad", limit=bad)


@pytest.mark.parametrize("n", [0, 17])
def test_plan_size_checked_before_first_member(tmp_path, n):
    plan = e.example()
    plan["specs"] = plan["specs"][:1] * n
    with pytest.raises((ValueError, OSError)):
        e.start(plan, tmp_path / "bad", limit=1)
    assert not (tmp_path / "bad" / "0001.json").exists()
