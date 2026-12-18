"""Screen source metadata only. No model, oxygen prediction, target extraction, fit or scoring.

Local cache outside Git, Python 3.10+, Poppler pdftotext. Network only with --fetch.
See OXYGEN.md for the manual scientific review and limitations.
"""
import argparse
import hashlib
import json
import re
import subprocess
import urllib.request
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile


def require(condition, issue):
    if not condition:
        raise ValueError(issue)


def verify(directory, fetch):
    pins = json.loads(Path(__file__).with_name("oxygen-sources.json").read_text())
    for name, pin in pins.items():
        path = directory / name
        if fetch and not path.exists():
            with urllib.request.urlopen(pin["url"], timeout=90) as response:
                data = response.read(50_000_000)
            require(hashlib.sha256(data).hexdigest() == pin["sha256"], name + " download mismatch")
            with path.open("xb") as dst:
                dst.write(data)
        require(hashlib.sha256(path.read_bytes()).hexdigest() == pin["sha256"], name + " mismatch")
    return len(pins)


def helm(path):
    # Count fields in Table 8 without parsing or displaying measured or predicted oxygen.
    page = subprocess.check_output(
        ["pdftotext", "-layout", "-f", "30", "-l", "30", str(path), "-"], encoding="utf-8"
    )
    require("Table 8" in page and "Expanded uncertainty k = 2" in page, "unknown table")
    lines = page.splitlines()

    def fields(label):
        return next(line.strip()[len(label):].split() for line in lines if line.strip().startswith(label))

    dates = fields("Date")
    require(len(dates) == 14 and len(set(dates)) == 13, "study dates")
    require(fields("KCl") == ["KCl"] and dates[0] == dates[1] == "15.03.12", "salt controls")
    for key in ("CO2GW", "U(CO2GW)", "t (°C)", "p (Pa)"):
        require(len(fields(key)) == len(dates), "unexpected column count in " + key)
    return {"sets": len(dates), "non_salt_dates": len(set(dates[2:])), "salt_columns": [1, 2]}


def bok(path):
    # Read only the two source-label columns in the first (water) table.
    tag = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with ZipFile(path) as zf:
        doc = ElementTree.fromstring(zf.read("word/document.xml"))
    rows = next(doc.iter(tag + "tbl")).findall(tag + "tr")

    def column(row, col):
        return "".join(c.text or "" for c in row.findall(tag + "tc")[col].iter(tag + "t")).strip()

    sources = Counter(column(row, col) for row in rows for col in (2, 5))
    del sources["Primary source"], sources[""]
    require(all(re.search(r"\(\d{4}\)", name) for name in sources), "unexpected source label")
    return {"labels": dict(sorted(sources.items())), "labelled_cells": sources.total(),
            "latest_year": max(int(re.search(r"\((\d{4})\)", name)[1]) for name in sources)}


def hahn(path):
    # No measurements or optode response values. Stop at the first line of each CSV.
    headers = {}
    with ZipFile(path) as zf:
        for member in zf.namelist():
            if "/hydroflasho2-calibration_" in member and member.endswith(".csv"):
                with zf.open(member) as src:
                    headers[Path(member).name] = src.readline().decode("utf-8").strip().split(",")
    require(len(headers) == 9, "unexpected calibration inventory")
    winkler = [name for name, cols in headers.items() if {"Oxygen_Winkler_mean__mumol_per_L",
               "Oxygen_Winkler_std__mumol_per_L"}.issubset(cols)]
    pressure = {col for name in winkler for col in headers[name]
                if re.search(r"press|barom|humid|atmos", col, re.IGNORECASE)}
    return {"calibration_files": len(headers), "winkler_mean_and_sd": sorted(winkler),
            "pressure_like_fields_in_winkler_files": sorted(pressure)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("--fetch", action="store_true")
    args = cli.parse_args()
    if args.fetch:
        args.cache.mkdir(parents=True, exist_ok=True)
    count = verify(args.cache, args.fetch)
    print(json.dumps({"sources_verified": count, "helm": helm(args.cache / "helm.pdf"),
                      "bok": bok(args.cache / "bok.docx"), "hahn": hahn(args.cache / "hahn.zip"),
                      "holdout_evaluated": False}, indent=2))


if __name__ == "__main__":
    main()
