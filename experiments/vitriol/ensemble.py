"""Restart a bounded series at whole-experiment boundaries. Private Linux run directories."""

import argparse
import hashlib
import os
import platform
import sys
from pathlib import Path

from . import core, journal, server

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
        for name in ("worker.py", "server.py", "ensemble.py", "journal.py")
    }


_IMPORTED_FILES = _worker_files()


def _context(plan):
    if (
        _worker_files() != _IMPORTED_FILES
        or core._source_pin() != core._IMPORTED_SOURCE
    ):
        raise ValueError("source changed after import, restart the Python process")
    return {
        "schema": "vitriol-checkpoint/2",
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


def _read(path: os.PathLike):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"expected a regular file: {path.name}")
    with path.open("rb") as stream:
        return core.decode(stream.read(core.LIMIT + 1))


_POINTER = "checkpoint.json"
_STATE_LIMIT = 16 * 1024


def _prefix(n):
    return f"prefix-{n:04d}.json"


def _limits(plan):
    total = len(plan["specs"])
    return {
        _POINTER: _STATE_LIMIT,
        **{_prefix(i): _STATE_LIMIT for i in range(total + 1)},
        **{f"{i:04d}.json": core.LIMIT for i in range(1, total + 1)},
    }


def _check_cancelled(cancelled):
    if cancelled is not None and cancelled():
        raise InterruptedError("computation cancelled")


def _execute(op, raw, cancelled):
    _check_cancelled(cancelled)
    options = {} if cancelled is None else {"cancelled": cancelled}
    result = server.execute(op, raw, **options)
    _check_cancelled(cancelled)
    return result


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


def _read_state(store, context, *, recovery):
    if _POINTER in store.names:
        raw = store.read(_POINTER)
    elif recovery:
        latest = next(
            (
                _prefix(i)
                for i in range(context["total"], -1, -1)
                if _prefix(i) in store.names
            ),
            None,
        )
        if latest is None:
            # Died while initializing. Require a trusted empty-prefix pin
            # and no installed experiment, even a single stranded member.
            if store.names - {".pending"}:
                raise ValueError("missing initial prefix")
            return _checkpoint(context, [])
        raw = store.read(latest)
    else:
        raise ValueError("missing checkpoint, use recover with a retained prefix pin")
    state = core.decode(raw)
    if state.get("schema") == "vitriol-checkpoint/1":
        raise ValueError("legacy checkpoint requires the original source and runtime")
    members = state.get("members")
    if (
        type(members) is not list
        or len(members) > context["total"]
        or any(type(x) is not str or len(x) != 64 for x in members)
        or raw != core.encode(_checkpoint(context, members))
    ):
        raise ValueError("checkpoint does not match plan, runtime or source")
    return state


def _read_member(store, i, plan, context):
    raw = store.read(f"{i:04d}.json")
    if _member(core.decode(raw), plan["specs"][i - 1], context) != raw:
        raise ValueError("noncanonical member")
    return raw


def _load(plan, store, pin, *, replay, recovery=False, cancelled=None):
    _check_cancelled(cancelled)
    context = _context(plan)
    state = _read_state(store, context, recovery=recovery)
    n = state["completed"]
    members = state["members"]
    prefixes = [_checkpoint(context, members[:i]) for i in range(n + 1)]
    if type(pin) is not str or (
        pin != state["pin"]
        and not (recovery and any(p["pin"] == pin for p in prefixes))
    ):
        raise ValueError("checkpoint does not match retained pin")

    # A stale pointer can have one uncommitted neighbor. Never credit
    # this work. Resume recomputes it and checks exact bytes before commit.
    expected = {_POINTER, ".pending"}
    bootstrap = recovery and store.names <= {".pending"}
    for i, prefix in enumerate(prefixes):
        name = _prefix(i)
        if not bootstrap and store.read(name) != core.encode(prefix):
            raise ValueError("prefix replay mismatch")
        expected.add(name)
        if i:
            expected.add(f"{i:04d}.json")
    if n < context["total"] and f"{n + 1:04d}.json" in store.names:
        raw = _read_member(store, n + 1, plan, context)
        expected.add(f"{n + 1:04d}.json")
        if _prefix(n + 1) in store.names:
            prepared = _checkpoint(context, [*members, _sha(raw)])
            if store.read(_prefix(n + 1)) != core.encode(prepared):
                raise ValueError("conflicting prepared prefix")
            expected.add(_prefix(n + 1))
    if store.names - expected:
        raise ValueError("unexpected journal entries beyond the committed prefix")

    for i, digest in enumerate(members, 1):
        raw = _read_member(store, i, plan, context)
        if digest != _sha(raw):
            raise ValueError("member differs from the committed prefix")
        if replay and _execute("replay", raw, cancelled) != raw:
            raise ValueError("replay output changed")
    _check_cancelled(cancelled)
    if _context(plan) != context:
        raise ValueError("source or runtime changed during validation")
    return context, state


