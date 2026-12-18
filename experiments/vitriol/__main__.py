"""Research CLI. All file input goes through the same worker as the browser."""

import argparse
import sys

from . import core
from .server import execute, serve


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    start = commands.add_parser("serve", help="start a loopback workbench")
    start.add_argument("--warm-play", action="store_true", help="Linux only, retain one import process for Simple mode")
    start.add_argument(
        "--port", type=int, default=8765
    )
    commands.add_parser("graph", help="inspect a formal marked history")
    commands.add_parser("demos", help="list editable example specifications")
    commands.add_parser(
        "demo", help="print a single experiment specification"
    ).add_argument("index", type=int, choices=range(1, len(core.demos()) + 1))
    commands.add_parser(
        "field-example", help="print a switched reaction and transport scene"
    )
    commands.add_parser("field-aqueous", help="print a closed bulk mixing scene")
    commands.add_parser(
        "world-catalog", help="list registered model families and material bindings"
    )
    commands.add_parser("world-example", help="new editable world").add_argument(
        "family", choices=("calcite", "exchange", "tracer", "acetate")
    )
    commands.add_parser("thermal-example", help="a standalone heat diffusion control")
    commands.add_parser("bridge-example", help="formal input for one admitted aqueous stock")
    commands.add_parser("play-catalog", help="list supported playground materials and temperatures")
    for command in (
        "discover-run",
        "discover-replay",
        "plan-run",
        "plan-replay",
        "sugar-run",
        "sugar-replay",
        "bridge-run",
        "bridge-replay",
        "bridge-open",
        "thermal-run",
        "thermal-replay",
        "field-transfers",
        "field-integrals",
        "field-acidity",
        "world-run",
        "world-check",
        "world-open",
        "world-replay",
        "run",
        "replay",
        "field-run",
        "field-replay",
        "field-bound",
    ):
        sub = commands.add_parser(command)
        sub.add_argument("path", help="JSON file or - for stdin")
        if command.endswith(("replay", "bound", "open", "acidity", "transfers", "integrals")):
            sub.add_argument("--pin", help="externally retained record SHA-256")
    args = parser.parse_args()
    try:
        if args.operation == "serve":
            if not 0 <= args.port <= 65535:
                parser.error("invalid port")
            return serve(args.port, warm_play=args.warm_play)
        if args.operation == "world-example":
            from . import world

            data = core.encode(world.example(args.family))
        elif args.operation == "demo":
            data = core.encode(core.demos()[args.index - 1]["spec"])
        else:
            raw = b""
            if hasattr(args, "path"):
                if args.path == "-":
                    raw = sys.stdin.buffer.read(core.LIMIT + 1)
                else:
                    with open(args.path, "rb") as stream:
                        raw = stream.read(core.LIMIT + 1)
            data = execute(args.operation, raw, pin=getattr(args, "pin", None))
        sys.stdout.buffer.write(data + b"\n")
    except (ValueError, RuntimeError, OSError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    sys.exit(main())
