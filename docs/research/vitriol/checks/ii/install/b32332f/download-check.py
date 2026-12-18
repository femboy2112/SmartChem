"""Compare the GitHub ZIP to the exact Git archive before exercising its launcher."""

import hashlib
import sys
import tempfile
import zipfile
from pathlib import Path

from docs.research.vitriol.playground.launch import check

ref = "b32332f6b1a4e4de4b99b27a47f5af5d691456f1"
root = "SmartChem-" + ref


def hashes(z, prefix):
    paths = {}
    for entry in z.infolist():
        name = Path(entry.filename)
        if name.is_absolute() or ".." in name.parts or not entry.filename.startswith(prefix):
            raise ValueError(entry.filename)
        if entry.is_dir():
            continue
        relative = entry.filename.removeprefix(prefix)
        if relative in paths:
            raise ValueError("duplicate path")
        paths[relative] = hashlib.sha256(z.read(entry)).hexdigest()
    return paths


def compare(local, remote):
    for path in local, remote:
        print(path.name, hashlib.sha256(path.read_bytes()).hexdigest())
    with zipfile.ZipFile(local) as archive:
        if archive.comment.decode() != ref:
            raise ValueError("wrong local Git archive")
        expected = hashes(archive, "")
    with zipfile.ZipFile(remote) as github, tempfile.TemporaryDirectory() as work:
        if hashes(github, root + "/") != expected:
            raise ValueError("download differs")
        print(len(expected), "paths and payloads agree", flush=True)
        github.extractall(work)
        with check.sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=check.shutil.which("chromium"))
            print(browser.version)
            check.launch(Path(work) / root, browser, False)
            check.launch(Path(work) / root, browser, True)
            browser.close()
        print("Both launches passed on the downloaded copy")


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
