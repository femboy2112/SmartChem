"""Compare pinned private builds, byte for byte within each revision and by payload across revisions."""

import json
import sys
import tarfile
import zipfile
from hashlib import sha256
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def file_row(name, raw):
    return {"path": name, "size": len(raw), "sha256": sha256(raw).hexdigest()}


def inventory(archive):
    rows = []
    if archive.suffix == ".whl":
        with zipfile.ZipFile(archive) as wheel:
            for member in wheel.infolist():
                require(not member.is_dir(), member.filename)
                rows.append(file_row(member.filename, wheel.read(member)))
    else:
        with tarfile.open(archive, "r:gz") as sdist:
            for item in sdist:
                if item.isdir():
                    continue
                require(item.isfile(), item.name)
                rows.append(file_row(item.name, sdist.extractfile(item).read()))
    paths = [r["path"] for r in rows]
    require(len(set(paths)) == len(rows) > 0, "empty or duplicate file paths")
    return sorted(rows, key=lambda r: r["path"])


def check(root):
    commit = (root / "head").read_text().strip()
    one, two = root / "one", root / "two"
    observed = {p.name: sha256(p.read_bytes()).hexdigest() for p in one.iterdir()}
    require(observed == {p.name: sha256(p.read_bytes()).hexdigest() for p in two.iterdir()},
            "builds differ within one revision")
    pin = Path(__file__).parent / commit[:7]
    require((pin / "head").read_text().strip() == commit, "wrong checkout")
    entries = [row.split() for row in (pin / "sha256").read_text().splitlines()]
    require(len(entries) == 4 and {k: h for h, k in entries} == observed, "unpinned artifacts")
    manifest = json.loads((one / "release_manifest.json").read_bytes())
    require(manifest["commit"] == commit, "wrong manifest commit")
    members = {}
    for name in sorted(observed.keys() - {"release_manifest.json", "SHA256SUMS"}):
        rows = inventory(one / name)
        expected = manifest["artifacts"][name]
        require(rows == expected["files"] and expected["sha256"] == observed[name], name)
        digest = sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode())
        members[name] = {"files": len(rows), "payload_sha256": digest.hexdigest()}
    return {"commit": commit, "source_date_epoch": manifest["source_date_epoch"],
            "archive_hashes": observed, "member_lists": members}


if __name__ == "__main__":
    trials = [check(Path(item)) for item in sys.argv[1:]]
    require(len({run["commit"] for run in trials}) >= 2, "need two distinct revisions")
    require(all(t["member_lists"] == trials[0]["member_lists"] for t in trials), "payload drift")
    print(json.dumps(trials, sort_keys=True, indent=2))
