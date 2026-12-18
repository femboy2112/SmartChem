"""Independently compare production collection and executed case inventories."""

import argparse
import hashlib
import json
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from zipfile import ZipFile


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def key(node):
    path, _, rest = node.partition("::")
    before, sep, after = rest.partition("[")
    *classes, name = before.split("::")
    module = path.removesuffix(".py").replace("/", ".")
    return ".".join([module, *classes]), name + sep + after


def read_batch(raw):
    require(b"<!" not in raw, "unexpected XML declarations")
    root = ET.fromstring(raw.decode())
    require(
        root.tag == "testsuites" and len(root) == 1 and root[0].tag == "testsuite",
        "suite shape",
    )
    suite = root[0]
    rows = {}
    for index, element in enumerate(suite):
        if element.tag == "properties":
            # Pytest with Hypothesis prepends a statistics block, independent
            # of case outcomes. No nested skipped or failed result may hide here.
            require(
                index == 0
                and len(element)
                and all(
                    prop.tag == "property"
                    and len(prop) == 0
                    and not prop.text
                    and set(prop.attrib) == {"name", "value"}
                    and prop.get("name", "").startswith("hypothesis-statistics-")
                    for prop in element
                ),
                "unexpected suite metadata",
            )
            continue
        require(element.tag == "testcase", "unexpected suite child")
        identity = element.get("classname"), element.get("name")
        if identity[0] == "":
            require(
                len(element) == 1
                and element[0].tag == "skipped"
                and element[0].get("message") == "collection skipped"
                and element[0].text
                and not len(element[0])
                and identity[1]
                and identity not in rows,
                "unverified collection skip",
            )
            rows[identity] = element[0].text
            continue
        require(all(identity) and identity not in rows, "repeated or missing identity")
        if len(element):
            require(
                len(element) == 1
                and element[0].tag == "skipped"
                and not len(element[0]),
                "failed or ambiguous case",
            )
            rows[identity] = element[0].get("message", "")
        else:
            rows[identity] = None
    skipped = sum(reason is not None for reason in rows.values())
    require(
        len(rows) > 0
        and suite.get("tests") == str(len(rows))
        and suite.get("skipped") == str(skipped)
        and suite.get("errors") == suite.get("failures") == "0",
        "batch counts",
    )
    return rows


def inventory(data, batches):
    expected = {key(n): n for n in data["cases"]}
    require(len(expected) == len(data["cases"]), "duplicate or ambiguous collection")
    modules = Counter(n.partition("::")[0] for n in data["cases"])
    at_import = data["collection_skips"]
    require(
        set(data["modules"]) == (set(modules) | set(at_import))
        and not set(modules) & set(at_import),
        "unaccounted or partially skipped module",
    )
    for module in at_import:
        expected[("", module.removesuffix(".py").replace("/", "."))] = module
    observed = {}
    for raw in batches:
        rows = read_batch(raw)
        require(not observed.keys() & rows.keys(), "cross-batch duplicate")
        observed.update(rows)
    if observed.keys() != expected.keys():
        missing = sorted(expected.keys() - observed.keys())
        extra = sorted(observed.keys() - expected.keys())
        raise ValueError(
            f"membership mismatch {len(missing)} absent {len(extra)} extra: {missing[:2]}, {extra[:2]}"
        )
    for k, result in observed.items():
        if k[0] == "":
            require(result == at_import[expected[k]], "changed import skip")
    return {expected[k]: reason for k, reason in sorted(observed.items())}


def controls(data, batches):
    results = {}
    for defect in (
        "missing",
        "duplicate",
        "swapped",
        "hidden-failure",
        "hidden-metadata",
        "counts",
        "malformed",
    ):
        xml = ET.fromstring(batches[0])
        if defect == "swapped":
            xml[0][0].set("name", "swapped-case")
        elif defect == "hidden-failure":
            ET.SubElement(xml[0][0], "failure")
        elif defect == "hidden-metadata":
            properties = ET.Element("properties")
            ET.SubElement(properties, "failure")
            xml[0].insert(0, properties)
        elif defect == "counts":
            xml[0].set("tests", str(len(xml[0]) + 1))
        if defect == "missing":
            trial = batches[1:]
        elif defect == "duplicate":
            trial = [batches[0], *batches]
        else:
            body = ET.tostring(xml)
            if defect == "malformed":
                body = body[:-10]
            trial = [body, *batches[1:]]
        try:
            inventory(data, trial)
        except (ValueError, ET.ParseError) as error:
            results[defect] = str(error)
        else:
            raise AssertionError(defect)
    return results


def recount(path):
    with ZipFile(path) as z:
        names = sorted(z.namelist())
        blobs = [n for n in names if n.startswith("batch_") and n.endswith(".xml")]
        require(
            len(names) == len(set(names))
            and len(blobs)
            and all(i.file_size < 8 << 20 for i in z.infolist()),
            "archive structure",
        )
        data = json.loads(z.read("inventory.json"))
        raw = [z.read(name) for name in blobs]
    outcomes = inventory(data, raw)
    skips = {k: v for k, v in outcomes.items() if v is not None}
    return {
        "head": data["head"],
        "python": data["python"],
        "pytest": data["pytest"],
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "batches": len(raw),
        "modules": len(data["modules"]),
        "collected_cases": len(data["cases"]),
        "collection_skips": data["collection_skips"],
        "junit_entries": len(outcomes),
        "passed": len(outcomes) - len(skips),
        "skipped": len(skips),
        "skip_reasons": skips,
        "rejections": controls(data, raw),
    }, outcomes


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archives", type=Path, nargs="+")
    args = parser.parse_args()
    reports = {}
    seen = {}
    for path in args.archives:
        report, members = recount(path)
        reports[path.name] = report
        head = report["head"]
        statuses = {
            k: "skipped" if v is not None else "passed" for k, v in members.items()
        }
        if head in seen:
            require(
                seen[head] == statuses,
                "changed case set or execution status across interpreters",
            )
        seen[head] = statuses
    print(json.dumps(reports, indent=2, sort_keys=True))
