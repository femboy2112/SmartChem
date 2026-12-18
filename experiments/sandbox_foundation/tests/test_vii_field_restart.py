"""Specification-first whole-stage restart tests over the public tracer contract."""

from __future__ import annotations

import subprocess
import sys
from copy import deepcopy
from hashlib import sha256

import pytest

from experiments.vitriol import core, field
from experiments.vitriol import field_restart as restart


def scene(scheme="strang"):
    return {
        "schema": "vitriol-field/1",
        "model": "tracer",
        "nx": 2,
        "ny": 1,
        "cell_volume_L": 0.75,
        "temperature_K": 298.15,
        "dt_s": 0.1,
        "scheme": scheme,
        "initial_mol": {"A": [0.003, 0.0], "B": [0.0, 0.002], "S": [0.0031, 0.0]},
        "conductance_L_s": {"A": 0.08, "B": 0.05},
        "reactive_cells": [1],
        "forward_s": 0.1,
        "reverse_s": 0.07,
        "dissolution_s": 0.04,
        "walls": [],
        "valves": [[0, 1]],
        "inlet_mol_s": [0.0001, 0],
        "outlet_L_s": [0, 0.03],
        "stages": [
            {"steps": 2, "open": []},
            {"steps": 3, "open": [[0, 1]]},
            {"steps": 1, "open": []},
        ],
    }


def test_first_cut_and_native_canonical_equivalence():
    spec = scene()
    partial = restart.advance(spec)
    assert partial.status == "PAUSED" and partial.completed == 1
    assert partial.record is None
    done = restart.advance(
        spec, checkpoint=partial.checkpoint, expected_sha256=partial.sha256, stages=2
    )
    assert done.status == "COMPLETE" and done.completed == 3
    assert core.encode(done.record) == core.encode(field.run(spec))


@pytest.mark.parametrize("scheme", ["lie", "strang", "monolithic"])
def test_exact_suffix_only_execution_including_switch_observations(monkeypatch, scheme):
    spec = scene(scheme)
    direct = field.run(spec)
    calls, references = [], []
    integrate = field.grid.CoupledWorld.integrate
    reference = field._reference_stage

    def count_solve(*args, **kwargs):
        calls.append(kwargs["n_steps"])
        return integrate(*args, **kwargs)

    def count_reference(s, grid, segment, start, frames):
        references.append(segment.name)
        return reference(s, grid, segment, start, frames)

    monkeypatch.setattr(field.grid.CoupledWorld, "integrate", count_solve)
    monkeypatch.setattr(field, "_reference_stage", count_reference)
    progress = restart.advance(spec, stages=2)
    assert progress.status == "PAUSED" and progress.completed == 2
    assert calls == [2, 3] and not references
    assert sha256(progress.checkpoint).hexdigest() == progress.sha256
    final = restart.advance(
        spec, checkpoint=progress.checkpoint, expected_sha256=progress.sha256
    )
    assert calls == [2, 3, 1]  # Only the final stage was integrated on restart.
    assert references == ["stage0", "stage1", "stage2"]
    assert final.checkpoint is None and final.sha256 is None
    assert core.encode(final.record) == core.encode(direct)
    frames = final.record["result"]["frames"]
    assert frames[2]["step"] == frames[3]["step"] == 2
    assert frames[2]["side"] == "END" and frames[3]["side"] == "START"
    assert frames[2]["amounts_mol"] == frames[3]["amounts_mol"]
    assert frames[2]["faces"] != frames[3]["faces"]


def test_four_switches_on_larger_grid_with_held_out_cut():
    spec = field.example()
    spec["stages"] += [{"steps": 2, "open": []}, {"steps": 1, "open": [[5, 6]]}]
    spec["stages"][0]["steps"] = 1
    spec["stages"][1]["steps"] = 1
    p = restart.advance(spec)
    mid = restart.advance(
        spec, checkpoint=p.checkpoint, expected_sha256=p.sha256, stages=2
    )
    assert mid.completed == 3 and mid.record is None
    cur = core.decode(mid.checkpoint)
    assert core.decode(p.checkpoint)["prefix"] == cur["prefix"][:1]
    final = restart.advance(spec, checkpoint=mid.checkpoint, expected_sha256=mid.sha256)
    assert field.replay(final.record) == final.record


