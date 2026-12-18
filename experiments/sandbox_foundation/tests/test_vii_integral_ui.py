"""The step amount inspector uses the native record and the Python authority."""

import copy
import subprocess
import sys
from http.client import HTTPConnection
from threading import Thread

import pytest

from experiments.vitriol import core, field, instrument, integrals
from experiments.vitriol.server import LabServer, execute


@pytest.fixture(scope="module")
def pair():
    s = field.example()
    s.update(
        nx=2,
        ny=1,
        scheme="monolithic",
        reactive_cells=[1],
        initial_mol={"A": [0.0, 0.01], "B": [0.002, 0.0], "S": [0.001, 0.0]},
        walls=[],
        valves=[[0, 1]],
        inlet_mol_s=[0.0001, 0.0],
        outlet_L_s=[0.0, 0.03],
        stages=[{"steps": 1, "open": []}, {"steps": 2, "open": [[0, 1]]}],
    )
    return field.run(s)


def test_interval_cli_matches_python_and_rejects_wrong_pin(pair):
    args = [
        sys.executable,
        "-m",
        "experiments.vitriol",
        "field-integrals",
        "-",
        "--pin",
    ]
    pin = pair["verification"]["record_sha256"]
    raw = core.encode(pair)
    expected = integrals.certificate(pair["spec"], pair, expected_sha256=pin)
    assert expected["status"] == "ENCLOSED"
    ok = subprocess.run([*args, pin], input=raw, capture_output=True, check=True)
    assert ok.stdout == core.encode(expected) + b"\n"
    bad = subprocess.run([*args, "f" * 64], input=raw, capture_output=True, check=False)
    assert bad.returncode == 2 and not bad.stdout and b"pin mismatch" in bad.stderr


def test_worker_replays_instead_of_trusting_imported_hashes(pair):
    altered = copy.deepcopy(pair)
    altered["result"]["frames"][-1]["amounts_mol"]["A"][0] += 1e-6
    del altered["verification"]["record_sha256"]
    altered["verification"]["record_sha256"] = core._sha(core.encode(altered))
    with pytest.raises(ValueError, match="replay mismatch"):
        execute("field-integrals", core.encode(altered))
    with pytest.raises(ValueError, match="unsupported"):
        execute(
            "field-integrals",
            core.encode(
                {"spec": instrument.aqueous_example(), "result": {}, "verification": {}}
            ),
        )


def test_interval_endpoint_requires_local_application_header(pair):
    raw = core.encode(pair)
    with LabServer(0) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            for extra, status in [
                ({}, 403),
                ({"X-Vitriol": "1", "Origin": "https://external.invalid"}, 403),
                ({"X-Vitriol": "1"}, 200),
            ]:
                conn = HTTPConnection(*server.server_address, timeout=75)
                try:
                    conn.request(
                        "POST",
                        "/api/field-integrals",
                        raw,
                        {"Content-Type": "application/json", **extra},
                    )
                    response = conn.getresponse()
                    output = response.read()
                    assert response.status == status
                    if status == 200:
                        assert output == core.encode(
                            integrals.certificate(pair["spec"], pair)
                        )
                finally:
                    conn.close()
        finally:
            server.shutdown()
            thread.join()
