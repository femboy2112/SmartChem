"""CLI and Python accept only the same bounded ordered experiments."""

import io
import subprocess
import sys

import pytest

from experiments.vitriol import core
from experiments.vitriol import ensemble as e


def small():
    spec = e.example()["specs"][0]
    spec["schedule"][0]["n_steps"] = 2
    return spec


def command(*args, data):
    return subprocess.run(
        [sys.executable, "-m", "experiments.vitriol.ensemble", *args],
        input=data,
        capture_output=True,
        check=False,
        timeout=90,
    )


def test_compose_detaches_inputs_and_preserves_duplicates():
    spec = small()
    plan = e.compose(spec, spec)
    spec["schedule"].clear()
    assert plan == {"schema": "vitriol-ensemble/1", "specs": [small(), small()]}
    assert e.read_plan(io.BytesIO(core.encode(plan))) == plan
    with pytest.raises(ValueError):
        e.compose()
    with pytest.raises(ValueError):
        e.compose(*([small()] * 17))


def test_ingress_bound_and_duplicate_keys():
    oversized = io.BytesIO(b" " * (core.LIMIT * 2))
    with pytest.raises(ValueError, match="MiB"):
        e.read_plan(oversized)
    assert oversized.tell() == core.LIMIT + 1
    with pytest.raises(ValueError, match="duplicate"):
        e.read_plan(io.BytesIO(b'{"schema":1,"schema":2}'))


@pytest.mark.parametrize("schema", ["vitriol-field/1", "vitriol/2", None, True])
def test_reject_domain_before_work(tmp_path, monkeypatch, schema):
    monkeypatch.setattr(
        e.server, "execute", lambda *_: pytest.fail("unexpected worker")
    )
    tail = dict(small(), schema=schema)
    plan = {"schema": "vitriol-ensemble/1", "specs": [small(), tail]}
    for operation, args in (
        (e.compose, (small(), tail)),
        (e.read_plan, (io.BytesIO(core.encode(plan)),)),
        (e.initial_pin, (plan,)),
        (e.start, (plan, tmp_path / "run")),
    ):
        with pytest.raises(ValueError, match="vitriol/1"):
            operation(*args)
    assert not (tmp_path / "run").exists()


def test_refuse_plan_swapped_after_anchor(tmp_path):
    plan = e.compose(small())
    pin = e.initial_pin(plan)
    plan["specs"][0]["schedule"][0]["n_steps"] += 1
    with pytest.raises(ValueError, match="pin"):
        e.start(plan, tmp_path / "run", pin=pin)
    assert not (tmp_path / "run").exists()


def test_stdin_new_plan_resumes_across_cli_and_python(tmp_path):
    file = tmp_path / "spec.json"
    spec = core.encode(small())
    file.write_bytes(spec)
    composed = command("compose", file, "-", data=spec)
    assert composed.returncode == 0, composed.stderr
    plan = e.compose(small(), small())
    assert composed.stdout == core.encode(plan) + b"\n"
    anchor = command("anchor", "-", data=composed.stdout)
    assert anchor.returncode == 0, anchor.stderr
    pin = core.decode(anchor.stdout)["pin"]
    assert pin == e.initial_pin(plan)
    directory = tmp_path / "run"
    stopped = command(
        "start", "-", directory, "--pin", pin, "--limit", "1", data=composed.stdout
    )
    assert stopped.returncode == 0, stopped.stderr
    first = core.decode(stopped.stdout)
    assert first["completed"] == 1 and not first["complete"]
    assert stopped.stderr.splitlines() == [
        f"completed=0 pin={pin}".encode(),
        f"completed=1 pin={first['pin']}".encode(),
    ]
    (directory / "checkpoint.json").unlink()
    recovered = command("recover", "-", directory, "--pin", pin, data=composed.stdout)
    assert recovered.returncode == 0, recovered.stderr
    assert recovered.stdout == stopped.stdout
    end = e.resume(plan, directory, pin=first["pin"])
    assert end["completed"] == 2 and end["complete"]
    direct = core.encode(core.run(small()))
    assert (directory / "0001.json").read_bytes() == direct
    assert (directory / "0002.json").read_bytes() == direct


def test_reject_ambiguous_or_unsupported_stdin(tmp_path):
    spec = core.encode(small())
    repeated = command("compose", "-", "-", data=spec)
    assert repeated.returncode == 2 and b"stdin" in repeated.stderr
    plan = {
        "schema": "vitriol-ensemble/1",
        "specs": [small(), {"schema": "vitriol-field/1", "model": "tracer"}],
    }
    run = tmp_path / "run"
    refused = command("start", "-", run, "--limit", "1", data=core.encode(plan))
    assert refused.returncode == 2 and b"vitriol/1" in refused.stderr
    assert not run.exists()


def test_combined_input_cap_and_nonbinary_stream(tmp_path):
    path = tmp_path / "member"
    path.write_bytes(core.encode(small()) + b" " * (core.LIMIT // 2))
    with pytest.raises(ValueError, match="combined"):
        e._compose_files([path, path])
    with pytest.raises(ValueError, match="sixteen"):
        e._compose_files([tmp_path / "missing"] * 17)
    with pytest.raises(ValueError, match="binary"):
        e.read_plan(io.StringIO("{}"))


def test_keyboard_interrupt_reports_recovery_and_releases_lock(
    tmp_path, monkeypatch, capsys
):
    def interrupt(*_args):
        raise KeyboardInterrupt

    plan = e.compose(small())
    path = tmp_path / "plan"
    path.write_bytes(core.encode(plan))
    directory = tmp_path / "run"
    monkeypatch.setattr(sys, "argv", ["ensemble", "start", str(path), str(directory)])
    monkeypatch.setattr(e.server, "execute", interrupt)
    with pytest.raises(SystemExit) as error:
        e.main()
    assert error.value.code == 130
    stdout, stderr = capsys.readouterr()
    pin = e.initial_pin(plan)
    assert not stdout and f"completed=0 pin={pin}" in stderr and "recover" in stderr
    assert e.recover(plan, directory, pin=pin)["completed"] == 0
