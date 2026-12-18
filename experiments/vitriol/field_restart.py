"""Stage-boundary restart for the closed tracer field.

Trust a checkpoint only with a separately retained SHA-256 from a previous
successful advance. For outside data, verify() re-integrates the prefix.
Only a COMPLETE progress object contains a native field record.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import platform
import sys
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from types import MappingProxyType

from . import core, field

grid = field.grid
SCHEMA = "vitriol-field-progress/1"
CHECKPOINT = "vitriol-field-checkpoint/1"
_RTOL, _ATOL = 1e-10, 1e-14
# _finish reproduces field.run's receipt labels. Refuse a changed producer
# until the two serializers have been compared again.
_FIELD = "f094c50f1e0a10d4604146c13d7617c598f3b93c205399dc5a233416b82f804c"
_IMPORTED = core._sha(Path(__file__).read_bytes())


@dataclass(frozen=True)
class Progress:
    status: str
    completed: int
    total: int
    checkpoint: bytes | None
    sha256: str | None
    record: dict | None

    def report(self):
        return {
            "schema": SCHEMA,
            "status": self.status,
            "completed": self.completed,
            "total": self.total,
            "sha256": self.sha256,
            "checkpoint": None
            if self.checkpoint is None
            else core.decode(self.checkpoint),
            "record": self.record,
        }


def _runtime():
    return {
        "python": platform.python_version(),
        "numpy": field.np.__version__,
        "scipy": field.scipy.__version__,
        "smartchem": field.smartchem.__version__,
    }


def _context(s):
    if (
        core._sha(Path(__file__).read_bytes()) != _IMPORTED
        or core._sha(Path(field.__file__).read_bytes()) != _FIELD
        or field._source_pin() != field._IMPORTED_SOURCE
    ):
        raise ValueError(
            "field or restart source changed, restart from a trusted checkout"
        )
    return {
        "schema": CHECKPOINT,
        "spec_sha256": core._sha(core.encode(s)),
        "source_sha256": field._IMPORTED_SOURCE,
        "restart_sha256": _IMPORTED,
        "runtime": _runtime(),
        "platform": [platform.system(), platform.machine(), sys.byteorder],
        "threads": {
            k: os.environ.get(k, "")
            for k in (
                "OPENBLAS_NUM_THREADS",
                "OMP_NUM_THREADS",
                "MKL_NUM_THREADS",
                "BLIS_NUM_THREADS",
            )
        },
        "rtol": _RTOL.hex(),
        "atol": _ATOL.hex(),
    }


def _hex(x):
    if not math.isfinite(x):
        raise ValueError("checkpoint requires finite values")
    return float(x).hex()


def _float(token):
    if type(token) is not str or len(token) > 32:
        raise ValueError("expected a bounded hexadecimal binary64 number")
    try:
        x = float.fromhex(token)
    except OverflowError as exc:
        raise ValueError("checkpoint number out of range") from exc
    if _hex(x) != token:
        raise ValueError("noncanonical checkpoint number")
    return x


def _ledger(led):
    return {
        "material": {k: [_hex(a), _hex(b)] for k, (a, b) in led.material.items()},
        "tolerance": {k: _hex(x) for k, x in led.component_tolerance.items()},
        "residual": {k: _hex(x) for k, x in led.component_max_residual.items()},
        "resolution": dict(led.component_resolution),
        "positivity": led.positivity_verdict,
        "minima": {k: _hex(x) for k, x in led.negative_minima.items()},
        "execution": led.execution_identity_basis,
        "tier": led.structural_tier,
    }


def _restore_ledger(row, seg, steps):
    core._fields(
        row, "material tolerance residual resolution positivity minima execution tier"
    )
    for name in ("material", "tolerance", "residual", "resolution"):
        core._fields(row[name], "X charge")
    if (
        type(row["minima"]) is not dict
        or row["execution"] != "AUDITED_BUILTIN"
        or any(type(v) is not str for v in row["resolution"].values())
    ):
        raise ValueError("invalid checkpoint ledger")
    material = {
        k: tuple(map(_float, field._array(v, 2, "component")))
        for k, v in row["material"].items()
    }
    tol = {k: _float(v) for k, v in row["tolerance"].items()}
    res = {k: _float(v) for k, v in row["residual"].items()}
    if any(not 0 <= res[k] <= tol[k] for k in tol):
        raise ValueError("checkpoint residual exceeds component tolerance")
    minima = {k: _float(v) for k, v in row["minima"].items()}
    if any(
        k.partition("/")[2] not in field.SPECIES or v > 0 for k, v in minima.items()
    ):
        raise ValueError("incorrect negative minima")
    return grid.SegmentLedger(
        seg.name,
        steps,
        MappingProxyType(material),
        MappingProxyType(tol),
        MappingProxyType(res),
        MappingProxyType(row["resolution"]),
        row["positivity"],
        MappingProxyType(minima),
        row["execution"],
        row["tier"],
    )


def _pack(s, context, trajectory):
    """The first state and all nonnumeric frame metadata derive from the request."""
    rows, offset = [], 1
    previous = core._sha(core.encode(context))
    for led, start in zip(
        trajectory.ledgers, trajectory.segment_start_digests, strict=True
    ):
        samples = trajectory.frames[offset : offset + led.n_steps]
        row = {
            "previous": previous,
            "start": start,
            "ledger": _ledger(led),
            "frames": [
                [
                    _hex(f.amounts[c][n])
                    for c in trajectory.spec.cells()
                    for n in field.SPECIES
                ]
                for f in samples
            ],
        }
        previous = core._sha(core.encode(row))
        rows.append(row)
        offset += led.n_steps
    return core.encode(
        {
            "spec": s,
            "context": context,
            "prefix": rows,
            "tail": previous,
            "model_sha256": grid.model_identity(trajectory),
        }
    )


def _restore(s, compiled, context, raw, pin):
    if type(raw) is not bytes or not raw or len(raw) > core.LIMIT:
        raise ValueError("expected bounded checkpoint bytes")
    if type(pin) is not str or core._sha(raw) != pin:
        raise ValueError("checkpoint needs the matching external SHA-256")
    obj = core.decode(raw)
    core._fields(obj, "spec context prefix tail model_sha256")
    if core.encode(obj["spec"]) != core.encode(s) or core.encode(
        obj["context"]
    ) != core.encode(context):
        raise ValueError("checkpoint belongs to another request, source or runtime")
    rows = obj["prefix"]
    spec, initial, segments = compiled
    if type(rows) is not list or not 1 <= len(rows) <= len(segments):
        raise ValueError("expected one row per completed stage")
    dt = float(s["dt_s"])
    first = grid._initial_state(spec, initial)
    frames = [grid._make_frame(spec, 0, 0, dt, segments[0], first)]
    ledgers, starts = [], []
    cells = spec.cells()
    for i, row in enumerate(rows):
        core._fields(row, "previous start ledger frames")
        seg, steps = segments[i], s["stages"][i]["steps"]
        starts.append(row["start"])
        ledgers.append(_restore_ledger(row["ledger"], seg, steps))
        for values in field._array(row["frames"], steps, "stage samples"):
            nums = iter(
                field._array(values, len(cells) * len(spec.species), "state vector")
            )
            state = {
                grid.cell_name(c): {sp: _float(next(nums)) for sp in spec.species}
                for c in cells
            }
            step = len(frames)
            frames.append(grid._make_frame(spec, step, step, dt, seg, state))
    run = grid.ReactiveRun(
        spec,
        s["scheme"],
        dt,
        _RTOL,
        _ATOL,
        segments[: len(rows)],
        tuple(frames),
        tuple(ledgers),
        frames[-1].amounts,
        len(frames) - 1,
        grid._state_digest(spec, first),
        tuple(starts),
    )
    grid._verify_start(spec, run, dt)
    if _pack(s, context, run) != raw:
        raise ValueError("checkpoint prefix, chain or model identity mismatch")
    return run


def _integrate(s, compiled, previous, stop):
    spec, initial, segments = compiled
    start = len(previous.segments) if previous is not None else 0
    run = grid.run_reactive_grid(
        spec,
        initial if previous is None else None,
        segments[start:stop],
        start=previous,
        scheme=s["scheme"],
        dt=s["dt_s"],
        rtol=_RTOL,
        atol=_ATOL,
    )
    if (
        type(run) is not grid.ReactiveRun
        or run.spec != spec
        or run.segments != segments[:stop]
        or run.scheme != s["scheme"]
        or (run.dt, run.rtol, run.atol) != (s["dt_s"], _RTOL, _ATOL)
        or run.initial_digest
        != grid._state_digest(spec, grid._initial_state(spec, initial))
    ):
        raise ValueError(
            "returned trajectory does not match the requested stage prefix"
        )
    grid._verify_start(spec, run, run.dt)
    return run


def verify(spec, checkpoint: bytes) -> str:
    """Re-integrate an untrusted prefix and return its SHA only on exact agreement."""
    s = field.admit(spec)
    compiled = field._compile(s)
    context = _context(s)
    if type(checkpoint) is not bytes or len(checkpoint) > core.LIMIT:
        raise ValueError("expected bounded checkpoint bytes")
    pin = core._sha(checkpoint)
    prefix = _restore(s, compiled, context, checkpoint, pin)
    actual = _integrate(s, compiled, None, len(prefix.segments))
    if _context(s) != context or _pack(s, context, actual) != checkpoint:
        raise ValueError("checkpoint does not reproduce under prefix integration")
    return pin


def _finish(s, trajectory):
    """Project once after every stage is present, with the pinned field labels."""
    source = field._IMPORTED_SOURCE
    result = field._result(s, trajectory)
    verification = {
        "schema": "vitriol-field-receipt/1",
        "spec_sha256": core._sha(core.encode(s)),
        "source_sha256": source,
        "runtime": _runtime(),
        "model_sha256": grid.model_identity(trajectory),
        "kernel": grid.run_numerics(trajectory),
        "disposition": "MODELED",
        "parameters": "SYNTHETIC",
        "uncertainty": "UNKNOWN",
        "empirical": "UNVERIFIED",
        "observation": "all macro steps and both sides of each switch",
        "material": "one neutral formal unit X per A, B and S",
        "solid": "immobile S with illustrative first-order release to A",
        "conversion": "first-order reversible A to B only in selected cells",
        "boundary": "constant inlet and first-order outlet of A, otherwise sealed",
        "concentration": "well-mixed cell aqueous mol/L, ideal solution",
        "splitting": "Frobenius commutator norm of affine generators in mol and s",
        "flux": "instantaneous, positive tail to head, mol/s",
        "reference_integrals": (
            "Unsplit affine reference per stage, signed mol. Positive face transfer "
            "points tail to head. Boundary terms are positive into the cell."
        ),
        "state_error_method": (
            "Sampled max absolute difference to a matrix exponential with the "
            "independently assembled XXV generator. Estimate only. Spatial "
            "truncation and error between observations are unbounded."
        ),
    }
    record = {"spec": s, "result": result, "verification": verification}
    verification["record_sha256"] = core._sha(core.encode(record))
    return field._snapshot(record)


def advance(
    spec, *, checkpoint=None, expected_sha256=None, stages=1, cancelled=None
) -> Progress:
    """Run at most 'stages' new segments, polling cancellation at safe boundaries."""
    field._integer(stages, 1, 4, "stage budget")
    if cancelled is not None and not callable(cancelled):
        raise ValueError("expected a cancellation callback")
    if (checkpoint is None) != (expected_sha256 is None):
        raise ValueError(
            "checkpoint and trusted external SHA-256 must be supplied together"
        )
    s = field.admit(spec)
    compiled = field._compile(s)
    context = _context(s)
    run = (
        None
        if checkpoint is None
        else _restore(s, compiled, context, checkpoint, expected_sha256)
    )
    completed = 0 if run is None else len(run.segments)
    total = len(s["stages"])
    stop = min(completed + stages, total)
    while True:
        if cancelled is not None and cancelled():
            status = "CANCELLED"
            break
        if completed == stop:
            status = "COMPLETE" if completed == total else "PAUSED"
            break
        run = _integrate(s, compiled, run, completed + 1)
        completed += 1
    record = _finish(s, run) if status == "COMPLETE" else None
    if record is not None and cancelled is not None and cancelled():
        # Cancellation may have arrived during reference integration or rendering.
        status, record = "CANCELLED", None
    raw = _pack(s, context, run) if run is not None and record is None else None
    if _context(s) != context:
        raise ValueError("source or runtime changed during execution")
    result = Progress(
        status, completed, total, raw, core._sha(raw) if raw else None, record
    )
    if len(core.encode(result.report())) >= core.LIMIT:
        raise ValueError("progress exceeds one MiB")
    return result


def _decode(raw):
    """Refuse duplicate keys and excess precision before any unit conversion."""

    def number(token):
        if len(token) > 128:
            raise ValueError("numeric token too long")
        value = core._finite(token)
        try:
            if Decimal(token) != Decimal(str(value)):
                raise ValueError("excess decimal precision")
        except InvalidOperation as exc:
            raise ValueError("invalid decimal value") from exc
        return value

    def integer(token):
        if len(token) > 21:
            raise ValueError("integer token too long")
        return int(token)

    if type(raw) is not bytes or len(raw) > core.LIMIT:
        raise ValueError("expected at most one MiB of JSON")
    try:
        obj = json.loads(
            raw.decode("utf-8"),
            parse_int=integer,
            parse_float=number,
            parse_constant=core._finite,
            object_pairs_hook=core._unique,
        )
        if type(obj) is not dict or len(core.encode(obj)) > core.LIMIT:
            raise ValueError("expected a bounded JSON object")
        return obj
    except RecursionError as exc:
        raise ValueError("excessive JSON nesting") from exc


def dispatch(raw: bytes, *, expected_sha256=None):
    """One exact JSON operation. Do not obtain expected_sha256 from the input."""
    request = _decode(raw)
    core._fields(request, "spec stages checkpoint")
    data = request["checkpoint"]
    return advance(
        request["spec"],
        stages=request["stages"],
        expected_sha256=expected_sha256,
        checkpoint=None if data is None else core.encode(data),
    ).report()


def read_progress(raw: bytes, *, expected_sha256=None) -> dict:
    """Parse a resumable envelope. Without a trusted pin, use verify() before reuse."""
    obj = _decode(raw)
    core._fields(obj, "schema status completed total checkpoint sha256 record")
    cursor = obj["checkpoint"]
    core._fields(cursor, "spec context prefix tail model_sha256")
    total = field._integer(obj["total"], 1, 4, "total")
    completed = field._integer(obj["completed"], 1, total, "completed")
    if (
        obj["schema"] != SCHEMA
        or obj["status"] not in ("PAUSED", "CANCELLED")
        or (obj["status"] == "PAUSED" and completed >= total)
        or obj["record"] is not None
        or type(cursor["prefix"]) is not list
        or len(cursor["prefix"]) != completed
        or len(field.admit(cursor["spec"])["stages"]) != total
    ):
        raise ValueError("inconsistent stage progress")
    actual = core._sha(core.encode(cursor))
    if actual != obj["sha256"] or (
        expected_sha256 is not None
        and (type(expected_sha256) is not str or actual != expected_sha256)
    ):
        raise ValueError("checkpoint SHA-256 mismatch")
    return obj


def _read(path):
    if path == "-":
        return sys.stdin.buffer.read(core.LIMIT + 1)
    with Path(path).open("rb") as stream:
        return stream.read(core.LIMIT + 1)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("start", "resume", "verify"):
        cmd = commands.add_parser(name, allow_abbrev=False)
        cmd.add_argument("spec", help="native tracer specification or - for stdin")
        if name != "start":
            cmd.add_argument("progress", help="previous progress JSON or - for stdin")
            cmd.add_argument(
                "--pin",
                required=name == "resume",
                help="separately retained checkpoint SHA-256",
            )
        if name != "verify":
            cmd.add_argument(
                "--stages", type=int, default=1, help="new stages to run (1..4)"
            )
    args = parser.parse_args(argv)
    try:
        s = _decode(_read(args.spec))
        if args.action == "start":
            obj = advance(s, stages=args.stages).report()
        else:
            progress = read_progress(_read(args.progress), expected_sha256=args.pin)
            checkpoint = core.encode(progress["checkpoint"])
            if args.action == "verify":
                obj = {
                    "status": "PREFIX_VERIFIED",
                    "completed": progress["completed"],
                    "total": progress["total"],
                    "sha256": verify(s, checkpoint),
                }
            else:
                obj = advance(
                    s,
                    checkpoint=checkpoint,
                    expected_sha256=args.pin,
                    stages=args.stages,
                ).report()
        sys.stdout.buffer.write(core.encode(obj) + b"\n")
    except (ValueError, ArithmeticError, OSError, RuntimeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
