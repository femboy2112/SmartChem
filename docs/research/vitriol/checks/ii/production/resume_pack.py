"""Preserve a single interrupted run plus the disjoint suffix of its rerun."""

import argparse
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import pack_logs
import recount


def pack(target: Path, base: Path, version: str):
    name = "final-qc" if version == "qc" else "prod8-" + version
    partial = base / (name + "-results")
    suffix = base / (name + "-resumed")
    initial = base / (name + ".log")
    rerun = base / ("resume-" + version + ".log")
    prefix = len(list(partial.glob("batch_*.xml")))
    if (prefix != {"310": 27, "312": 35, "qc": 27}[version]
            or len(list(suffix.glob("batch_*.xml"))) + prefix != 43
            or "SUITE GREEN" not in rerun.read_text()
            or "chemical accuracy threshold" not in rerun.read_text()):
        raise ValueError("incomplete suffix or unexpected interruption")
    identity = base / (name + "-inventory.json")
    head = json.loads(identity.read_bytes())["head"]
    line = 0 if version == "qc" else 2
    if initial.read_text().splitlines()[line] != head or rerun.read_text().splitlines()[0] != head:
        raise ValueError("execution traces disagree with the inventory revision")
    with TemporaryDirectory() as temp:
        root = Path(temp)
        for i in range(1, 44):
            source, index = (partial, i) if i <= prefix else (suffix, i - prefix)
            for ext in ("log", "xml"):
                copyfile(source / f"batch_{index:03d}.{ext}", root / f"batch_{i:03d}.{ext}")
        trace = root / "combined.log"
        boundary = partial / f"batch_{prefix + 1:03d}.log"
        trace.write_bytes(
            initial.read_bytes()
            + b"\n=== Incomplete batch stdout, no JUnit from this attempt ===\n"
            + boundary.read_bytes()
            + b"\n=== Separate invocation, batch numbering restarts at one ===\n"
            + rerun.read_bytes()
        )
        out = root / "verified.zip"
        pack_logs.pack(out, trace, identity, root)
        report, _ = recount.recount(out)
        with target.open("xb") as destination:
            destination.write(out.read_bytes())
        print(report["head"], report["batches"], report["passed"], report["skipped"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("base", type=Path)
    parser.add_argument("version", choices=["310", "312", "qc"])
    args = parser.parse_args()
    pack(args.out, args.base, args.version)
