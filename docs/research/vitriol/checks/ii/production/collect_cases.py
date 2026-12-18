"""Run from the exact test checkout as python - < collect_cases.py."""

import hashlib
import json
import platform
import subprocess
from pathlib import Path

import pytest


def git(*args):
    return (
        subprocess.check_output(["git", "--no-replace-objects", *args]).decode().strip()
    )


class Inventory:
    def __init__(self):
        self.items = []
        self.skipped = {}

    def pytest_collectreport(self, report):
        if report.skipped:
            self.skipped[report.nodeid] = str(report.longrepr)

    def pytest_collection_finish(self, session):
        self.items = [item.nodeid for item in session.items]


def main():
    paths = sorted(p.as_posix() for p in Path("tests").glob("test_*.py"))
    head = git("rev-parse", "HEAD")
    tracked = git("ls-tree", "-r", "--name-only", head, "tests").splitlines()
    if [p for p in tracked if Path(p).match("test_*.py")] != paths:
        raise RuntimeError("Untracked or missing test module")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise RuntimeError("Uncommitted changes")
    seen = Inventory()
    code = pytest.main(
        ["--collect-only", "-q", "-p", "no:cacheprovider", *paths], plugins=[seen]
    )
    if code:
        raise SystemExit(code)
    report = {
        "head": head,
        "python": platform.python_version(),
        "pytest": pytest.__version__,
        "modules": paths,
        "collection_skips": seen.skipped,
        "cases": seen.items,
    }
    raw = (json.dumps(report, indent=1) + "\n").encode()
    out = Path("../") / (Path.cwd().name + "-inventory.json")
    out.write_bytes(raw)
    print(hashlib.sha256(raw).hexdigest(), len(seen.items), len(seen.skipped))


if __name__ == "__main__":
    main()
