"""Offline VITRIOL II artifact reconciliation. Execute no code from a prior checkout."""

import argparse
import io
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
SCIENCE = "experiments/sandbox_foundation/science/"
EXPECTED = {
    "hashes-before.json",
    "hashes-after.json",
    "science-receipt.json",
    "science-junit.xml",
    "sandbox-junit.xml",
    "production-runs.json",
    "pip-freeze.txt",
}


def require(ok, context):
    if not ok:
        raise ValueError(context)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "ambiguous JSON keys")
    return obj


def read(raw):
    return json.loads(raw, object_pairs_hook=unique)


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args])


def cases(body, lane, minimum):
    require(b"<!" not in body, "unexpected XML declarations")
    root = ET.fromstring(body.decode("utf-8"))
    require(
        root.tag == "testsuites" and len(root) == 1 and root[0].tag == "testsuite",
        "expected one pytest suite",
    )
    suite = root[0]
    keys = set()
    for item in suite:
        require(
            item.tag == "testcase" and not len(item), "non-pass or unrecognized case"
        )
        key = item.get("classname"), item.get("name")
        require(all(key) and key not in keys, "missing or duplicate testcase")
        keys.add(key)
    count = len(keys)
    require(
        suite.get("tests") == str(count) and count >= minimum, "suite count or floor"
    )
    require(
        all(suite.get(k) == "0" for k in ("failures", "skipped", "errors")),
        "suite counters",
    )
    numbers = {
        "errors": 0,
        "failures": 0,
        "skipped": 0,
        "passed": count,
        "tests": count,
        "executed": count,
    }
    require(
        lane["status"] == "PASS"
        and lane["expected_executed"] == minimum
        and lane["counts"] == numbers
        and all(type(n) is int for n in lane["counts"].values()),
        "reported counters",
    )
    return keys


def reconcile(files, run, head, checkout, manifest, pins):
    require(set(files) == EXPECTED, "artifact file membership")
    receipt = read(files["science-receipt.json"])
    gh = receipt["github"]
    require(
        receipt["run_commit"] == gh["GITHUB_SHA"] == checkout
        and receipt["production_head_sha"] == head
        and gh["GITHUB_RUN_ID"] == str(run)
        and gh["GITHUB_REPOSITORY"] == "femboy2112/SmartChem",
        "incorrect receipt identity",
    )
    require(receipt["science_tests"] == manifest["tests"], "designated manifest")
    pin = pins["installed_phreeqpython"]
    expected = dict(pins["vendored"])
    expected.update(
        {"installed:" + name: value for name, value in pin["files"].items()}
    )
    require(expected and pin["files"] and pins["vendored"], "missing external pins")
    for moment in ("before", "after"):
        report = read(files[f"hashes-{moment}.json"])
        inst = report["installed"]
        require(
            inst["checked"] is True
            and inst["version_ok"] is True
            and report["ok"] is True
            and inst["version"] == pin["version"],
            "installed version",
        )
        observed = {}
        for row in report["files"]:
            key = row["pinned_as"]
            require(
                key not in observed
                and row["problem"] is None
                and row["ok"] is True
                and row["actual"] == row["expected"],
                "duplicate or invalid row",
            )
            observed[key] = row["actual"]
        require(observed == expected, "incorrect pin inventory")
        require(report == receipt["pinned_bytes"], "hash report changed")
    lanes = receipt["lanes"]
    sandbox = cases(
        files["sandbox-junit.xml"],
        lanes["sandbox_numerical"],
        manifest["sandbox_expected_executed"],
    )
    live = cases(
        files["science-junit.xml"],
        lanes["live_reference_solver"],
        manifest["expected_executed"],
    )
    names = {path.removesuffix(".py").replace("/", ".") for path in manifest["tests"]}
    require(
        {k[0] for k in live} == names and len(names) == len(manifest["tests"]),
        "module coverage",
    )
    require(live == {k for k in sandbox if k[0] in names}, "different case membership")
    return {
        "run": run,
        "head": head,
        "checkout": checkout,
        "event": gh["GITHUB_EVENT_NAME"],
        "sandbox": len(sandbox),
        "designated": len(live),
        "pins": len(expected),
        "measured": lanes["measured_validation"]["status"],
        "production": lanes["production_compat"]["status"],
    }


