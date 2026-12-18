"""Six targeted specification challenges. Only edit temporary copies."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CASES = [
    (
        "ensemble",
        'if ".pending" in store.names and not core.encode(initial).startswith(',
        "if False and not core.encode(initial).startswith(",
        "journal.py::test_unknown_private_directory_never_discards_unrelated_data",
    ),
    (
        "journal",
        "self.names.add(name)\n        self.sync()",
        "self.names.add(name)",
        "journal.py::test_sync_order",
    ),
    (
        "ensemble",
        "replay=True, recovery=True",
        "replay=False, recovery=True",
        "journal.py::test_rehash_everything_still_fails_reexecution",
    ),
    (
        "ensemble",
        'pin != state["pin"]\n        and not',
        "False\n        and not",
        "journal.py::test_lost_pointer_trusted_earlier_prefix",
    ),
    (
        "ensemble",
        'options = {} if cancelled is None else {"cancelled": cancelled}',
        "options = {}",
        "journal.py::test_cancel_real_supervised_process",
    ),
    (
        "ensemble",
        '"specs": list(specs)',
        '"specs": list({core.encode(s): s for s in specs}.values())',
        "cli.py::test_compose_detaches_inputs_and_preserves_duplicates",
    ),
]


def check(directory, *cases, expect):
    tests = [
        "experiments/sandbox_foundation/tests/test_vii_restart_" + case[3]
        for case in cases
    ]
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--tb=short", *tests],
        cwd=directory,
        capture_output=True,
        text=True,
        check=False,
        timeout=180,
        env=env,
    )
    print(result.stdout, result.stderr)
    required = "1 failed" if expect else f"{len(cases)} passed"
    if result.returncode != expect or required not in result.stdout:
        raise RuntimeError("unexpected test outcome")


def run():
    print("Source", subprocess.check_output(["git", "rev-parse", "HEAD"], text=True))
    with tempfile.TemporaryDirectory() as temp:
        source = Path(temp) / "baseline"
        source.mkdir()
        for path in ["smartchem", "experiments"]:
            shutil.copytree(
                path,
                source / path,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"),
            )
        shutil.copy("pyproject.toml", source)
        check(source, *CASES, expect=0)
        for i, case in enumerate(CASES):
            name, before, after, node = case
            print(repr(before), "=>", repr(after), node)
            directory = Path(temp) / f"mutation-{i}"
            shutil.copytree(
                source, directory, ignore=shutil.ignore_patterns("__pycache__")
            )
            target = directory / "experiments" / "vitriol" / f"{name}.py"
            code = target.read_text()
            if code.count(before) != 1:
                raise RuntimeError("source changed")
            target.write_text(code.replace(before, after))
            check(directory, case, expect=1)
            shutil.rmtree(directory)


if __name__ == "__main__":
    run()
