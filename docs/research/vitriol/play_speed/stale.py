"""Try a stale import in a disposable, isolated copy of the trusted checkout."""

import subprocess
import sys
import tempfile
from pathlib import Path


def challenge():
    import time

    from experiments.vitriol import core, server, sugar

    root = Path.cwd()
    source = Path(core.__file__)
    if source.resolve() != root / "experiments/vitriol/core.py":
        raise RuntimeError("not running from the archive")
    original = source.read_bytes()
    with server.LabServer(0, warm_play=True) as lab:

        def run():
            return lab.warm.run(
                "sugar-run",
                core.encode(sugar.example()),
                time.monotonic() + 60,
                lambda: False,
                core.LIMIT,
            )

        if run() != (0, core.encode(sugar.run(sugar.example()))):
            raise RuntimeError("initial result disagreed")
        try:
            source.write_bytes(original + b"\n# changed after preload\n")
            try:
                run()
            except RuntimeError as error:
                if not lab.warm.disabled or lab.warm.completed != 1:
                    raise
                print("Stale preload rejected. Direct fallback enabled.", str(error))
            else:
                raise RuntimeError("stale module accepted")
        finally:
            source.write_bytes(original)


if __name__ == "__main__":
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    print(revision, flush=True)
    with tempfile.TemporaryDirectory() as clone:
        snapshot = subprocess.check_output(
            ["git", "archive", revision, "smartchem", "experiments"]
        )
        subprocess.run(["tar", "xf", "-"], cwd=clone, input=snapshot, check=True)
        probe = Path(__file__).read_text()
        subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                probe.split("if __name__ ==")[0] + "\nchallenge()",
            ],
            check=True,
            cwd=clone,
        )
