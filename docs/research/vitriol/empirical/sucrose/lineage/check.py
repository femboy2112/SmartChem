"""Verify primary methods and metadata offline. Do not evaluate a holdout."""

import hashlib
import json
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def require(ok, path):
    if not ok:
        raise ValueError(f"documentary control failed for {path}")


def check(cache):
    metadata = json.loads((ROOT / "sources.json").read_bytes())
    # Fail closed on substitution, including a successful HTTP error page.
    for name, row in metadata.items():
        if "sha256" in row:
            raw = (cache / name).read_bytes()
            if "title_sha256" in row:
                tag = re.search(rb"<title>[^<]+</title>", raw)
                require(tag and hashlib.sha256(tag[0]).hexdigest() == row["title_sha256"], name)
            else:
                require(hashlib.sha256(raw).hexdigest() == row["sha256"], name)
    print("Verified", sum("sha256" in row and "title_sha256" not in row for row in metadata.values()),
          "full files and the SSRN title tag")

    def get(name):
        return json.loads((cache / name).read_bytes())

    def page(name, n, *keys):
        result = subprocess.check_output(
            ["pdftotext", "-layout", "-f", str(n), "-l", str(n), str(cache / name), "-"]
        )
        line = " ".join(result.decode().split())
        for term in keys:
            require(term in line, (name, n, term))

    page("source0", 2, "MAXIMILIAN PAULO DAVID GOEHLER", "Rodrigo Condotta")
    page("source0", 48, "2.9", "Vavrinecz (1979)", "(60)")
    page("source0", 69, "3.9", "Bubnik, Kadlec, Urban e Bruhns (1995)", "(97)", "(98)")
    page("source0", 79, "3.13", "(120)")
    page("source0", 80, "(ver eq. 97)", "(122)", "BUBNIK; KADLEC; URBAN; BRUHNS, 1995")
    page("source0", 134, "Figura 47", "Bubnik, Kadlec, Urban e Bruhns (1995)", "Nyvlt")
    page("paper4", 1, "Maximilian Paulo David Goehler", "Rodrigo Condotta")
    page("paper4", 4, "Thirteen samples", "Saturated molasses and pure sucrose solution")
    print("Checked thesis equations, figure and shared names in the journal methods")

    journal = get("ins4")["message"]
    doi = "10.1016/j.jfoodeng.2023.111934"
    prior = "10.1021/acs.jced.5b01102"
    require(journal["DOI"] == doi, "current article")
    require(prior in [row.get("DOI") for row in journal["reference"]], "citation")
    author_sets = []
    for number, paper in [("1708", doi), ("7431", prior)]:
        record = get("ud" + number)
        require(record["handle"] == "UDESC/" + number, "handle")
        data = record["metadata"]
        require(data["dc.identifier.doi"][0]["value"] == paper, "DOI")
        author_sets.append({entry["value"] for entry in data["dc.contributor.author"]})
        if paper == doi:
            methods = data["dc.description.abstract"][0]["value"]
            for text in ["chromatographic method", "entire mole fractions", "298.15 K to 323.15 K"]:
                require(text in methods, text)
        require(get("bundles" + number)["page"]["totalElements"] == 0, "public bundles")
    require(len(set.intersection(*author_sets)) == 2, "shared names")
    links = [row.get("landing_page_url") for row in get("z6")["locations"]]
    require("https://doi.org/" + doi in links and "https://doi.org/10.2139/ssrn.4382849" in links, "index link")
    print("Chromatographic study cites the earlier paper. Two shared names. Zero bundles returned for each.")
    for key in ["z2", "z3"]:
        require(get(key)["meta"]["total"] == 0, key)
    print("Both specified DataCite queries returned zero matches")
    summary = get("metadata5")["message"]["abstract"]
    require("70°C" in summary and "four pseudocomponents" in summary, "temperature exclusion")
    require("high temperatures" in get("metadata2")["message"]["title"][0], "Taylor")
    require(b"<html" in (cache / "final0").read_bytes().lower(), "SSRN HTML")
    print("Verified one temperature exclusion and two access controls")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
