"""Check every input and frame byte against the earlier four workloads."""

import hashlib
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

here = Path(__file__).resolve().parent
heads = ("1f195f485dfa8fab83a336981827fe34c3922435", "ae9179da245385c17a87a91dbea0ceb64e76efa8",
         "27a5ada67fad2dcd820e0ae5fbbddacd9a6a636d", "d0a0e17b0eff771e01e302ebe68bb6e1e11fc083")


def differences(a, b, prefix=""):
    if type(a) is not type(b):
        yield prefix + "!type"
    elif isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                yield f"{prefix}/{k}" + ("+" if k in b else "-")
            else:
                yield from differences(a[k], b[k], f"{prefix}/{k}")
    elif isinstance(a, list):
        for x, y in zip(a, b, strict=True):
            yield from differences(x, y, prefix + "/[]")
    elif json.dumps(a) != json.dumps(b):
        yield prefix


def check():
    expected = (here.parent / "metrology/frame-digests.txt").read_text().splitlines()
    with ZipFile(here / "records.zip") as evidence:
        if len(evidence.namelist()) != 16 or len(expected) != 4:
            raise ValueError("wrong coverage")
        for i, entry in enumerate(expected):
            previous, pins = None, set()
            for head in heads:
                r = json.loads(evidence.read(f"{head}-{i}.json"))
                frames = r["result"]["frames"]
                raw = json.dumps([r["spec"], frames], sort_keys=True, allow_nan=False, separators=(",", ":"))
                digest = hashlib.sha256(raw.encode()).hexdigest()
                if f"{i} {len(frames)} {digest}" != entry:
                    raise ValueError((head, i, "changed frame or input"))
                pins.add(r["verification"]["record_sha256"])
                if previous is not None:
                    delta = Counter(differences(previous, r))
                    print(i, head[:7], len(frames), sorted(delta.items()))
                previous = r
            if len(pins) != 4:
                raise ValueError("expected independent source pins")


if __name__ == "__main__":
    check()
