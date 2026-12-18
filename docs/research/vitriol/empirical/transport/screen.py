"""Reproduce the transport methods screen. No fitting, predictions or outcome extraction."""
import argparse
import hashlib
import json
import subprocess
import urllib.request
from pathlib import Path
from xml.etree import ElementTree


FILES = {"hamada.xml", "meng.xml", "ju.pdf", "atwal.json"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify(data, pin):
    require(hashlib.sha256(data).hexdigest() == pin["sha256"], "source digest changed")


def get_sources(cache, fetch):
    pins = json.loads(Path(__file__).with_name("sources.json").read_bytes())
    require(set(pins) == FILES, "incomplete source set")
    if fetch:
        cache.mkdir(parents=True, exist_ok=True)
    sources = {}
    for name, pin in sorted(pins.items()):
        path = cache / name
        download = fetch and not path.exists()
        if download:
            with urllib.request.urlopen(pin["url"], timeout=45) as response:
                data = response.read(2_000_000)
        else:
            data = path.read_bytes()
        verify(data, pin)
        if download:
            with path.open("xb") as dst:
                dst.write(data)
        try:
            verify(data + b" ", pin)
        except ValueError:
            pass
        else:
            raise AssertionError("source mutation accepted")
        sources[name] = data
    return sources


def article(data, doi):
    root = ElementTree.fromstring(data)
    require(root.findtext(".//article-id[@pub-id-type='doi']") == doi, "wrong article")
    # Select MathML over duplicated TeX markup in these JATS records.
    for node in root.iter("tex-math"):
        node.text = ""
    return root


def check_method(root, section, *phrases):
    sec = root.find(f".//sec[@id='Sec{section}']")
    require(sec is not None, "missing methods section")
    text = " ".join("".join(sec.itertext()).split())
    require(all(phrase in text for phrase in phrases), f"section {section} method changed")


def screen(data):
    h = article(data["hamada.xml"], "10.1007/s11242-021-01704-0")
    check_method(h, 4, "methyl blue dye", "milliQ water", "glycerol")
    check_method(h, 5, "width w=1 mm", "thickness h=0.08 mm", "length L=40 mm")
    check_method(h, 6, "stopping the pressure drop", "diffuses transversely")
    check_method(h, 8, "polystyrene particles", "T=293")
    check_method(h, 9, "no-flux boundary conditions", "any given time", "fit, for each",
                 "mean-squared error", "number of time steps")
    # Read this heading only. Keep the divergent identity labels visible.
    title = h.findtext(".//sec[@id='Sec13']/title")
    require(title == "Methylene Blue Dye", "tracer heading changed")

    m = article(data["meng.xml"], "10.1038/s41598-018-30650-z")
    check_method(m, 4, "one-dimensional", "error function")
    record = json.loads(data["atwal.json"])["data"]["attributes"]
    require(record["doi"] == "10.14288/1.0059032", "wrong UBC record")
    description = record["descriptions"][0]["description"].lower()
    require(all(t in description for t in ("zero field", "profiles", "sucrose", "glucose")),
            "changed metadata")

    # Only the paragraph prefix before the first refractive-index observations.
    text = subprocess.run(["pdftotext", "-layout", "-f", "11", "-l", "11", "-", "-"],
                          input=data["ju.pdf"], capture_output=True, check=True, timeout=30)
    prefix, marker, _ = " ".join(text.stdout.decode().split()).partition(
        "Refractive indices of distilled")
    require(marker, "missing boundary between method and observations")
    require("distilled water and salted solution of 30％" in prefix, "missing salt condition")
    return {
        "sources_verified": sorted(data),
        "source_mutations_refused": len(data),
        "hamada_tracer_labels": ["methyl blue dye", title],
        "hamada_no_flux_profile_fit": True,
        "meng_error_function_method": True,
        "ju_dilute_tracer_established": False,
        "atwal_metadata_only": True,
        "holdout_scored": False,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("--fetch", action="store_true")
    args = cli.parse_args()
    print(json.dumps(screen(get_sources(args.cache, args.fetch)), indent=2))
