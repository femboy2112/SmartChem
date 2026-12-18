"""Challenge the signed per-step transport reconstruction, including cycles."""

import math
from copy import deepcopy
from fractions import Fraction as F

import pytest

from experiments.vitriol import core, field, transfers


def _pair(scheme="strang"):
    s = field.example()
    s.update(
        nx=2, ny=1, scheme=scheme, dt_s=0.25,
        initial_mol={"A": [0.01, 0], "B": [0, 0.005], "S": [0, 0]},
        conductance_L_s={"A": 0.25, "B": 0.125}, walls=[], valves=[[0, 1]],
        reactive_cells=[], forward_s=0, reverse_s=0, dissolution_s=0,
        inlet_mol_s=[0, 0], outlet_L_s=[0, 0],
        stages=[{"steps": 1, "open": []}, {"steps": 2, "open": [[0, 1]]}],
    )
    return s


def _reaction(scheme):
    s = _pair(scheme)
    s.update(reactive_cells=[0], forward_s=0.5, dt_s=1,
             stages=[{"steps": 1, "open": [[0, 1]]}])
    s["conductance_L_s"]["B"] = 0
    s["initial_mol"]["B"] = [0, 0]
    return s


def _rehash(data, key):
    del data[key]
    data[key] = core._sha(core.encode(data))


@pytest.mark.parametrize("scheme", ["lie", "strang", "monolithic"])
def test_two_opposed_species_and_bitwise_observation_identity(scheme):
    s = _pair(scheme)
    record = field.run(s)
    before = core.encode(record)
    result = transfers.history(s, record)
    assert core.encode(record) == before == core.encode(field.run(s))
    assert result["status"] == "RECONSTRUCTED"
    assert result["record_sha256"] == record["verification"]["record_sha256"]
    assert len(result["steps"]) == 3
    closed = result["steps"][0]["faces"][0]
    assert closed["state"] == "VALVE_CLOSED" and not any(closed["transfer_mol"].values())
    for i, step in enumerate(result["steps"][1:]):
        assert step["stage"] == 1 and step["step"] == 2 + i
        face, = step["faces"]
        assert (face["tail"], face["head"], face["state"]) == (0, 1, "VALVE_OPEN")
        for key, amount, k in [("A", 0.01, 0.25), ("B", -0.005, 0.125)]:
            decay = math.exp(-2 * k * 0.25)
            expected = amount * decay**i * (1 - decay) / 2
            for source in ("transfer_mol", "dense_estimate_mol"):
                assert abs(face[source][key] - expected) <= 2e-10
        assert face["transfer_mol"]["S"] == 0
    assert transfers.verify_history(s, record, result)


@pytest.mark.parametrize("scheme,pre", [("lie", 1.0), ("strang", 0.5)])
def test_split_has_its_own_history_not_the_unsplit_integral(scheme, pre):
    s = _reaction(scheme)
    record = field.run(s)
    step, = transfers.history(s, record)["steps"]
    face, = step["faces"]
    initial = 0.01 * math.exp(-0.5 * pre)
    assert abs(step["before_transport_mol"]["A"][0] - initial) < 2e-10
    target = initial * (1 - math.exp(-0.5)) / 2
    assert abs(face["transfer_mol"]["A"] - target) <= 2e-10
    assert abs(face["dense_estimate_mol"]["A"] - target) <= 2e-10
    assert face["transfer_mol"]["B"] == 0
    unsplit = record["result"]["ledgers"][0]["reference_integrals"]
    assert abs(unsplit["faces"][0]["transfer_mol"]["A"] - target) > 1e-7


@pytest.mark.parametrize("scheme", ["lie", "strang"])
def test_external_flux_and_cumulative_channel_state(scheme):
    s = _reaction(scheme)
    s.update(inlet_mol_s=[1e-4, 0], outlet_L_s=[0, 0.125], dt_s=0.1,
             stages=[{"steps": 3, "open": [[0, 1]]}])
    record = field.run(s)
    proof = transfers.history(s, record)
    external = F(0)
    for step in proof["steps"]:
        inlet, outlet = step["ports"]
        assert abs(inlet["transfer_mol"] - 1e-5) < 1e-12
        assert outlet["transfer_mol"] < 0
        for port in (inlet, outlet):
            assert abs(port["dense_estimate_mol"] - port["transfer_mol"]) < 2e-10
            external += F(port["transfer_mol"])
        for name in "ABS":
            transfer = step["faces"][0]["transfer_mol"][name]
            for i, sign in [(0, -1), (1, 1)]:
                before = step["before_transport_mol"][name][i]
                after = step["after_transport_mol"][name][i]
                flux = step["ports"][i]["transfer_mol"] if name == "A" else 0.
                assert abs(F(after) - F(before) - F(flux) - sign * F(transfer)) < F("1e-12")
    assert abs(external - F(record["result"]["ledgers"][0]["external_mol"])) < F("1e-12")


def test_simultaneous_reactions_must_not_be_counted_as_transport():
    s = _reaction("monolithic")
    with pytest.raises(ValueError, match="monolithic"):
        transfers.history(s, field.run(s))


