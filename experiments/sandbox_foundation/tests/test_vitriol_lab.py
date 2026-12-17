"""A portable lab record is a replay request. Self-consistency alone grants no authority."""

import copy
import hashlib
import json

import pytest

from experiments.vitriol import core


def small():
    s = core.demos()[0]["spec"]
    s["schedule"][0]["n_steps"] = 2
    return s


@pytest.mark.parametrize(
    "path,bad",
    [
        (("schema",), "vitriol/2"),
        (("schema",), True),
        (("temperature_K",), 299),
        (("world",), "external"),
        (("model",), "auto"),
        (("volumes_L", "gas"), 0),
        (("volumes_L", "A"), True),
        (("volumes_L", "B"), 20),
        (("initial", 0, "amount_mol"), -1),
        (("initial", 1, "phase"), "aqueous"),
        (("initial", 0, "amount_mol"), float("nan")),
        (("initial", 2, "amount_mol"), 0.002),
        (("initial", 0, "species"), "other"),
        (("initial", 1, "compartment"), "A"),
        (("schedule", 0, "n_steps"), 65),
        (("schedule", 0, "n_steps"), 0.5),
        (("schedule", 0, "vented"), 1),
        (("schedule", 0, "transport_mode"), "external"),
        (("schedule", 0, "name"), "<script>"),
        (("schedule", 0, "duration_s"), 0),
        (("schedule", 0, "code"), "unexpected"),
        (("scheme",), "auto"),
        (("evidence",), "trusted"),
    ],
)
def test_reject_before_integration(path, bad):
    s = small()
    target = s
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = bad
    with pytest.raises(ValueError):
        core.compile_spec(s)


@pytest.mark.parametrize(
    "data",
    [
        b'{"x":0,"x":1}',
        b'{"a":NaN}',
        b"1e999",
        b"[]",
        b"null",
        b"\xff",
        b"[" * 1500 + b"]" * 1500,
        b" " * (2**20) + b"{}",
    ],
)
def test_ambiguous_hostile_wire(data):
    with pytest.raises(ValueError):
        core.decode(data)


def test_sealed_only_and_fixed_calcite_basis():
    for key, value in (("vented", True), ("transport_mode", "bulk")):
        s = core.demos()[2]["spec"]
        s["schedule"][0][key] = value
        with pytest.raises(ValueError):
            core.compile_spec(s)
    s = core.demos()[2]["spec"]
    s["model"] = "as_tabulated_molal"
    with pytest.raises(ValueError):
        core.compile_spec(s)


@pytest.fixture(scope="module")
def record():
    return core.run(small())


def test_record_replay_and_pins(record):
    text = core.encode(record)
    pin = record["verification"]["record_sha256"]
    assert core.encode(core.replay(json.loads(text), expected_sha256=pin)) == text
    with pytest.raises(ValueError):
        core.replay(record, expected_sha256="0" * 64)


def test_replay_rejects_redigested_frame_even_if_conserving(record):
    forged = copy.deepcopy(record)
    m = forged["result"]["frames"][-1]["amounts_mol"]
    m["A/HAc"], m["B/HAc"] = m["B/HAc"], m["A/HAc"]
    forged["verification"].pop("record_sha256")
    forged["verification"]["record_sha256"] = hashlib.sha256(
        core.encode(forged)
    ).hexdigest()
    with pytest.raises(ValueError, match="replay"):
        core.replay(forged)


@pytest.mark.parametrize(
    "field", ["source_sha256", "state_error_estimate_mol", "empirical"]
)
def test_claim_tampering(record, field):
    changed = copy.deepcopy(record)
    changed["verification"][field] = "VERIFIED"
    with pytest.raises(ValueError):
        core.replay(changed)


@pytest.mark.parametrize("index", range(3))
def test_domain_demos(index):
    d = core.demos()[index]
    record = core.run(d["spec"])
    v, r = record["verification"], record["result"]
    assert v["state_error_estimate_mol"] >= 0
    assert v["uncertainty"] == "UNKNOWN" and v["empirical"] == "UNVERIFIED"
    assert all(
        x["execution_identity_certified"] and x["positivity_held"]
        for x in r["receipts"]
    )
    assert r["structural_conservation"]["holds"]
    assert len(r["frames"]) == sum(p["n_steps"] + 1 for p in d["spec"]["schedule"])
    for f in r["frames"]:
        for key, n in f["amounts_mol"].items():
            if r["phases"][key] == "aqueous":
                assert (
                    f["concentrations_mol_L"][key]
                    == n / d["spec"]["volumes_L"][key.split("/")[0]]
                )
            else:
                assert key not in f["concentrations_mol_L"]


def test_refuse_unresolved_trace_at_any_observation_cadence():
    s = small()
    s["schedule"][0].update(duration_s=0.5, n_steps=1)
    from dataclasses import replace

    # Reach the kernel independently of the lab's earlier input refusal.
    spec = core.compile_spec(s)
    stock = list(spec.initial)
    stock[1] = replace(stock[1], amount_mol=1e-16)
    with pytest.raises(ValueError, match="positivity"):
        core._integrate(replace(spec, initial=tuple(stock)))


