"""Independent checks of the closed, locally equilibrated spatial instrument."""

import math
from decimal import Decimal as D, localcontext

import pytest

from experiments.vitriol import core, liquid_reference


def pair(model):
    return dict(
        schema="vitriol-field/1",
        model=model,
        nx=2,
        ny=1,
        cell_volume_L=0.5,
        temperature_K=298.15,
        dt_s=0.25,
        scheme="monolithic",
        initial_mol={"A": [0.005, 0], "B": [0, 0.0025], "S": [0, 0]},
        conductance_L_s={"A": 0.125, "B": 0.125},
        reactive_cells=[],
        forward_s=0,
        reverse_s=0,
        dissolution_s=0,
        walls=[],
        valves=[[0, 1]],
        inlet_mol_s=[0, 0],
        outlet_L_s=[0, 0],
        stages=[{"steps": 2, "open": []}, {"steps": 4, "open": [[0, 1]]}],
    )


@pytest.mark.parametrize("model", ["acetate-ideal", "acetate-davies"])
def test_valve_changes_mass_distribution_and_pH(model):
    from experiments.vitriol import instrument

    record = instrument.run(pair(model))
    frames = record["result"]["frames"]
    assert len(frames) == 8
    assert frames[2]["aqueous"] == frames[3]["aqueous"]
    assert frames[2]["aqueous"] != frames[-1]["aqueous"]
    for f in frames:
        decay = math.exp(-0.5 * max(0, f["time_s"] - 0.5))
        for i, sign in enumerate([1, -1]):
            a = 0.0025 * (1 + sign * decay)
            b = 0.00125 * (1 - sign * decay)
            assert abs(f["amounts_mol"]["A"][i] - a) < 1e-11
            assert abs(f["amounts_mol"]["B"][i] - b) < 1e-11
            check_equilibrium(f, i, model)


def check_equilibrium(f, i, model):
    aq = f["aqueous"]
    c = {k: D(str(v[i])) for k, v in aq["species_mol_L"].items()}
    with localcontext() as ctx:
        ctx.prec = 40
        I = (c["H+"] + c["OH-"] + c["Ac-"] + c["HCO3-"] + 4 * c["CO3-2"] + c["Na+"]) / 2
        assert abs(I - D(str(aq["ionic_strength_M"][i]))) <= D("1e-11") + I * D("1e-9")
        assert abs(
            c["H+"] + c["Na+"] - c["OH-"] - c["Ac-"] - c["HCO3-"] - 2 * c["CO3-2"]
        ) <= D("1e-10")
        gamma = (
            D(1)
            if model.endswith("ideal")
            else D(10) ** (-D("0.509") * (I.sqrt() / (1 + I.sqrt()) - D("0.3") * I))
        )
        a, b = (D(str(f["concentrations_mol_L"][x][i])) for x in ("A", "B"))
        expected, pH = liquid_reference._roots(a, b, b, gamma)
        for name, x in expected.items():
            assert abs(c[name] - x) <= D("1e-11") + x * D("1e-9")
        assert abs(D(str(aq["pH_activity"][i])) - pH) < D("1e-8")
        assert abs(D(str(aq["pH_concentration"][i])) + expected["H+"].log10()) < D(
            "1e-8"
        )


def test_cross_schema_and_formal_worker():
    from experiments.vitriol.server import execute
    from experiments import vitriol_provider as vp

    data = vp.encode(vp.example())
    record = execute("formal-run", data)
    assert record == vp.encode(vp.run(vp.example()))
    assert execute("formal-replay", record) == record
    for method, raw in [
        ("field-run", data),
        ("formal-run", core.encode(pair("acetate-ideal"))),
        ("field-replay", record),
        ("formal-replay", data),
        ("field-run", core.encode(core.demos()[0]["spec"])),
        ("run", data),
    ]:
        with pytest.raises(ValueError):
            execute(method, raw)


@pytest.mark.parametrize(
    "edit",
    [
        {"conductance_L_s": {"A": 0, "B": 0.01}},
        {"forward_s": 0.001},
        {"dissolution_s": 1},
        {"reverse_s": 1},
        {"reactive_cells": [1]},
        {"initial_mol": {"A": [0, 0], "B": [0, 0], "S": [0.001, 0]}},
        {"initial_mol": {"A": [0.013, 0], "B": [0, 0], "S": [0, 0]}},
        {"inlet_mol_s": [0, 0.001]},
        {"outlet_L_s": [0.5, 0]},
        {"scheme": "execute"},
        {"model": "acetate"},
        {"model": []},
        {"model": True},
        {"nx": 2.0},
        {"temperature_K": 310},
        {"volume_L": 1},
        {"walls": [[1, 0]]},
        {"stages": [{"steps": 99, "open": []}]},
    ],
)
def test_no_model_smuggling(edit):
    from experiments.vitriol import instrument

    with pytest.raises(ValueError):
        instrument.run({**pair("acetate-ideal"), **edit})


def test_refresh_digest_does_not_hide_mutation():
    from experiments.vitriol import instrument

    record = instrument.run(pair("acetate-davies"))
    pin = record["verification"]["record_sha256"]
    assert instrument.replay(record, expected_sha256=pin) == record
    with pytest.raises(ValueError, match="pin"):
        instrument.replay(record, expected_sha256="0" * 64)
    record["result"]["frames"][2]["aqueous"]["pH_activity"][0] += 1
    del record["verification"]["record_sha256"]
    record["verification"]["record_sha256"] = core._sha(core.encode(record))
    with pytest.raises(ValueError, match="differs"):
        instrument.replay(record)


def test_python_cli_and_legacy_worker():
    import sys
    import subprocess
    from experiments.vitriol import instrument, server

    args = [sys.executable, "-m", "experiments.vitriol"]
    spec = pair("acetate-davies")
    raw = core.encode(spec)
    direct = instrument.run(spec)
    assert server.execute("field-run", raw) == core.encode(direct)
    cli = subprocess.check_output([*args, "run", "-"], input=raw)
    pin = direct["verification"]["record_sha256"]
    assert cli == core.encode(direct) + b"\n"
    assert (
        subprocess.check_output([*args, "field-replay", "-", "--pin", pin], input=cli)
        == cli
    )
    spec = core.demos()[0]["spec"]
    assert core.encode(core.run(spec)) == server.execute("run", core.encode(spec))


@pytest.mark.parametrize("model", ["acetate-ideal", "acetate-davies"])
def test_liquid_reports_its_own_law(model):
    from experiments.vitriol import instrument

    rec = instrument.run(pair(model))
    v = rec["verification"]
    assert v["boundary"] == "sealed"
    assert model in v["concentration"]
    assert "equilibrium" in v["conversion"]
    assert b"first-order" not in core.encode(v)


def test_numerical_receipt_bound_to_raw_tracer():
    from experiments.vitriol import field, field_bound, server

    spec = pair("tracer")
    rec = field.run(spec)
    pin = rec["verification"]["record_sha256"]
    data = core.encode(rec)
    receipt = core.decode(server.execute("field-bound", data, pin=pin))
    assert receipt["status"] == "ENCLOSED"
    assert receipt["record_sha256"] == pin
    assert field_bound.verify_certificate(spec, rec, receipt)
    with pytest.raises(ValueError, match="pin"):
        server.execute("field-bound", data, pin="0" * 64)
    rec["result"]["frames"][0]["amounts_mol"]["A"][0] = 0
    with pytest.raises(ValueError):
        server.execute("field-bound", core.encode(rec))