def test_cooperative_cancellation_and_final_stage_handoff(monkeypatch):
    s = scene()
    calls = []
    original = field.grid.run_reactive_grid

    def observe(spec, initial, segments, **kw):
        calls.extend(seg.name for seg in segments)
        return original(spec, initial, segments, **kw)

    monkeypatch.setattr(field.grid, "run_reactive_grid", observe)
    early = restart.advance(s, cancelled=lambda: True)
    assert early.status == "CANCELLED" and not calls
    assert early.completed == 0 and early.record is None and early.checkpoint is None
    paused = restart.advance(s, stages=4, cancelled=lambda: len(calls) == 1)
    assert paused.status == "CANCELLED" and calls == ["stage0"]
    same = restart.advance(
        s,
        checkpoint=paused.checkpoint,
        expected_sha256=paused.sha256,
        cancelled=lambda: True,
    )
    assert paused == same
    last = restart.advance(
        s,
        checkpoint=same.checkpoint,
        expected_sha256=same.sha256,
        stages=4,
        cancelled=lambda: len(calls) == 3,
    )
    assert last.status == "CANCELLED" and last.completed == 3 and last.record is None
    done = restart.advance(s, checkpoint=last.checkpoint, expected_sha256=last.sha256)
    assert done.status == "COMPLETE"
    assert calls == ["stage0", "stage1", "stage2"]
    assert core.encode(done.record) == core.encode(field.run(s))


@pytest.fixture(scope="module")
def cut():
    return restart.advance(scene(), stages=2)


def test_strict_boundaries_and_request_pins(cut):
    s = scene()
    for value in (0, True, 1.0, 5, -1):
        with pytest.raises(ValueError):
            restart.advance(s, stages=value)
    with pytest.raises(ValueError):
        restart.advance(s, checkpoint=cut.checkpoint)
    with pytest.raises(ValueError):
        restart.advance(s, expected_sha256=cut.sha256)
    for invalid in (cut.checkpoint[:-1], b"X" * (core.LIMIT + 1), b"{}"):
        with pytest.raises(ValueError):
            restart.advance(s, checkpoint=invalid, expected_sha256=cut.sha256)
    altered = deepcopy(s)
    altered["stages"][-1]["open"] = [[0, 1]]
    with pytest.raises(ValueError):
        restart.advance(altered, checkpoint=cut.checkpoint, expected_sha256=cut.sha256)
    with pytest.raises(ValueError):
        restart.verify(altered, cut.checkpoint)
    with pytest.raises(ValueError):
        restart.advance({**s, "model": "acetate-ideal"})
    with pytest.raises(ValueError):
        restart.dispatch(b'{"spec":{},"stages":1,"stages":1,"checkpoint":null}')
    with pytest.raises(ValueError):
        restart.dispatch(
            core.encode({"spec": s, "stages": 1, "checkpoint": None}).replace(
                b"298.15", b"298.15000000000000001"
            )
        )


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("context", "source_sha256"), "a" * 64),
        (("context", "runtime", "numpy"), "other"),
        (("model_sha256",), "c" * 64),
        (("prefix", 1, "start"), "d" * 64),
        (("prefix", 1, "previous"), "e" * 64),
        (("tail",), "f" * 64),
        (("prefix", 0, "ledger", "material", "X", 1), (1.0).hex()),
        (("prefix", 1, "ledger", "residual", "X"), (1.0).hex()),
        (("prefix", 1, "frames", 0, 0), "nan"),
        (("prefix", 1, "frames", 0, 0), (0.0).hex()),
        (("spec", "stages", 2, "steps"), 2),
    ],
)
def test_changed_declarations_ledgers_and_history(cut, path, value):
    obj = core.decode(cut.checkpoint)
    target = obj
    for name in path[:-1]:
        target = target[name]
    target[path[-1]] = value
    raw = core.encode(obj)
    # Try the stale protected pin, then a recomputed but internally inconsistent one.
    for pin in (cut.sha256, sha256(raw).hexdigest()):
        with pytest.raises(ValueError):
            restart.advance(scene(), checkpoint=raw, expected_sha256=pin)