def test_underflow_cannot_erase_material():
    with pytest.raises(ValueError):
        core.decode(b'{"amount_mol":-1e-999}')


def test_reject_refused_phase_even_when_ladder_claims_success(monkeypatch):
    from dataclasses import replace

    compiled = core.compile_spec(small())
    real = core.sim.run(compiled)
    phase = replace(real.receipts[0], admitted_tier="REFUSED")
    changed = replace(real, receipts=(phase,))
    monkeypatch.setattr(core.sim, "run", lambda _: changed)
    with pytest.raises(ValueError):
        core.run(small())


@pytest.mark.parametrize("samples", [1, None])
def test_larger_ordinary_dip_does_not_hide_trace_loss(samples):
    from experiments.sandbox_foundation.general_coupled import (
        Compartment,
        CoupledWorld,
        ExternalBoundary,
    )
    from experiments.sandbox_foundation.general_kernel import ChemicalSystem, Species

    a, b = (Species.of(name, {"C": 1}) for name in ("A", "B"))
    w = CoupledWorld(
        [Compartment("c", ChemicalSystem([a, b], [], volume_L=1.0))],
        boundaries=[
            ExternalBoundary("one", "c", a, "feed", rate=-1.000000000001),
            ExternalBoundary("two", "c", b, "feed", rate=-1e-14),
        ],
    )
    rc = w.integrate(
        {"c": {a: 1.0, b: 1e-16}}, duration=1.0, n_steps=4, n_samples=samples
    ).receipt
    assert rc.negative_minima["c/A"] < rc.negative_minima["c/B"] < 0
    assert rc.positivity_held and rc.positivity_resolution_limited


def test_vented_solvent_change_does_not_count_gas_twice():
    s = small()
    s["schedule"][0]["vented"] = True
    phase = core.run(s)["result"]["receipts"][0]
    flux = phase["external_flux"]
    raw = phase["raw_material_change"]
    assert flux["O"] < -1e-6
    assert flux["O"] == pytest.approx(2 * flux["C"], abs=1e-15)
    assert phase["reservoir_exchange"]["O"] == raw["O"]  # inclusive legacy field
    water = phase["implicit_water"]["inferred_after_start_mol"]
    assert set(water) == {"H", "O"}
    assert water["O"] + flux["O"] == pytest.approx(raw["O"], abs=1e-15)
    assert water["H"] == pytest.approx(2 * water["O"], abs=1e-12)


def test_solvent_projection_precedes_first_frame_only_once():
    s = small()
    for entry in s["initial"]:
        entry["amount_mol"] = 0.0
    s["schedule"].append(dict(s["schedule"][0], name="Second"))
    result = core.run(s)["result"]
    first, second = result["receipts"]
    projection = first["implicit_water"]["start_projection_mol"]
    amounts = result["frames"][0]["amounts_mol"]
    oxygen = amounts["A/OH-"] + amounts["B/OH-"]
    assert oxygen > 1e-8
    assert projection == pytest.approx({"H": 2 * oxygen, "O": oxygen}, abs=1e-15)
    assert abs(second["implicit_water"]["start_projection_mol"]["H"]) < 1e-15
    assert first["raw_material_change"]["H"] == pytest.approx(0, abs=1e-15)


def test_explicit_water_has_no_inferred_exchange():
    s = core.demos()[2]["spec"]
    s["schedule"][0]["n_steps"] = 2
    assert core.run(s)["result"]["receipts"][0]["implicit_water"] is None


@pytest.mark.parametrize("value", [5e-324, 1.5e-323, 1e-16, 2e-14])
def test_input_trace_cannot_disappear_under_bulk_carbon(value):
    s = small()
    s["volumes_L"]["A"] = 2
    s["initial"][0]["amount_mol"] = value
    s["schedule"][0].update(n_steps=1, duration_s=0.1, transport_mode="closed")
    with pytest.raises(ValueError, match="resolution"):
        core.compile_spec(s)


def test_zero_and_above_input_floor_are_distinct():
    s = small()
    for amount in [0, 2.1e-14]:
        s["initial"][0]["amount_mol"] = amount
        assert core.compile_spec(s).initial[0].amount_mol == amount


def test_require_clean_restart_before_sourcing_a_modified_notebook(monkeypatch):
    # VITRIOL #194. A file can be stable for the duration of execution
    # and still be different from the code loaded by this process.
    from pathlib import Path

    original = Path.read_bytes
    source = Path(core.__file__)

    def change_on_disk(path):
        raw = original(path)
        return raw + b"# drift" if path == source else raw

    monkeypatch.setattr(Path, "read_bytes", change_on_disk)
    with pytest.raises(ValueError, match="source changed after import"):
        core.run(small())
