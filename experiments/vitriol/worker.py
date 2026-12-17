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


def main():
    if sys.platform == "linux":
        import resource

        for kind, maximum in ((resource.RLIMIT_CPU, 50), (resource.RLIMIT_AS, 2 << 30)):
            soft, hard = resource.getrlimit(kind)
            limit = maximum if soft == resource.RLIM_INFINITY else min(soft, maximum)
            resource.setrlimit(kind, (limit, hard))

    from . import core

    operation = sys.argv[1]
    if operation == "graph":
        result = graphs()
    elif operation == "demos":
        result = core.demos()
    else:
        raw = sys.stdin.buffer.read(core.LIMIT + 1)
        obj = core.decode(raw)
        if operation == "run":
            result = core.run(obj)
        elif operation == "replay":
            result = core.replay(
                obj, expected_sha256=sys.argv[2] if len(sys.argv) == 3 else None
            )
        else:
            raise ValueError("unknown operation")
    sys.stdout.buffer.write(core.encode(result))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, ArithmeticError, RuntimeError) as error:
        sys.stdout.write(json.dumps({"error": str(error)[:300]}))
        sys.exit(2)