def test_untrusted_rechained_intermediate_needs_independent_replay(cut):
    cursor = core.decode(cut.checkpoint)
    # This is a nonterminal frame, with all endpoints, material balances
    # and switch digests intact. Re-hash the complete chain from public data.
    cursor["prefix"][-1]["frames"][0][0] = (0.01).hex()
    cursor["tail"] = sha256(core.encode(cursor["prefix"][-1])).hexdigest()
    changed = core.encode(cursor)
    with pytest.raises(ValueError, match="external"):
        restart.advance(scene(), checkpoint=changed, expected_sha256=cut.sha256)
    with pytest.raises(ValueError, match="prefix integration"):
        restart.verify(scene(), changed)
    assert restart.verify(scene(), cut.checkpoint) == cut.sha256


def test_source_drift_and_false_progress(monkeypatch, cut):
    for delta in (
        {"completed": 1},
        {"status": "COMPLETE"},
        {"total": 4},
        {"record": {}},
    ):
        with pytest.raises(ValueError):
            restart.read_progress(
                core.encode({**cut.report(), **delta}), expected_sha256=cut.sha256
            )
    monkeypatch.setattr(restart, "_IMPORTED", "0" * 64)
    with pytest.raises(ValueError, match="source"):
        restart.advance(scene(), checkpoint=cut.checkpoint, expected_sha256=cut.sha256)


def test_cli_checkpoint_and_replay_in_fresh_interpreters(tmp_path):
    s = scene()
    spec_file = tmp_path / "request.json"
    progress_file = tmp_path / "partial.json"
    spec_file.write_bytes(core.encode(s))
    command = [sys.executable, "-m", "experiments.vitriol.field_restart"]

    def cli(action, *args):
        return subprocess.run(
            [*command, action, str(spec_file), *map(str, args)],
            check=True,
            capture_output=True,
            timeout=90,
        ).stdout

    started = cli("start")
    progress_file.write_bytes(started)
    envelope = restart.dispatch(
        core.encode({"spec": s, "stages": 1, "checkpoint": None})
    )
    assert started == core.encode(envelope) + b"\n"
    pin = envelope["sha256"]
    checked = core.decode(cli("verify", progress_file))
    assert checked["status"] == "PREFIX_VERIFIED" and checked["sha256"] == pin
    with pytest.raises(subprocess.CalledProcessError) as ex:
        cli("resume", progress_file, "--pin", "0" * 64)
    assert ex.value.returncode == 2 and not ex.value.stdout
    complete = core.decode(cli("resume", progress_file, "--pin", pin, "--stages", 2))
    assert complete["status"] == "COMPLETE" and complete["completed"] == 3
    assert core.encode(complete["record"]) == core.encode(field.run(s))


def test_cancel_during_rendering_prevents_publication(monkeypatch):
    ready = []
    original = field._result

    def rendered(*args):
        result = original(*args)
        ready.append(True)
        return result

    monkeypatch.setattr(field, "_result", rendered)
    s = scene()
    result = restart.advance(s, stages=3, cancelled=lambda: bool(ready))
    assert result.status == "CANCELLED" and result.completed == 3
    assert result.record is None and result.checkpoint
    recovered = restart.advance(
        s, checkpoint=result.checkpoint, expected_sha256=result.sha256
    )
    assert core.encode(recovered.record) == core.encode(field.run(s))


def test_wrong_prefix_cannot_become_a_trusted_checkpoint(monkeypatch):
    original = field.grid.run_reactive_grid

    def wrong(spec, initial, *args, **kwargs):
        changed = deepcopy(initial)
        changed[0, 0]["A"] += 0.001
        return original(spec, changed, *args, **kwargs)

    monkeypatch.setattr(field.grid, "run_reactive_grid", wrong)
    with pytest.raises(ValueError, match="trajectory"):
        restart.advance(scene())