def test_cycle_alteration_preserves_divergence_but_fails_replay():
    s = _pair()
    s.update(ny=2, valves=[], stages=[{"steps": 1, "open": []}],
             initial_mol={"A": [0.01, 0, 0, 0], "B": [0]*4, "S": [0]*4},
             inlet_mol_s=[0]*4, outlet_L_s=[0]*4)
    record = field.run(s)
    proof = transfers.history(s, record)
    faces = proof["steps"][0]["faces"]
    edges = [(f["tail"], f["head"]) for f in faces]
    signs = {(0, 1): 1, (1, 3): 1, (2, 3): -1, (0, 2): -1}
    for name in "ABS":
        assert abs(sum(F(f["transfer_mol"][name]) * signs[e] for e, f in zip(edges, faces))) < F("1e-12")
    changes = [F(0)] * 4
    for (a, b), f in zip(edges, faces):
        assert f["transfer_mol"]["B"] == 0
        q = signs[a, b] * 2**-20
        f["transfer_mol"]["B"] += q
        changes[a] -= F(q)
        changes[b] += F(q)
    assert not any(changes)
    forged = [F(f["transfer_mol"]["B"]) for f in faces]
    assert transfers._cycle(4, edges, forged) == 4 * F(2**-20)
    _rehash(proof, "history_sha256")
    assert not transfers.verify_history(s, record, proof)


def test_exact_gradient_is_oriented_and_imbalance_stays_local():
    raw = (F(3), F(-1), F(5), F(4))
    forward = [(0, 1), (2, 3)]
    reverse = [(1, 0), (2, 3)]
    q, defect = transfers._lift(raw, forward)
    assert q == (2, F(1, 2)) and defect == (1, 1, F(9, 2), F(9, 2))
    assert transfers._lift(raw, reverse) == ((-2, F(1, 2)), defect)
    assert transfers._lift(raw, []) == ((), raw)


def test_forged_or_truncated_history_and_changed_record():
    s = _pair()
    record = field.run(s)
    proof = transfers.history(s, record)
    for mutation in ({"steps": proof["steps"][1:]}, {"source_sha256": "0"*64}):
        assert not transfers.verify_history(s, record, {**proof, **mutation})
    mutant = deepcopy(proof)
    mutant["steps"][0]["stage"] = False
    assert not transfers.verify_history(s, record, mutant)
    with pytest.raises(ValueError):
        transfers.history({**s, "dt_s": 0.2}, record)
    record["result"]["frames"][1]["amounts_mol"]["A"][0] += 1e-14
    del record["verification"]["record_sha256"]
    record["verification"]["record_sha256"] = core._sha(core.encode(record))
    with pytest.raises(ValueError):
        transfers.history(s, record)


def test_nonbinary_clock_multiport_external_rounding():
    s = _reaction("strang")
    s.update(inlet_mol_s=[1e-4, 3e-4], outlet_L_s=[0.125, 0.03125], dt_s=0.1,
             stages=[{"steps": 3, "open": [[0, 1]]}])
    record = field.run(s)
    result = transfers.history(s, record)
    cumulative = [0.] * 4
    for step in result["steps"]:
        assert len(step["ports"]) == 4
        assert step["subflow_duration_s"] == (3 * 0.1) / 3
        for j, port in enumerate(step["ports"]):
            assert cumulative[j].hex() == port["start_mol"].hex()
            cumulative[j] = port["end_mol"]
        for i in range(2):
            external = sum(F(p["transfer_mol"]) for p in step["ports"] if p["cell"] == i)
            deficit = (F(step["before_transport_mol"]["A"][i]) + external
                       - F(step["after_transport_mol"]["A"][i]))
            q = F(step["faces"][0]["transfer_mol"]["A"])
            assert abs(deficit - (q if i == 0 else -q)) <= F(step["max_local_mol"])
    external = 0.
    for value in cumulative:
        external += value
    assert external.hex() == record["result"]["ledgers"][0]["external_mol"].hex()


def test_dense_replay_must_match_native_endpoint_bit_for_bit(monkeypatch):
    spec = _pair()
    record = field.run(spec)
    solve = transfers.solve_ivp

    def changed(*args, **kwargs):
        sol = solve(*args, **kwargs)
        sol.y[0, -1] = math.nextafter(float(sol.y[0, -1]), math.inf)
        return sol

    monkeypatch.setattr(transfers, "solve_ivp", changed)
    with pytest.raises(ValueError, match="changed the native subflow endpoint"):
        transfers.history(spec, record)


def test_sample_mutation_does_not_hide_under_numerical_tolerance(monkeypatch):
    spec = _pair()
    record = field.run(spec)
    step = transfers._Witness._step

    def changed(*args, **kwargs):
        y, acc, derived = step(*args, **kwargs)
        y[0] = math.nextafter(float(y[0]), math.inf)
        return y, acc, derived

    monkeypatch.setattr(transfers._Witness, "_step", changed)
    with pytest.raises(ValueError, match="changed a native sample"):
        transfers.history(spec, record)
