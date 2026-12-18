"""Verify the screening evidence. Never run a model, grant PASS or write the holdout registry."""

import argparse
import hashlib
import json
import subprocess
import tempfile
import unicodedata
from pathlib import Path


def normalized(text):
    return " ".join(unicodedata.normalize("NFKC", text).replace("\xad", "").split())


def check(record, raw):
    if hashlib.sha256(raw).hexdigest() != record["sha256"]:
        raise ValueError("source bytes missing or changed")
    if record["id"] == "bo-2018":
        data = json.loads(raw)
        block = data["PureOrMixtureData"][0]
        number = block["Property"][0]["Property-MethodID"]["RegNum"]["nOrgNum"]
        (compound,) = [c for c in data["Compound"] if c["RegNum"]["nOrgNum"] == number]
        (variable,) = [
            v
            for v in block["Variable"]
            if v["VariableID"]["VariableType"].get("ePressure") == "Pressure, kPa"
            and v["VarPhaseID"]["eVarPhase"] == "Gas"
        ]
        pressures = [
            v["nVarValue"]
            for row in block["NumValues"]
            for v in row["VariableValue"]
            if v["nVarNumber"] == variable["nVarNumber"]
        ]
        if (
            compound["sCommonName"] != ["calcium carbonate"]
            or len(pressures) != 30
            or min(pressures) <= 101.325
        ):
            raise ValueError("compound, count or pressure scope changed")
        return {"rows": len(pressures), "gas_pressure_kPa": sorted(set(pressures))}
    text = subprocess.run(
        ["pdftotext", "-layout", "-", "-"],
        input=raw,
        capture_output=True,
        check=True,
        timeout=30,
    ).stdout.decode()
    text = normalized(text)
    missing = [s for s in record["anchors"] if normalized(s) not in text]
    if missing:
        raise ValueError(f"review text coordinates {missing}")
    return {"matched_anchors": len(record["anchors"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--local",
        type=Path,
        help="directory of source files named by ID, with .pdf or .json suffix",
    )
    mode.add_argument(
        "--fetch",
        action="store_true",
        help="download the eight public records for verification",
    )
    args = parser.parse_args()
    raw_manifest = Path(__file__).with_name("sources.json").read_bytes()
    result = {
        "manifest_sha256": hashlib.sha256(raw_manifest).hexdigest(),
        "sources": {},
        "model_runs": 0,
    }
    with tempfile.TemporaryDirectory() as tmp:
        for record in json.loads(raw_manifest):
            key = record["id"]
            suffix = ".json" if record["url"].endswith(".json") else ".pdf"
            path = (args.local or Path(tmp)) / (key + suffix)
            if args.fetch:
                subprocess.run(
                    [
                        "curl",
                        "--proto",
                        "=https",
                        "-fsSL",
                        "--max-time",
                        "60",
                        "--max-filesize",
                        "10000000",
                        "-o",
                        str(path),
                        record["url"],
                    ],
                    check=True,
                )
            raw = path.read_bytes()
            finding = check(record, raw)
            try:
                check(record, raw + b"\0")
            except ValueError:
                finding["byte_mutation_refused"] = True
            else:
                raise ValueError("mutant escaped")
            result["sources"][key] = finding
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
