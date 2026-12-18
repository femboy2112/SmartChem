"""Verify cached primary methods without displaying outcome rows."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def scope(name, raw):
    # PMC renders volatile page metadata. Hash only the direct methods paragraph.
    if name == "tur3.html":
        raw, = re.findall(rb'<p id="Par7">.*?</p>', raw, re.S)
    return raw


def pin(name, raw):
    return hashlib.sha256(scope(name, raw)).hexdigest()


def verify(cache, sources):
    for name, record in sorted(sources.items()):
        raw = (cache / name).read_bytes()
        if pin(name, raw) != record["sha256"]:
            raise ValueError("source changed: " + name)
        if name == "bra.pdf":
            text = subprocess.check_output(
                ["pdftotext", "-layout", "-f", "4", "-l", "5", "-", "-"],
                input=raw).decode("utf-8")
        else:
            text = scope(name, raw).decode("utf-8")
        if any(a not in " ".join(text.split()) for a in record["anchors"]):
            raise ValueError("missing method or metadata: " + name)


if __name__ == "__main__":
    records = json.loads(Path(__file__).with_name("sources.json").read_text())
    cache = Path(sys.argv[1])
    verify(cache, records)
    print("Verified", len(records), "source pins and anchors.")
    for name in sorted(records):
        raw = (cache / name).read_bytes()
        marker = len(raw) // 2 if name != "tur3.html" else raw.index(b"Water solubility of turanose")
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p / name).write_bytes(raw[:marker] + b"!" + raw[marker:])
            try:
                verify(p, {name: records[name]})
            except ValueError as exc:
                if str(exc) != "source changed: " + name:
                    raise
            else:
                raise RuntimeError("mutation accepted")
    print("Rejected", len(records), "changed documents or method fragments.")