def check(path):
    run = int(path.stem)
    metadata = read((path.parent / f"{run}-hash.json").read_bytes())
    content = path.read_bytes()
    digest = "sha256:" + sha256(content).hexdigest()
    require(
        metadata["run_id"] == run
        and metadata["digest"] == digest
        and metadata["size_in_bytes"] == len(content),
        "wrong artifact",
    )
    with ZipFile(io.BytesIO(content)) as z:
        require(
            set(z.namelist()) == EXPECTED
            and len(z.namelist()) == len(EXPECTED)
            and all(member.file_size < 8 << 20 for member in z.infolist()),
            "archive members",
        )
        files = {name: z.read(name) for name in z.namelist()}
    receipt = read(files["science-receipt.json"])
    require(
        receipt == read((path.parent / f"{run}.json").read_bytes()),
        "extracted receipt differs",
    )
    audits = list(ROOT.glob(f"*/*-science-{run}.json"))
    require(len(audits) == 1, "missing or repeated hosted run audit")
    audit = read(audits[0].read_bytes())
    gh = receipt["github"]
    require(
        gh["GITHUB_EVENT_NAME"] == audit["expected"]["event"]
        and gh["GITHUB_RUN_ATTEMPT"] == str(audit["run"]["run_attempt"]),
        "run attempt or event",
    )
    checkout = receipt["run_commit"]
    head = audit["expected"]["sha"]
    rows = audits[0].with_name(audits[0].stem + "-trees.txt").read_text().splitlines()
    for sha, row in zip((checkout, head), rows, strict=True):
        require(
            re.fullmatch("[0-9a-f]{40}", sha)
            and sha == row.split()[0]
            and git("rev-parse", sha + "^{tree}").decode().strip() == row.split()[1],
            "commit tree",
        )
    require(rows[0].split()[1] == rows[1].split()[1], "tree mismatch")
    manifest, pins = (
        read(git("show", checkout + ":" + SCIENCE + name + ".json"))
        for name in ("manifest", "expected_hashes")
    )

    def verify(trial):
        return reconcile(trial, run, head, checkout, manifest, pins)

    result = verify(files)
    changes = {}
    for defect in (
        "missing",
        "skip",
        "duplicate",
        "swapped",
        "checkout",
        "omitted",
        "version",
        "substituted",
        "inflated",
    ):
        trial = dict(files)
        r = deepcopy(receipt)
        if defect == "missing":
            del trial["pip-freeze.txt"]
        elif defect == "checkout":
            r["run_commit"] = r["github"]["GITHUB_SHA"] = "a" * 40
        elif defect in ("omitted", "version", "substituted"):
            pins_report = r["pinned_bytes"]
            if defect == "omitted":
                pins_report["files"].pop()
            elif defect == "version":
                pins_report["installed"]["version_ok"] = False
            else:
                row = pins_report["files"][0]
                row["actual"] = row["expected"] = "b" * 64
            trial["hashes-before.json"] = trial["hashes-after.json"] = json.dumps(
                pins_report
            ).encode()
        else:
            xml = ET.fromstring(files["science-junit.xml"])
            suite = xml[0]
            if defect == "skip":
                ET.SubElement(suite[0], "skipped")
            elif defect == "duplicate":
                suite[1].attrib.update(suite[0].attrib)
            elif defect == "swapped":
                suite[0].set("name", "changed_test_identity")
            else:
                suite.set("tests", str(len(suite) + 1))
                for key in ("passed", "executed", "tests"):
                    r["lanes"]["live_reference_solver"]["counts"][key] += 1
            trial["science-junit.xml"] = ET.tostring(xml)
        trial["science-receipt.json"] = json.dumps(r).encode()
        try:
            verify(trial)
        except ValueError as exc:
            changes[defect] = str(exc)
        else:
            raise AssertionError(defect)
    return {**result, "digest": digest, "rejections": changes}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archives", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps([check(p) for p in sorted(args.archives)], indent=2))
