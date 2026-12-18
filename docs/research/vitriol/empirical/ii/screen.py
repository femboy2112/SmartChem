"""Verify a fixed documentary screen. Output contains no measured outcomes.

Python 3.10+ and Poppler pdftotext. Cache locally, fetch only by explicit request.
A clean run confirms source bytes and selected method anchors only.
"""
import argparse
import hashlib
import json
import subprocess
import urllib.request
from pathlib import Path


SOURCES = {"hamme.pdf", "schwenk.pdf", "schwenk.json", "mostr.pdf",
           "mostr.json", "gypsum.json", "mishra.pdf", "linnemann.json", "linnemann.pdf"}
LIMIT = 16_000_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verified_bytes(cache, fetch, *, manifest="sources.json", names=SOURCES):
    pins = json.loads(Path(__file__).with_name(manifest).read_bytes())
    require(set(pins) == names, "source inventory changed")
    if fetch:
        cache.mkdir(parents=True, exist_ok=True)
    verified = {}
    for name, pin in sorted(pins.items()):
        path = cache / name
        download = fetch and not path.exists()
        if download:
            with urllib.request.urlopen(pin["url"], timeout=60) as response:
                data = response.read(LIMIT + 1)
        else:
            with path.open("rb") as src:
                data = src.read(LIMIT + 1)
        require(len(data) <= LIMIT and hashlib.sha256(data).hexdigest() == pin["sha256"],
                name + " source mismatch")
        if download:
            with path.open("xb") as out:
                out.write(data)
        verified[name] = data
    return verified


def page(data, number, *anchors):
    # Restrict output to fixed method/header checks. Never print text fragments on failure.
    command = ["pdftotext", "-layout", "-f", str(number), "-l", str(number), "-", "-"]
    result = subprocess.run(command, input=data, capture_output=True, timeout=30, check=True)
    text = " ".join(result.stdout.decode("utf-8").split())
    require(all(anchor in text for anchor in anchors), f"page {number} method anchor missing")
    return text


def archive(data, doi):
    item = json.loads(data)["data"]["attributes"]
    require(item["doi"] == doi, "archive DOI mismatch")
    require(any(r.get("rightsIdentifier") == "cc-by-4.0" for r in item["rightsList"]),
            "archive rights metadata mismatch")
    return item


def supplement(data, doi, file_id):
    si = json.loads(data)
    require(si["doi"] == doi and si["license"]["name"] == "CC BY-NC 4.0"
            and [f["id"] for f in si["files"]] == [file_id], "supplement metadata mismatch")


def screen(data):
    gas = data["hamme.pdf"]
    page(gas, 5, "deionized water", "HgCl", "room air", "pressure sensor", "3–4 Ne samples")
    page(gas, 8, "Table 2: Temperature, salinity, pressure", "Starting Ending")
    page(gas, 9, "Table 3: Neon concentrations", "Ne (nmol/kg)", "1-atm pressure of air",
         "Gordon (1992) for the temperature")

    supplement(data["linnemann.json"], "10.1021/acs.jced.9b00565.s002", 17903603)
    for table in (2, 3, 4):
        page(data["linnemann.pdf"], table + 2, f"Table S {table}:",
             "data from molecular simulation", "water, employing")

    supplement(data["schwenk.json"], "10.1021/acs.jced.2c00009.s001", 35005158)
    page(data["schwenk.pdf"], 3, "moist air", "atmospheric pressure", "Table S1: Molar volume")

    archive(data["mostr.json"], "10.17632/z24ggxmg5f.3")
    page(data["mostr.pdf"], 25, "7.5. Mixing performance", "5-second averaged intervals",
         "aggregate uncertainty", "integration of the outlet concentration")
    page(data["mostr.pdf"], 26, "tail of the tracer decay curve")

    gypsum = archive(data["gypsum.json"], "10.17632/phmrfngcxn.1")
    description = gypsum["descriptions"][0]["description"]
    require("compiled dataset" in description and "42 papers published between 1906 and 2019"
            in description, "compilation ancestry mismatch")

    acid = data["mishra.pdf"]
    table = page(acid, 3, "Khouri", "Table 1.", "NaOH (in /ml)")
    # Count uncertainty markers only. No parsing of the values to which they refer.
    markers = table.partition("Table 1.")[2].count("±")
    require(markers == 12, "unexpected Table 1 marker count")
    page(acid, 5, "six more time")
    page(acid, 6, "Creative Commons Attribution License")
    return {
        "sources_verified": sorted(data),
        "hamme_pressure_and_ratio_headers": True,
        "linnemann_simulated_water_tables": [2, 3, 4],
        "mostr_averaging_seconds": 5,
        "gypsum_compilation_papers": 42,
        "mishra_plus_minus_markers": markers,
        "holdout_scored": False,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("--fetch", action="store_true")
    args = cli.parse_args()
    print(json.dumps(screen(verified_bytes(args.cache, args.fetch)), indent=2))


if __name__ == "__main__":
    main()
