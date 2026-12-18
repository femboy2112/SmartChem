"""Check exact canonical frame bytes across three source trees after independent replay."""

import hashlib
import json
import sys
from pathlib import Path


def inspect(root):
    heads = ("db64c038d0ce705f4f36d0aa2bd28f1e88380ff2", "c966e56b5089f4a9814004dfc2d1c6ec055ba128",
             "7b99b0b057b817a66d6346e67206aac09f8ba783")
    for index in range(4):
        hashes, pins = set(), set()
        for head in heads:
            data = json.loads((root / f"{head}-{index}.json").read_bytes())
            frames = data["result"]["frames"]
            raw = json.dumps([data["spec"], frames], sort_keys=True, allow_nan=False, separators=(",", ":"))
            hashes.add(hashlib.sha256(raw.encode()).hexdigest())
            pins.add(data["verification"]["record_sha256"])
        if len(hashes) != 1 or len(pins) != 3 or len(frames) != [17, 22, 21, 17][index]:
            raise ValueError("unexpected frame or pin result")
        print(index, len(frames), hashes.pop())


if __name__ == "__main__":
    inspect(Path(sys.argv[1]))
