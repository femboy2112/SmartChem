"""One request per process. The host provides hard wall-time and concurrency limits."""

import json
import sys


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
        from experiments.vitriol_marked import demo

        result = demo()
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
