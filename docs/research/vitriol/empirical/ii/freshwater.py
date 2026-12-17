"""Inspect oxygen reference equations and measurement methods. No model evaluation."""
import argparse
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree

from screen import page, require, verified_bytes


SOURCES = {"usgs.pdf", "labasque.pdf", "salvetat.pdf", "pai.xml", "pensieri.xml",
           "minke.pdf", "oregon.json"}
HISTORICAL = "3e1c50979cbaadbf88bf832e7a3e14e30b883a438f0e6f50082fec01254eec12"
PASSAGES = {
    "A2": "fc0ffbb78b696d514cf7458d283a09a35f90612b21befd2801a63ca9cb06f881",
    "A4_from_Benson_Krause_heading": "3e946f46690b9710eb1c2c3728dd981172c0b71e8b3a065a0fd3eb3711fc3c4f",
}


def check_passages(pdf):
    a2 = page(pdf, 4, "0–40 °C", "0.5–1.1 atmospheres", "(1)")
    a4 = page(pdf, 6, "(7)", "(8)", "(9)", "(10)", "(11)")
    _, heading, law = a4.partition("The Benson and Krause Equations")
    require(heading and law, "missing equation section")
    for key, text in (("A2", a2), ("A4_from_Benson_Krause_heading", law)):
        digest = hashlib.sha256("".join(text.split()).encode()).hexdigest()
        require(digest == PASSAGES[key], key + " equation passage mismatch")


def historical(pdf):
    require(hashlib.sha256(pdf).hexdigest() == HISTORICAL, "wrong historical memo")
    check_passages(pdf)


def jats(data, doi, section, *anchors):
    article = ElementTree.fromstring(data)
    require(article.findtext(".//article-id[@pub-id-type='doi']") == doi, "wrong article")
    node = article.find(f".//sec[@id='{section}']")
    require(node is not None, "missing article section")
    text = " ".join("".join(node.itertext()).split())
    require(all(token in text for token in anchors), "section method anchor missing")


def inspect(data):
    check_passages(data["usgs.pdf"])
    page(data["labasque.pdf"], 8, "30 samples of homogenous distilled water",
         "withdrawn from a tank", "10 consecutive days", "three samples each day")
    page(data["salvetat.pdf"], 2, "oxygen and nitrogen", "mass flow")
    page(data["salvetat.pdf"], 4, "performed in fresh water", "repeat two to three times")
    page(data["minke.pdf"], 16, "Winkler titration", "water samples (triplicates)",
         "reference thermometer")
    jats(data["pai.xml"], "10.1021/acsomega.4c09084", "sec3.9",
         "air-saturated distilled water sample", "absorbances", "n = 6")
    jats(data["pensieri.xml"], "10.3390/s16050702", "sec2dot1-sensors-16-00702",
         "sea water", "five water samples (replicates)", "Winkler")
    record = json.loads(data["oregon.json"])["data"]["attributes"]
    require(record["doi"].lower() == "10.5066/p1e6gbrs", "Oregon record mismatch")
    description = record["descriptions"][0]["description"]
    require(description.count("USGS DO Tables") == 2 and "water-saturated air" in description
            and "air-saturated water" in description, "Oregon calibration mismatch")
    return {
        "sources_verified": sorted(data),
        "current_memo_passages_sha256": PASSAGES,
        "labasque_samples_from_one_tank": 30,
        "pai_absorbance_replicates": 6,
        "pensieri_seawater_samples_per_step": 5,
        "salvetat_gases": ["oxygen", "nitrogen"],
        "minke_protocol": "triplicates",
        "oregon_do_table_mentions": 2,
        "holdout_scored": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--historical", type=Path, help="optional original PDF, checked separately")
    args = parser.parse_args()
    data = verified_bytes(args.cache, args.fetch, manifest="freshwater-sources.json", names=SOURCES)
    result = inspect(data)
    if args.historical:
        historical(args.historical.read_bytes())
        result["historical_memo_sha256"] = HISTORICAL
        result["historical_passages_match"] = True
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
