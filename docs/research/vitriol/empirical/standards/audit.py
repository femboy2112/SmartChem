"""Verify primary documents and method labels. No response extraction or scoring."""

import argparse
import hashlib
import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCES = json.loads((ROOT / "sources.json").read_text())
MAX_BYTES = 14 * 1024 * 1024


def check_bytes(name, data):
    expected = SOURCES[name]
    if (
        len(data) != expected["bytes"]
        or hashlib.sha256(data).hexdigest() != expected["sha256"]
    ):
        raise ValueError(f"source mismatch in {name}")


def load(directory, *, fetch=False):
    # Verify all files before passing any of them to a document parser.
    docs = {}
    for name, row in SOURCES.items():
        path = directory / name
        if not path.exists() and fetch:
            data = subprocess.check_output(
                [
                    "curl",
                    "--fail",
                    "--silent",
                    "--show-error",
                    "--location",
                    "--max-time",
                    "60",
                    "--max-filesize",
                    str(MAX_BYTES),
                    "--proto",
                    "=https",
                    "--proto-redir",
                    "=https",
                    row["url"],
                ],
                timeout=70,
            )
            check_bytes(name, data)
            with path.open("xb") as stream:
                stream.write(data)
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"missing file {name}")
        with path.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
        check_bytes(name, data)
        docs[name] = data
    return docs


def require(condition, where):
    if not condition:
        raise ValueError(f"method metadata mismatch at {where}")


def contains(text, *markers):
    joined = " ".join(text.split())
    return all(marker in joined for marker in markers)


def pdf_pages(data, count):
    raw = subprocess.check_output(
        ["pdftotext", "-layout", "-", "-"], input=data, timeout=20
    )
    pages = raw.decode().split("\f")
    require(len(pages) == count + 1 and not pages[-1].strip(), "page count")
    return dict(enumerate(pages[:-1], 1))


def text(node):
    return "".join(node.itertext())


def sit(docs):
    metadata = json.loads(docs["sit-meta.json"])
    require(
        metadata["pmcid"] == "PMC10390803"
        and metadata["version"] == 1
        and metadata["doi"] == "10.1039/d2ra07944e"
        and metadata["license_code"] == "CC BY-NC"
        and metadata["is_retracted"] is False,
        "PMC version and identity",
    )
    media = [url.split("?")[0] for url in metadata["media_urls"]]
    require(
        "s3://pmc-oa-opendata/PMC10390803.1/RA-013-D2RA07944E-s001.pdf" in media,
        "PMC supplement association",
    )
    xml = ET.fromstring(docs["sit.xml"])
    require(
        xml.findtext(".//article-id[@pub-id-type='doi']") == metadata["doi"],
        "article DOI",
    )
    sections = {section.findtext("title"): text(section) for section in xml.iter("sec")}
    require(
        contains(sections["Materials"], "calibrated daily", "reference standards")
        and contains(sections["Solution preparation"], "temperature probe")
        and contains(
            sections["Potentiometric measurements"], "25 mM acetic acid", "NaOH"
        ),
        "aqueous potentiometry",
    )
    figures = {fig.get("id"): text(fig.find("caption")) for fig in xml.iter("fig")}
    require(
        contains(
            figures["fig3"], "three measurements", "within the size of the symbols"
        )
        and contains(
            figures["fig5"], "bulk acetic acid", "within the size of the symbols"
        ),
        "distinct spectroscopy captions",
    )
    article = pdf_pages(docs["sit.pdf"], 11)
    require(
        contains(article[6], "three measurements", "within the size of the symbols")
        and contains(
            article[8], "within the size of the symbols for the (a) and (b) plots"
        ),
        "PDF captions",
    )
    supplement = pdf_pages(docs["sit-supplement.pdf"], 4)
    require(
        contains(
            supplement[2],
            "Figure S1: Potentiometric triplicate measurements",
            "mM acetic acid",
            "pH measurements as a function of total NaOH volume added",
        ),
        "SI Figure S1",
    )
    return {
        "documented_method": "potentiometry",
        "sample": "SI Fig. S1b, 25 mM acetic acid",
        "reported_replication": "triplicate",
        "independent_preparation_count_verified": False,
        "linked_uncertainty_budget_verified": False,
        "archived_media_count": len(media),
    }


def other_methods(docs):
    drop = json.loads(docs["martinez.json"])
    require(
        drop["doi"] == "10.6084/m9.figshare.6943769.v1"
        and drop["resource_doi"] == "10.21577/0100-4042.20170216"
        and drop["license"]["name"] == "CC BY 4.0"
        and [file["id"] for file in drop["files"]]
        == [12734450, 12734453, 12734459, 12734471, 12734480],
        "Martínez collection",
    )
    article = pdf_pages(docs["martinez.pdf"], 4)
    require(
        contains(
            article[2],
            "298 ± 1 K",
            "weighing samples",
            "after the addition of each drop",
        )
        and contains(article[3], "Ostwald dilution law", "the slope of the linear fit"),
        "conductivity method",
    )
    nbs = pdf_pages(docs["nbs.pdf"], 13)
    require(
        contains(nbs[3], "estimation of the activity")
        and contains(nbs[5], "Harned and Ehlers")
        and contains(nbs[6], "sodium chloride and potassium nitrate"),
        "electrometric matrix",
    )
    checks = {
        "echtermeyer.xml": (
            "10.1177/0003702820973275",
            "calibrated with calculated ideal dissociation equilibria",
            "fitting ideal acid dissociation equilibria to acid peak areas",
        ),
        "rwth.xml": (
            "10.1177/0003702820973275",
            "titration of acetic acid in aqueous solution",
        ),
        "sage-item.xml": ("10.1177/0003702820973275", "In Copyright"),
        "oliver-davis.xml": (
            "10.1139/v73-106",
            "25 °C",
            "from 0.01 M up to saturation",
        ),
        "rudolph.xml": ("10.1039/b713254a", "KHCO3", "K2CO3"),
    }
    for name, markers in checks.items():
        require(contains(text(ET.fromstring(docs[name])), *markers), name)


def screen(docs):
    if docs.keys() != SOURCES.keys():
        raise ValueError("incomplete or unexpected inventory")
    for name, data in docs.items():
        check_bytes(name, data)
    result = sit(docs)
    other_methods(docs)
    return {
        "sources": {k: v["sha256"] for k, v in SOURCES.items()},
        "document_groups": sorted({v["group"] for v in SOURCES.values()}),
        "sit": result,
        "scope": "documentary checks only",
        "scored": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    documents = load(args.cache, fetch=args.fetch)
    print(json.dumps(screen(documents), sort_keys=True, indent=2))
