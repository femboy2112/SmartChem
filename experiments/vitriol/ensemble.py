"""Restart a bounded series at whole-experiment boundaries. Use one writer."""

import argparse
import hashlib
import os
import platform
import sys
import tempfile
from pathlib import Path

from . import core, server

MAX_MEMBERS = 16


def example():
    """A mixture of worlds. Repeat or vary any in-domain specification."""
    return {"schema": "vitriol-ensemble/1", "specs": [d["spec"] for d in core.demos()]}


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _plan(obj, limit=None):
    if limit is not None and (type(limit) is not int or not 1 <= limit <= MAX_MEMBERS):
        raise ValueError("expected a work limit from 1 through 16")
    plan = core.decode(core.encode(obj))
    core._fields(plan, "schema specs")
    specs = plan["specs"]
    if (
        plan["schema"] != "vitriol-ensemble/1"
        or type(specs) is not list
        or not 1 <= len(specs) <= MAX_MEMBERS
    ):
        raise ValueError("expected a vitriol-ensemble/1 plan with 1 to 16 members")
    for spec in specs:
        core.compile_spec(spec)
    return plan


def _worker_files():
    here = Path(__file__).parent
    return {
        name: _sha((here / name).read_bytes())
        for name in ("worker.py", "server.py", "ensemble.py")
    }


_IMPORTED_FILES = _worker_files()


def _context(plan):
    if (
        _worker_files() != _IMPORTED_FILES
        or core._source_pin() != core._IMPORTED_SOURCE
    ):
        raise ValueError("source changed after import, restart the Python process")
    return {
        "schema": "vitriol-checkpoint/1",
        "total": len(plan["specs"]),
        "plan_sha256": _sha(core.encode(plan)),
        "source_sha256": core._IMPORTED_SOURCE,
        "worker_sha256": _IMPORTED_FILES.copy(),
        "runtime": {
            "python": platform.python_version(),
            "numpy": core.numpy.__version__,
            "scipy": core.scipy.__version__,
            "smartchem": core.smartchem.__version__,
        },
    }


def _checkpoint(context, hashes):
    state = dict(
        context,
        members=hashes,
        completed=len(hashes),
        complete=len(hashes) == context["total"],
    )
    return dict(state, pin=_sha(core.encode(state)))


def _read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"expected a regular file: {path.name}")
    with path.open("rb") as stream:
        return core.decode(stream.read(core.LIMIT + 1))


def _write(path, raw, *, replace=False):
    # A stopped process may leave a temporary file or one uncommitted
    # record. Neither contributes to the completed prefix.
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
            temp = Path(file.name)
            file.write(raw)
            file.flush()
            os.fsync(file.fileno())
        if replace:
            os.replace(temp, path)
        else:
            try:
                os.link(temp, path)
            except FileExistsError:
                # Recompute an interrupted member in full before using it.
                if core.encode(_read(path)) != raw:
                    raise ValueError(f"conflicting uncommitted member: {path.name}")
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def _member(record, spec, context):
    core._fields(record, "spec result verification")
    if core.encode(record["spec"]) != core.encode(spec):
        raise ValueError("wrong experiment at this position")
    check = record["verification"]
    if (
        type(check) is not dict
        or check.get("source_sha256") != context["source_sha256"]
        or check.get("runtime") != context["runtime"]
    ):
        raise ValueError("member source or runtime mismatch")
    fields = check.copy()
    digest = fields.pop("record_sha256", None)
    if digest != _sha(core.encode(dict(record, verification=fields))):
        raise ValueError("member digest mismatch")
    return core.encode(record)


def _load(plan, directory, pin, *, replay):
    context = _context(plan)
    state = _read(directory / "checkpoint.json")
    members = state.get("members")
    if (
        type(members) is not list
        or len(members) > context["total"]
        or type(pin) is not str
        or pin != state.get("pin")
        or core.encode(state) != core.encode(_checkpoint(context, members))
    ):
        raise ValueError("checkpoint does not match pin, plan, runtime or source")
    for i, digest in enumerate(members, 1):
        record = _read(directory / f"{i:04d}.json")
        raw = _member(record, plan["specs"][i - 1], context)
        if digest != _sha(raw):
            raise ValueError("member differs from the committed prefix")
        if replay and server.execute("replay", raw) != raw:
            raise ValueError("replay output changed")
    return context, state


def _advance(plan, directory, context, state, limit, notify):
    stop = min(context["total"], state["completed"] + (limit or MAX_MEMBERS))
    for i in range(state["completed"], stop):
        spec = plan["specs"][i]
        raw = server.execute("run", core.encode(spec))
        record = _member(core.decode(raw), spec, context)
        if _context(plan) != context:
            raise ValueError("source or runtime changed between members")
        _write(directory / f"{i + 1:04d}.json", record)
        state = _checkpoint(context, [*state["members"], _sha(record)])
        _write(directory / "checkpoint.json", core.encode(state), replace=True)
        if notify:
            notify(state["completed"], state["pin"])
    return state


def start(plan, directory, *, limit=None, notify=None):
    """Create a new directory. Never resume or overwrite an existing run."""
    plan = _plan(plan, limit)
    context = _context(plan)
    state = _checkpoint(context, [])
    directory = Path(directory)
    directory.mkdir(mode=0o700)
    _write(directory / "checkpoint.json", core.encode(state))
    if notify:
        notify(0, state["pin"])
    return _advance(plan, directory, context, state, limit, notify)


def resume(plan, directory, *, pin, limit=None, notify=None):
    """Reuse an externally pinned prefix, running only new whole experiments."""
    plan = _plan(plan, limit)
    directory = Path(directory)
    context, state = _load(plan, directory, pin, replay=False)
    return _advance(plan, directory, context, state, limit, notify)


def verify(plan, directory, *, pin):
    """Re-execute all committed members, including those of a partial series."""
    return _load(_plan(plan), Path(directory), pin, replay=True)[1]


def _report(completed, pin):
    print(f"completed={completed} pin={pin}", file=sys.stderr, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("example")
    for name in ("start", "resume", "verify"):
        sub = commands.add_parser(name)
        sub.add_argument("plan", type=Path)
        sub.add_argument("directory", type=Path)
        if name != "start":
            sub.add_argument("--pin", required=True)
        if name != "verify":
            sub.add_argument("--limit", type=int)
    args = parser.parse_args()
    try:
        if args.command == "example":
            result = example()
        else:
            plan = _read(args.plan)
            directory = args.directory
            if args.command == "verify":
                result = verify(plan, directory, pin=args.pin)
            elif args.command == "start":
                result = start(plan, directory, limit=args.limit, notify=_report)
            else:
                result = resume(
                    plan, directory, pin=args.pin, limit=args.limit, notify=_report
                )
        sys.stdout.buffer.write(core.encode(result) + b"\n")
    except (ValueError, OSError, RuntimeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