def _publish(store, state):
    raw = core.encode(state)
    store.publish(_prefix(state["completed"]), raw)
    store.publish(_POINTER, raw, replace=_POINTER in store.names)


def _advance(plan, store, context, state, limit, notify, cancelled):
    stop = min(context["total"], state["completed"] + (limit or MAX_MEMBERS))
    for i in range(state["completed"], stop):
        spec = plan["specs"][i]
        raw = _execute("run", core.encode(spec), cancelled)
        record = _member(core.decode(raw), spec, context)
        if _context(plan) != context:
            raise ValueError("source or runtime changed between members")
        _check_cancelled(cancelled)
        store.publish(f"{i + 1:04d}.json", record)
        state = _checkpoint(context, [*state["members"], _sha(record)])
        _publish(store, state)
        if notify:
            notify(state["completed"], state["pin"])
    return state


def initial_pin(plan):
    """Compute the empty-prefix pin before even creating the run directory."""
    return _checkpoint(_context(_plan(plan)), [])["pin"]


def start(plan, directory, *, limit=None, notify=None, cancelled=None):
    """Create a new directory. Never resume or overwrite an existing run."""
    plan = _plan(plan, limit)
    context = _context(plan)
    state = _checkpoint(context, [])
    with journal.locked(directory, limits=_limits(plan), create=True) as store:
        _publish(store, state)
        if notify:
            notify(0, state["pin"])
        return _advance(plan, store, context, state, limit, notify, cancelled)


def resume(plan, directory, *, pin, limit=None, notify=None, cancelled=None):
    """Reuse an externally pinned prefix, running only new whole experiments."""
    plan = _plan(plan, limit)
    with journal.locked(directory, limits=_limits(plan)) as store:
        context, state = _load(plan, store, pin, replay=False, cancelled=cancelled)
        store.adopt()
        return _advance(plan, store, context, state, limit, notify, cancelled)


def verify(plan, directory, *, pin, cancelled=None):
    """Re-execute all committed members, including those of a partial series."""
    plan = _plan(plan)
    with journal.locked(directory, limits=_limits(plan)) as store:
        return _load(plan, store, pin, replay=True, cancelled=cancelled)[1]


def recover(plan, directory, *, pin, cancelled=None):
    """Replay from a trusted prefix after losing a notification or pointer.

    The pin sets a lower bound on progress. Always retain the most recent
    one independently. A missing pointer can be rebuilt after full replay.
    An existing inconsistent pointer is an error, never silently repaired.
    """
    plan = _plan(plan)
    with journal.locked(directory, limits=_limits(plan)) as store:
        _, state = _load(
            plan, store, pin, replay=True, recovery=True, cancelled=cancelled
        )
        store.adopt()
        if _POINTER not in store.names:
            _publish(store, state)
        return state


def _report(completed, pin):
    print(f"completed={completed} pin={pin}", file=sys.stderr, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("example")
    commands.add_parser("anchor").add_argument("plan", type=Path)
    for name in ("start", "resume", "verify", "recover"):
        sub = commands.add_parser(name)
        sub.add_argument("plan", type=Path)
        sub.add_argument("directory", type=Path)
        if name != "start":
            sub.add_argument("--pin", required=True)
        if name in ("start", "resume"):
            sub.add_argument("--limit", type=int)
    args = parser.parse_args()
    try:
        if args.command == "example":
            result = example()
        elif args.command == "anchor":
            result = {"pin": initial_pin(_read(args.plan))}
        else:
            plan = _read(args.plan)
            directory = args.directory
            if args.command == "recover":
                result = recover(plan, directory, pin=args.pin)
            elif args.command == "verify":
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
