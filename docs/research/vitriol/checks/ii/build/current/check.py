"""Verify compressed assets, every file and every executable member of the 1.6.1 builds."""

import hashlib
import json
from pathlib import Path
import sys
import tarfile
from zipfile import ZipFile


def check(test, detail):
    if not test:
        raise ValueError(detail)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def members(artifact):
    if artifact.suffix == ".whl":
        with ZipFile(artifact) as z:
            names = [info.filename for info in z.infolist() if not info.is_dir()]
            check(len(names) == len(set(names)), "duplicate wheel member")
            return {key: z.read(key) for key in names}
    with tarfile.open(artifact) as z:
        files = {}
        for info in z:
            if info.isdir():
                continue
            check(info.isfile() and info.name not in files, "non-file or duplicate")
            files[info.name] = z.extractfile(info).read()
        return files


def inspect(folder):
    manifest = json.loads((folder / "release_manifest.json").read_bytes())
    result = {}
    for name, obj in manifest["artifacts"].items():
        archive = folder / name
        check(sha(archive.read_bytes()) == obj["sha256"], name)
        actual = members(archive)
        check(len(actual) == len(obj["files"]), "file count")
        for row in obj["files"]:
            data = actual[row["path"]]
            check((len(data), sha(data)) == (row["size"], row["sha256"]), row["path"])
        check(all("experiments/" not in key and not key.endswith("/play.sh") and key != "play.sh"
                  for key in actual), "research files present")
        result[name] = actual
    return manifest, result


def compare(release, rebuild, main, preview):
    receipt = Path(__file__).resolve().parents[3] / "versioned" / "published161.json"
    assets = json.loads(receipt.read_bytes())["assets"]
    check(len(assets) == 4, "release inventory")
    for asset in assets:
        name = asset["name"]
        data = (release / name).read_bytes()
        check("sha256:" + sha(data) == asset["digest"], "hosted digest " + name)
        check(data == (rebuild / name).read_bytes(), "tag rebuild " + name)
    manifest, control = inspect(release)
    print("Hosted release and tag rebuild agree on all four files", manifest["commit"])
    for candidate, prefix in ((main, "1f195f4"), (preview, "b32332f")):
        for key in ("one", "two"):
            current, tree = inspect(candidate / key)
            check(current["commit"].startswith(prefix), "checkout")
            check(set(tree) == set(control), "artifact set")
            for asset in assets:
                name = asset["name"]
                check((candidate / key / name).read_bytes() == (candidate / "one" / name).read_bytes(), name)
        print(current["commit"], current["source_date_epoch"], current["wheel_generator"])
        for name, contents in tree.items():
            old = control[name]
            check(set(old) == set(contents), "member set")
            changes = sorted(k for k in old if contents[k] != old[k])
            if candidate == main:
                check(not changes, "main member changed")
            else:
                for path in changes:
                    check(Path(path).name in {"README.md", "PKG-INFO", "RECORD", "METADATA"}, path)
                    if Path(path).name in {"PKG-INFO", "METADATA"}:
                        check(contents[path].split(b"\n\n", 1)[0] == old[path].split(b"\n\n", 1)[0],
                              "metadata header " + path)
            print(name, len(contents), "members. Changed paths", changes)


if __name__ == "__main__":
    compare(*(Path(s) for s in sys.argv[1:]))
