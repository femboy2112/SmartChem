"""Recompute 1.6.1 artifact and member hashes independently, without extracting."""

import hashlib
import json
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args])


def inspect(directory, sha):
    manifest = json.loads((directory / "release_manifest.json").read_bytes())
    require(
        sha == manifest["commit"] == git("rev-parse", sha).decode().strip(), "commit"
    )
    require(
        int(git("show", "-s", "--format=%ct", sha)) == manifest["source_date_epoch"],
        "epoch",
    )
    expected = {"smartchem-1.6.1-py3-none-any.whl": 203, "smartchem-1.6.1.tar.gz": 210}
    require(set(manifest["artifacts"]) == set(expected), "archives")
    require(
        {p.name for p in directory.iterdir()}
        == {*expected, "release_manifest.json", "SHA256SUMS"},
        "files",
    )
    report = {"commit": sha, "generator": manifest["wheel_generator"], "archives": {}}
    sums = []
    for name, count in expected.items():
        path = directory / name
        item = manifest["artifacts"][name]
        data = path.read_bytes()
        require(len(data) == item["size"] and digest(data) == item["sha256"], name)
        sums.append(f"{digest(data)}  {name}")
        wheel = name.endswith(".whl")
        if wheel:
            with zipfile.ZipFile(path) as z:
                entries = [
                    (m.filename, z.read(m)) for m in z.infolist() if not m.is_dir()
                ]
        else:
            with tarfile.open(path, "r:gz") as t:
                require(
                    all(m.isdir() or m.isfile() for m in t), "unexpected member type"
                )
                entries = [(m.name, t.extractfile(m).read()) for m in t if m.isfile()]
        require(len(entries) == len(dict(entries)) == len(item["files"]) == count, name)
        listing = []
        modules = {}
        for entry, raw in entries:
            listing.append({"path": entry, "size": len(raw), "sha256": digest(raw)})
            parts = entry.split("/")
            require(
                not set(parts).intersection({"", ".", "..", "tests", "experiments"}),
                entry,
            )
            if not wheel:
                require(parts.pop(0) == "smartchem-1.6.1", entry)
            allowed = (
                {"smartchem", "smartchem-1.6.1.dist-info"}
                if wheel
                else {
                    "smartchem",
                    "smartchem.egg-info",
                    "README.md",
                    "COMPATIBILITY.md",
                    "LICENSE",
                    "MANIFEST.in",
                    "PKG-INFO",
                    "pyproject.toml",
                    "setup.cfg",
                }
            )
            require(parts[0] in allowed, entry)
            if parts[0] == "smartchem":
                source_path = "/".join(parts)
                require(git("show", f"{sha}:{source_path}") == raw, source_path)
                modules[source_path] = digest(raw)
        require(
            sorted(listing, key=lambda f: f["path"]) == item["files"],
            "manifest entries",
        )
        if wheel:
            first = modules
        else:
            require(first == modules, "wheel and source package content")
        report["archives"][name] = {
            "sha256": digest(data),
            "files": len(entries),
            "package_files": len(modules),
        }
    require(
        sorted((directory / "SHA256SUMS").read_text().splitlines()) == sorted(sums),
        "checksums",
    )
    return report


if __name__ == "__main__":
    print(json.dumps(inspect(Path(sys.argv[1]), sys.argv[2]), indent=2))
