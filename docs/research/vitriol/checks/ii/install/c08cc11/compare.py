"""Recount every changed JSON leaf in two fresh workbench runs."""

import json
import re
from collections import Counter
from pathlib import Path
from zipfile import ZipFile


def walk(a, b, prefix=""):
    if type(a) is not type(b):
        raise ValueError(prefix + " type changed")
    if isinstance(a, list):
        for x, y in zip(a, b, strict=True):
            yield from walk(x, y, prefix + "/[]")
    elif isinstance(a, dict):
        if a.keys() != b.keys():
            raise ValueError(prefix + " keys changed")
        for k in sorted(a):
            yield from walk(a[k], b[k], prefix + "/" + k)
    elif json.dumps(a, allow_nan=False) != json.dumps(b, allow_nan=False):
        if not all(isinstance(s, str) and re.fullmatch(r"[0-9a-f]{64}", s) for s in (a, b)):
            raise ValueError((prefix, a, b))
        yield prefix


with ZipFile(Path(__file__).with_name("runs.zip")) as records:
    old, new = "d2c1353", "c08cc11"
    names = sorted({Path(s).name for s in records.namelist()})
    if len(names) != 14 or len(records.namelist()) != 28:
        raise ValueError("incomplete trial")
    for name in names:
        before, after = (records.read(f"{ref}/{name}") for ref in (old, new))
        delta = Counter(walk(json.loads(before), json.loads(after)))
        print(name, "identical bytes" if before == after else sorted(delta.items()))
