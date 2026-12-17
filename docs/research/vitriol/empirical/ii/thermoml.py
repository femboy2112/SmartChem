"""Metadata screen for DOI 10.18434/mds2-2422, ThermoML.v2020-09-30.tgz.

Verify before parsing. No extraction to disk. Never output property values,
condition values, titles, summaries, or text from article bodies.
"""
import hashlib
import json
import re
import sys
import tarfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree


PIN = "231161b5e443dc1ae0e5da8429d86a88474cb722016e5b790817bb31c58d7ec2"
H2O = 'XLYOFNOQVPJJNP-UHFFFAOYSA-N'
PARTNERS = {
    'CURLTUGMZLYLDI-UHFFFAOYSA-N': 'CO2',
    'MYMOFIZGZYHOMD-UHFFFAOYSA-N': 'O2',
    'IJGRMHOSHXDMSA-UHFFFAOYSA-N': 'N2',
    'XKRFYHLGVUSROY-UHFFFAOYSA-N': 'Ar',
    'SWQJXJOGLNCZEY-UHFFFAOYSA-N': 'He',
    'GKAOGPIIYCISHV-UHFFFAOYSA-N': 'Ne',
    'DNNSSWSSYDEUBZ-UHFFFAOYSA-N': 'Kr',
    'FHNFHKCVQCLJFQ-UHFFFAOYSA-N': 'Xe',
    'PASHVRUKOFIRIK-UHFFFAOYSA-L': 'CaSO4:2H2O',
    'OSGAYBCDTDRGGQ-UHFFFAOYSA-L': 'CaSO4',
    'WPYMKLBDIGXBTP-UHFFFAOYSA-N': 'benzoic acid',
    'FAPWRFPIFSIZLT-UHFFFAOYSA-M': 'NaCl',
}

# Preserve structural identifiers as strings. Discard numeric literals during
# JSON decoding. Only traverse component IDs, method metadata and key presence.
IDS = re.compile(rb'"(nOrgNum|nPureOrMixtureDataNumber|nPropNumber)"\s*:\s*(\d+)\b')


def mask(raw):
    def ignore(_):
        return None

    return json.loads(IDS.sub(rb'"\1":"\2"', raw),
                      parse_float=ignore, parse_int=ignore, parse_constant=ignore)


def properties(article):
    compounds = {c["RegNum"]["nOrgNum"]: c.get("sStandardInChIKey")
                 for c in article.get("Compound", [])}
    for block in article.get("PureOrMixtureData", []):
        if len(block["Component"]) != 2:
            continue
        keys = {compounds[c["RegNum"]["nOrgNum"]] for c in block["Component"]}
        if H2O not in keys or len(keys) != 2:
            continue
        partner = PARTNERS.get((keys - {H2O}).pop())
        if partner is None:
            continue
        for prop in block["Property"]:
            group = prop["Property-MethodID"]["PropertyGroup"]
            name, = (v["ePropName"] for k, v in group.items() if k != "tml_elements")
            number = prop["nPropNumber"]
            uncertainty = ["CombinedUncertainty" in v for row in block["NumValues"]
                           for v in row["PropertyValue"] if v["nPropNumber"] == number]
            evaluator = prop.get("CombinedUncertainty", {}).get("sCombUncertEvaluator")
            yield (partner, block["nPureOrMixtureDataNumber"], number, name,
                   len(uncertainty), sum(uncertainty), evaluator,
                   prop.get("PropPhaseID", {}).get("ePropPhase"))


def xml_properties(raw):
    # Cross-check the parallel serialization independently of JSON field order,
    # numeric masking and component selection. Read only structural text fields.
    article = ElementTree.fromstring(raw)
    for node in article.iter():
        node.tag = node.tag.rsplit("}", 1)[-1]
    compounds = {c.findtext("RegNum/nOrgNum"): c.findtext("sStandardInChIKey")
                 for c in article.findall("Compound")}
    for block in article.findall("PureOrMixtureData"):
        keys = [compounds[c.text] for c in block.findall("Component/RegNum/nOrgNum")]
        if len(keys) != 2 or keys.count(H2O) != 1:
            continue
        keys.remove(H2O)
        if keys[0] not in PARTNERS:
            continue
        for prop in block.findall("Property"):
            number = prop.findtext("nPropNumber")
            rows = [v for v in block.findall("NumValues/PropertyValue")
                    if v.findtext("nPropNumber") == number]
            yield (PARTNERS[keys[0]], block.findtext("nPureOrMixtureDataNumber"), number,
                   prop.findtext("Property-MethodID/PropertyGroup/*/ePropName"), len(rows),
                   sum(v.find("CombinedUncertainty") is not None for v in rows),
                   prop.findtext("CombinedUncertainty/sCombUncertEvaluator"),
                   prop.findtext("PropPhaseID/ePropPhase"))


def scan(stream):
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1 << 20), b""):
        digest.update(chunk)
    if digest.hexdigest() != PIN:
        raise ValueError("unrecognized archive")
    stream.seek(0)
    stems = {".json": set(), ".xml": set()}
    count, partners, evaluators = Counter(), Counter(), Counter()
    hits, xml_hits = [], []
    with tarfile.open(fileobj=stream, mode="r|gz") as archive:
        for member in archive:
            if not member.isfile():
                continue
            path = Path(member.name)
            family = stems[path.suffix]
            stem = str(path.with_suffix(""))
            if stem in family:
                raise ValueError("duplicate member")
            family.add(stem)
            raw = archive.extractfile(member).read()
            count["members_containing_nRepetitions"] += int(b"nRepetitions" in raw)
            if H2O.encode() not in raw:
                continue
            if path.suffix == ".xml":
                if any(key.encode() in raw for key in PARTNERS):
                    for partner, block, prop, *fields in xml_properties(raw):
                        xml_hits.append((stem, block, prop, partner, *fields))
                continue
            count["json_water_key_hits"] += 1
            if not any(key.encode() in raw for key in PARTNERS):
                continue
            count["json_water_and_partner_key_hits"] += 1
            blocks = set()
            for partner, block, prop, name, n, combined, evaluator, phase in properties(mask(raw)):
                blocks.add(block)
                hits.append((stem, block, prop, partner, name, n, combined, evaluator, phase))
                count["property_slots"] += n
                count["slots_with_combined_uncertainty"] += combined
                partners[partner] += 1
                evaluators[evaluator or "unspecified"] += 1
            count["matching_json_members"] += bool(blocks)
            count["binary_blocks"] += len(blocks)

    if stems[".json"] != stems[".xml"]:
        raise ValueError("unpaired archive members")
    if Counter(xml_hits) != Counter(hits):
        raise ValueError("JSON and XML inventories differ")
    inventory = json.dumps(sorted(hits), separators=(",", ":")).encode()
    return {
        "archive_sha256": PIN,
        "paired_xml_property_declarations": len(xml_hits),
        "paired_json_xml_stems": len(stems[".json"]),
        "counts": dict(count),
        "property_declarations": len(hits),
        "declarations_by_partner": {name: partners[name] for name in PARTNERS.values()},
        "combined_uncertainty_evaluators": dict(evaluators),
        "membership_sha256": hashlib.sha256(inventory).hexdigest(),
        "follow_up_columns": ["source", "block", "property", "partner", "name", "slots", "phase"],
        "follow_up": [(*r[:6], r[8]) for r in sorted(hits)
                      if r[3].startswith("CaSO4") or (r[3] == "N2" and r[4] == "Mole fraction")],
    }


if __name__ == "__main__":
    with Path(sys.argv[1]).open("rb") as source:
        print(json.dumps(scan(source), indent=2, sort_keys=True))
