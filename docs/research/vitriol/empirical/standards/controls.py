"""Mutation and identifiability checks for the documentary screen."""

import json
import sys
from fractions import Fraction
from pathlib import Path

import audit


def require(condition, message):
    if not condition:
        raise ValueError(message)


def refused(label, operation, expected, *args):
    try:
        operation(*args)
    except ValueError as exc:
        if expected in str(exc):
            print("REFUSED", label)
            return
        raise
    raise ValueError(f"mutation escaped detection: {label}")


def documents(cache):
    docs = audit.load(cache)
    result = audit.screen(docs)
    require(result == json.loads((audit.ROOT / "check.json").read_bytes()), "receipt")
    print(
        "MATCH",
        len(result["sources"]),
        "documents in",
        len(result["document_groups"]),
        "groups",
    )
    refused("empty inventory", audit.screen, "inventory", {})
    refused("extra source", audit.screen, "inventory", dict(docs, extra=b""))
    for name, raw in docs.items():
        altered = bytes([raw[0] ^ 1]) + raw[1:]
        refused(name, audit.screen, "source mismatch", {**docs, name: altered})

    # Deliberately isolate the semantic probes from the stronger byte check.
    # These negative fixtures cannot enter the verified screen.
    metadata = json.loads(docs["sit-meta.json"])
    for key, new in [("version", 2), ("is_retracted", True), ("media_urls", [])]:
        stale = json.dumps({**metadata, key: new}).encode()
        refused(key, audit.sit, "PMC", {**docs, "sit-meta.json": stale})
    raw = docs["sit.xml"]
    swap = (
        raw.replace(b'id="fig3"', b'id="fixture"')
        .replace(b'id="fig5"', b'id="fig3"')
        .replace(b'id="fixture"', b'id="fig5"')
    )
    for label, mutation in [
        ("transfer count across methods", swap),
        ("remove count", raw.replace(b"three measurements", b"measurements")),
    ]:
        refused(label, audit.sit, "captions", {**docs, "sit.xml": mutation})


def identifiability():
    # Dimensionless synthetic ratios only. No measurements or equilibrium solver.
    def normalized_inputs(volume, added):
        require(volume > 0 and added >= 0, "volume")
        return Fraction(volume, volume + added), Fraction(added, volume + added)

    first = normalized_inputs(2, 1)
    require(first == normalized_inputs(4, 2), "common volume scale")
    require(first != normalized_inputs(4, 1), "missing initial volume")
    require(normalized_inputs(2, 0) == (1, 0), "zero addition")
    refused("zero initial volume", normalized_inputs, "volume", 0, 1)
    print("CHECKED shared scale invariance and dependence on initial volume")

    def signal(fraction, sensitivity):
        require(0 < fraction < 1 and sensitivity > 0, "domain")
        return sensitivity * fraction / (1 - fraction)

    left, right = Fraction(1, 4), Fraction(1, 2)
    require(signal(left, 3) == signal(right, 1), "unknown sensitivity")
    require(signal(left, 1) != signal(right, 1), "fixed sensitivity")
    refused("zero sensitivity", signal, "domain", left, 0)
    print(
        "CHECKED two distinct fractions with one signal ratio when sensitivity is unknown"
    )


if __name__ == "__main__":
    documents(Path(sys.argv[1]))
    identifiability()
