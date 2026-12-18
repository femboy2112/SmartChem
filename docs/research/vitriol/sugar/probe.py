"""Independent source pin and in-gram cross-checks for the six-temperature example."""

import argparse
import hashlib
from fractions import Fraction
from pathlib import Path

from experiments.vitriol import core, sugar, world

PDF_SHA256 = "7b4f9ef6138585e4ad12e516988458f17cbef0624651bec5e2227e6d8f76aca5"
PDF_SIZE = 83_558_692


def verify_pdf(path):
    if path.stat().st_size != PDF_SIZE:
        raise ValueError("Unexpected document length")
    h = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(65536), b""):
            h.update(block)
    if h.hexdigest() != PDF_SHA256:
        raise ValueError("Unexpected document hash")
    return h.hexdigest()


def check():
    spec = sugar.example()
    spec["steps"] = [
        {"op": "temperature", "value": 50},
        {"op": "temperature", "value": 10},
        {"op": "separate", "keep": "crystals"},
        {"op": "water", "value": 10},
        {"op": "swap"},
        {"op": "temperature", "value": 40},
        {"op": "recombine"},
    ]
    record = sugar.run(spec)
    meta = record["result"]["model"]
    if meta["document_sha256"] != PDF_SHA256 or meta["empirical"] != "UNVERIFIED":
        raise ValueError("unexpected source or verdict")
    pin = record["verification"]["record_sha256"]
    raw = core.encode(record)
    if core.encode(sugar.replay(world.decode(raw), expected_sha256=pin)) != raw:
        raise ValueError("replay changed the wire")
    # Each entry contains whole-vessel equilibrium phase amounts in grams.
    first = ("50", "95.25", "0", 10)
    wetted = ("10", "19.05", "5.70", 10)
    cases = [
        (("50", "101.95", "18.05", 20), None),
        (("50", "120", "0", 50), None),
        (("50", "95.25", "24.75", 10), None),
        (("0", "0", "24.75", 10), first),
        (wetted, first),
        (first, wetted),
        (("50", "95.25", "0", 40), wetted),
        (("60", "120", "0", 40), None),
    ]
    print("record", pin, "bytes", len(raw))
    print("step | active (water, dissolved, dry, °C) | saved | external mg | totals mg")
    for index, pair in enumerate(zip(record["result"]["frames"], cases, strict=True)):
        frame, expected = pair
        for branch, amounts in zip(("active", "saved"), expected, strict=True):
            view = frame[branch]
            if amounts is None:
                if view is not None:
                    raise ValueError("extra branch")
                continue
            for key, amount in zip(("water", "dissolved", "crystals"), amounts[:3], strict=True):
                if (Fraction(str(view[key + "_g"])) != Fraction(amount)
                        or view["exact_mg"][key] != Fraction(amount) * 1000):
                    raise ValueError("wrong material allocation")
            if view["temperature_c"] != amounts[3]:
                raise ValueError("wrong temperature")
        if frame["total_mg"] != {"water": 50_000 if index < 4 else 60_000, "sugar": 120_000}:
            raise ValueError("wrong totals")
        if frame["added_mg"] != {"water": 10_000 if index == 4 else 0, "sugar": 0}:
            raise ValueError("wrong input")
        print(index, *expected, frame["added_mg"], frame["total_mg"], sep=" | ")
    print("serialized", hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="append", type=Path)
    args = parser.parse_args()
    for filename in args.pdf or []:
        print("document", filename.name, verify_pdf(filename))
    check()
