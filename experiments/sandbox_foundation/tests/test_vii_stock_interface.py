"""Exercise external bytes and CLI arguments, including a forged model."""
import subprocess
import sys
from copy import deepcopy

import pytest

from experiments.vitriol import bridge, core, world
from experiments.vitriol.server import execute


def cli(action, raw=b"", *args):
    proc = subprocess.run(
        [sys.executable, "-m", "experiments.vitriol", "bridge-" + action, *args],
        capture_output=True,
        input=raw,
        timeout=90,
        check=True,
    )
    assert proc.stdout.endswith(b"\n")
    return proc.stdout[:-1]


def test_projection_wire_and_detached_pin():
    request = bridge.example()
    raw = cli("example")
    assert raw == core.encode(request)
    record = bridge.run(request)
    body = cli("run", raw, "-")
    assert core.encode(record) == body
    pin = record["verification"]["record_sha256"]
    assert cli("replay", body, "-", "--pin", pin) == body
    assert cli("open", body, "-", "--pin", pin) == core.encode(record["world"])
    other = deepcopy(request)
    other["stock"].update(unit="mmol", amount=7)
    with pytest.raises(ValueError):
        execute("bridge-open", core.encode(bridge.run(other)), pin=pin)
    record["world"]["inventory"] = []
    with pytest.raises(ValueError):
        execute("bridge-replay", core.encode(record))


def test_formal_event_cannot_propose_rates():
    request = dict(bridge.example(), operation="infer_rates")
    raw = execute("bridge-run", core.encode(request))
    record = world.decode(raw)
    assert record["decision"] == "NO_MODEL" and record["world"] is None
    assert execute("bridge-replay", raw) == raw
    with pytest.raises(ValueError, match="NO_MODEL"):
        execute("bridge-open", raw)


def test_untrusted_request_is_checked_before_projection():
    request = bridge.example()
    request["stock"].update(amount=7, unit="mmol")
    raw = core.encode(request)
    assert b'"amount":7,' in raw
    with pytest.raises(ValueError):
        execute("bridge-run", raw.replace(b'"amount":7,', b'"amount":7.00000000000000001,'))
    for key, value in [
        ("initial", {"acetic_acid": 1}),
        ("initial", {"acid": 1, "water": 1}),
        ("stock", dict(request["stock"], identity="smiles:[13CH3][C@H](O)C(=O)O")),
        ("stock", dict(request["stock"], phase="solid")),
        ("world", dict(request["world"], model="unspecified")),
        ("operation", "execute"),
    ]:
        with pytest.raises(ValueError):
            bridge.run(dict(request, **{key: value}))
