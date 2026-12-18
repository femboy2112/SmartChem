"""One request per process. The host provides hard wall-time and concurrency limits."""

import json
import sys


def graphs():
    """Controlled comparison of stock and budget on the same formal demand."""
    from dataclasses import asdict

    from experiments import vitriol_marked as compiler

    variants = []
    for water in (True, False):
        start = {"acid": 1, "bicarbonate": 1}
        end = {"lactate": 1, "carbonic": 1}
        if water:
            start["water"] = end["water"] = 1
        for cap in (12, 3):
            result = compiler.search(start, end, depth=2, work=cap)
            if not compiler.verify_search(result, start, end, depth=2, work=cap):
                raise ValueError("unverified formal search")
            routes = []
            for word in result.routes:
                record = compiler.decompile(end, word)
                if not compiler.verify(record, initial=start, marks=word):
                    raise ValueError("unverified formal history")
                routes.append(record)
            variants.append(
                {"water": water, "search": asdict(result), "routes": routes}
            )
    return variants


def _progress(operation, raw, pin):
    """A server-issued prefix may resume. Unknown files must be reproduced."""
    from . import core, field_restart, world

    if operation == "field-verify":
        progress = field_restart.read_progress(raw)
        checkpoint = progress["checkpoint"]
        verified = field_restart.verify(checkpoint["spec"], core.encode(checkpoint))
        if verified != progress["sha256"]:
            raise ValueError("checkpoint replay pin mismatch")
        return progress
    if pin is not None:
        previous = field_restart.read_progress(raw, expected_sha256=pin)
        checkpoint = previous["checkpoint"]
        raw = core.encode(
            {"spec": checkpoint["spec"], "stages": 1, "checkpoint": checkpoint}
        )
    else:
        request = world.decode(raw)
        core._fields(request, "spec stages checkpoint")
        if request["checkpoint"] is not None or request["stages"] != 1:
            raise ValueError("start with one stage and no prefix")
    out = field_restart.dispatch(raw, expected_sha256=pin)
    if out["status"] == "COMPLETE":
        out["record_json"] = core.encode(out.pop("record")).decode("ascii")
        if len(core.encode(out)) > core.LIMIT:
            raise ValueError("completed progress exceeds one MiB")
    return out


DECLARATIONS = (
    "play-catalog",
    "demos",
    "world-catalog",
    "field-example",
    "field-aqueous",
    "thermal-example",
)


def declaration(operation):
    """Read only shipped inputs. Never execute a plan or accept user data here."""
    from . import core, field, instrument, thermal, world

    def play_catalog():
        from . import discover, sugar

        return {"paths": discover.catalog(), "sugar": sugar.catalog()}

    readers = {
        "play-catalog": play_catalog,
        "demos": core.demos,
        "world-catalog": world.catalog,
        "field-example": field.example,
        "field-aqueous": instrument.aqueous_example,
        "thermal-example": thermal.example,
    }
    if operation not in readers:
        raise ValueError("unknown declaration")
    result = core.encode(readers[operation]())
    if not result or len(result) > core.LIMIT:
        raise RuntimeError("invalid declaration size")
    return result


def limit_resources(*, cpu=True):
    if sys.platform == "linux":
        import resource

        for kind, maximum in ((resource.RLIMIT_CPU, 50), (resource.RLIMIT_AS, 2 << 30)):
            if not cpu and kind == resource.RLIMIT_CPU:
                continue
            soft, hard = resource.getrlimit(kind)
            limit = maximum if soft == resource.RLIM_INFINITY else min(soft, maximum)
            resource.setrlimit(kind, (limit, hard))


