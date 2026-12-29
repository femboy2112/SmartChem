"""Project a pinned, replayed VITRIOL heat run to a bounded view-only fixture."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

MAX_BYTES = 512 * 1024
SOURCE_REVISION = "672e526fa5c6c5d5863ef50ad3744aafbb586b77"
WORKER_SOURCE_SHA256 = (
    "c0b6ac2218bae404295c74a437713f45bf07c16d18ade6f78ec3e3da5f0d5c85"
)
SCHEMA = "smartchem-multiverse-thermal/1"
EVIDENCE = {
    "disposition": "MODELED",
    "parameters": "SYNTHETIC",
    "empirical": "UNVERIFIED",
    "uncertainty": "UNKNOWN",
}
UNITS = {"temperature": "K", "time": "s", "energy": "J", "power": "W"}
CHANNELS = ("face-1-4", "bath-2-E", "bath-3-W")


def unique_fields(pairs):
    fields = {}
    for name, value in pairs:
        if name in fields:
            raise ValueError(f"duplicate field {name}")
        fields[name] = value
    return fields


def quantity(value):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError("expected a finite scientific quantity")
    return value


def digest(value):
    if not isinstance(value, str) or len(value) != 64:
        raise ValueError("expected a SHA-256 pin")
    if any(char not in "0123456789abcdef" for char in value):
        raise ValueError("expected a lower-case SHA-256 pin")
    return value


def reading(value, label, has_interval):
    if value is None:
        return {"state": "INACTIVE", "transfer_J": None, "power_W": None}
    return {
        "state": label,
        "transfer_J": quantity(value["transfer_J"]) if has_interval else None,
        "power_W": quantity(value["power_W"]),
    }


def frame_projection(frame, position, cell_count):
    if type(frame["index"]) is not int or frame["index"] != position:
        raise ValueError("sample identity differs from its order")
    if type(frame["stage"]) is not int or not 0 <= frame["stage"] < 2:
        raise ValueError("unexpected stage")
    side = frame["side"]
    if side not in ("START", "SAMPLE", "END"):
        raise ValueError("unexpected sample side")
    interval = quantity(frame["interval_s"])
    if interval < 0 or (side == "START") != (interval == 0):
        raise ValueError("sample side and elapsed interval disagree")
    temperatures = frame["temperature_K"]
    if len(temperatures) != cell_count:
        raise ValueError("sample grid has the wrong number of cells")
    # Each oriented face is reported by the worker once, whether open or shut.
    faces = [f for f in frame["faces"] if (f["tail"], f["head"]) == (1, 4)]
    if len(faces) != 1 or faces[0]["state"] not in ("VALVE_OPEN", "VALVE_CLOSED"):
        raise ValueError("expected the declared oriented valve 1 → 4")
    baths = {}
    if len(frame["baths"]) > 2:
        raise ValueError("unexpected bath count for the reference fixture")
    for bath in frame["baths"]:
        key = (bath["cell"], bath["side"])
        if key not in ((2, "E"), (3, "W")) or key in baths:
            raise ValueError("unexpected or duplicate fixture bath")
        baths[key] = bath
    readings = (
        reading(faces[0], faces[0]["state"], interval > 0),
        reading(baths.get((2, "E")), "ACTIVE", interval > 0),
        reading(baths.get((3, "W")), "ACTIVE", interval > 0),
    )
    return {
        "index": position,
        "stage": frame["stage"],
        "side": side,
        "time_s": quantity(frame["time_s"]),
        "interval_s": interval,
        "temperature_K": [quantity(value) for value in temperatures],
        "readings": dict(zip(CHANNELS, readings)),
    }


def project(raw: bytes, expected_sha256: str) -> dict:
    """Use the externally retained byte digest from the pinned replay receipt."""
    if not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("workbench output exceeds the bounded fixture size")
    if hashlib.sha256(raw).hexdigest() != digest(expected_sha256):
        raise ValueError(
            "workbench output differs from its externally retained byte digest"
        )
    record = json.loads(raw, object_pairs_hook=unique_fields)
    spec = record["spec"]
    receipt = record["verification"]
    if (
        spec["schema"] != "vitriol-thermal/1"
        or receipt["schema"] != "vitriol-thermal-receipt/1"
    ):
        raise ValueError("unsupported workbench record schema")
    if (type(spec["nx"]), type(spec["ny"]), spec["nx"], spec["ny"]) != (int, int, 3, 2):
        raise ValueError("expected the 3 × 2 reference fixture")
    if any(receipt["units"].get(name) != unit for name, unit in UNITS.items()):
        raise ValueError("unexpected workbench units")
    if any(receipt.get(name) != value for name, value in EVIDENCE.items()):
        raise ValueError("unexpected workbench evidence classification")
    if receipt["source_sha256"] != WORKER_SOURCE_SHA256:
        raise ValueError("record worker source differs from the pinned revision")
    frames = record["result"]["frames"]
    if len(frames) != 10:
        raise ValueError("expected ten reference samples")
    return {
        "schema": SCHEMA,
        "provenance": {
            "source_revision": SOURCE_REVISION,
            "artifact_sha256": expected_sha256,
            **{
                field: digest(receipt[field])
                for field in (
                    "source_sha256",
                    "spec_sha256",
                    "model_sha256",
                    "record_sha256",
                )
            },
        },
        "evidence": EVIDENCE.copy(),
        "units": UNITS.copy(),
        "grid": {"columns": spec["nx"], "rows": spec["ny"]},
        "frames": [
            frame_projection(frame, index, spec["nx"] * spec["ny"])
            for index, frame in enumerate(frames)
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument(
        "--sha256", required=True, help="externally retained replay output digest"
    )
    arguments = parser.parse_args(argv)
    try:
        with arguments.record.open("rb") as record:
            fixture = project(record.read(MAX_BYTES + 1), arguments.sha256)
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as error:
        parser.exit(2, f"fixture refused: {error}\n")
    json.dump(fixture, sys.stdout, allow_nan=False, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