def main():
    limit_resources()
    from . import core, field, instrument, world

    operation = sys.argv[1]
    if operation in DECLARATIONS:
        sys.stdout.buffer.write(declaration(operation))
        return
    if operation in ("formal-run", "formal-replay"):
        from experiments import vitriol_provider as provider

        request = provider.decode(sys.stdin.buffer.read(core.LIMIT + 1))
        result = (
            provider.run(request)
            if operation == "formal-run"
            else provider.replay(request)
        )
        sys.stdout.buffer.write(provider.encode(result))
        return
    if operation in ("field-advance", "field-verify"):
        result = _progress(
            operation,
            sys.stdin.buffer.read(core.LIMIT + 1),
            sys.argv[2] if len(sys.argv) == 3 else None,
        )
    elif operation in (
        "discover-run", "discover-replay", "sugar-run", "sugar-replay", "plan-run", "plan-replay"
    ):
        if operation.startswith("plan-"):
            from . import discover_plan as module
        elif operation.startswith("sugar-"):
            from . import sugar as module
        else:
            from . import discover as module
        obj = world.decode(sys.stdin.buffer.read(core.LIMIT + 1))
        if operation.endswith("-replay"):
            result = module.replay(
                obj, expected_sha256=sys.argv[2] if len(sys.argv) == 3 else None
            )
        else:
            result = module.run(obj)
    elif operation.startswith("bridge-"):
        from . import bridge

        if operation == "bridge-example":
            result = bridge.example()
        else:
            obj = world.decode(sys.stdin.buffer.read(core.LIMIT + 1))
            if operation == "bridge-run":
                result = bridge.run(obj)
            elif operation in ("bridge-replay", "bridge-open"):
                result = bridge.replay(
                    obj, expected_sha256=sys.argv[2] if len(sys.argv) == 3 else None
                )
                if operation == "bridge-open":
                    if result["decision"] != "ADMITTED":
                        raise ValueError("NO_MODEL: no draft available")
                    result = result["world"]
            else:
                raise ValueError("unknown bridge operation")
    elif operation.startswith("thermal-"):
        from . import thermal

        obj = world.decode(sys.stdin.buffer.read(core.LIMIT + 1))
        if operation == "thermal-run":
            result = thermal.run(obj)
        elif operation == "thermal-replay":
            result = thermal.replay(
                obj, expected_sha256=sys.argv[2] if len(sys.argv) == 3 else None
            )
        else:
            raise ValueError("unknown thermal operation")
    elif operation.startswith("world-"):
        obj = world.decode(sys.stdin.buffer.read(core.LIMIT + 1))
        if operation == "world-check":
            result = world.check(obj).report()
        elif operation == "world-run":
            result = world.run(obj)
        elif operation in ("world-open", "world-replay"):
            result = world.replay(
                obj, expected_sha256=sys.argv[2] if len(sys.argv) == 3 else None
            )
            if operation == "world-open":
                result = result["record"]
        else:
            raise ValueError("unknown world operation")
    elif operation == "graph":
        result = graphs()
    else:
        raw = sys.stdin.buffer.read(core.LIMIT + 1)
        obj = core.decode(raw)
        spec = obj if operation in ("run", "field-run") else obj.get("spec")
        if operation.startswith("field-") or (
            type(spec) is dict and spec.get("schema") == field.SCHEMA
        ):
            obj = world.decode(raw)
        if operation.startswith("field-"):
            spec = obj if operation == "field-run" else obj.get("spec")
            if type(spec) is not dict or spec.get("schema") != field.SCHEMA:
                raise ValueError("expected a field experiment")
        if operation == "field-integrals":
            from . import integrals

            result = integrals.certificate(
                spec, obj, expected_sha256=sys.argv[2] if len(sys.argv) == 3 else None
            )
        elif operation in ("field-bound", "field-acidity", "field-transfers"):
            from . import aqueous_certificate, field_bound, transfers

            certificate = {
                "field-bound": field_bound.certificate,
                "field-acidity": aqueous_certificate.certificate,
                "field-transfers": transfers.history,
            }[operation]
            result = certificate(spec, obj)
            if len(sys.argv) == 3 and sys.argv[2] != result["record_sha256"]:
                raise ValueError("external record pin mismatch")
        elif operation in ("run", "field-run"):
            result = instrument.run(obj)
        elif operation in ("replay", "field-replay"):
            result = instrument.replay(
                obj, expected_sha256=sys.argv[2] if len(sys.argv) == 3 else None
            )
        else:
            raise ValueError("unknown operation")
    sys.stdout.buffer.write(core.encode(result))


def entry():
    try:
        main()
        return 0
    except (ValueError, ArithmeticError, RuntimeError) as error:
        sys.stdout.write(json.dumps({"error": str(error)[:300]}))
        return 2


if __name__ == "__main__":
    sys.exit(entry())
