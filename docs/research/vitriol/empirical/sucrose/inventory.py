"""Locate sucrose–water blocks in pinned ThermoML. Do not expose outcomes."""
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tarfile


SUCROSE = "CZMRCDWAGMRECN-UGDNZRGBSA-N"


def parsers():
    # Load a private instance, leaving the first survey's selector untouched.
    source = Path(__file__).resolve().parent.parent / "ii" / "thermoml.py"
    spec = importlib.util.spec_from_file_location("sucrose_thermoml", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.PARTNERS = {SUCROSE: "sucrose"}
    return module


def check_composition(article, block, number):
    compounds = {c["RegNum"]["nOrgNum"]: c.get("sStandardInChIKey")
                 for c in article["Compound"]}
    item, = (b for b in article["PureOrMixtureData"]
             if b["nPureOrMixtureDataNumber"] == block)
    prop, = (p for p in item["Property"] if p["nPropNumber"] == number)
    description = prop["Property-MethodID"]
    target = description["RegNum"]["nOrgNum"]
    phases = sorted((p["ePhase"], p.get("RegNum", {}).get("nOrgNum"))
                    for p in item["PhaseID"])
    if compounds[target] != SUCROSE or phases != [("Crystal", target), ("Liquid", None)]:
        raise ValueError("unexpected analyte or phase")
    composition = description["PropertyGroup"]["CompositionAtPhaseEquilibrium"]
    return composition.get("sMethodName", composition.get("eMethodName"))


def inventory(path):
    parser = parsers()
    water = parser.H2O.encode()
    sucrose = SUCROSE.encode()
    stems = {".xml": set(), ".json": set()}
    methods = {}
    transitions = []
    rows = {".xml": [], ".json": []}
    with path.open("rb") as stream:
        sha = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            sha.update(chunk)
        if sha.hexdigest() != parser.PIN:
            raise ValueError("unrecognized archive")
        stream.seek(0)
        with tarfile.open(fileobj=stream, mode="r|gz") as archive:
            for member in archive:
                if not member.isfile():
                    continue
                name = Path(member.name)
                suffix = name.suffix
                stem = str(name.with_suffix(""))
                if stem in stems[suffix]:
                    raise ValueError("duplicate document")
                stems[suffix].add(stem)
                raw = archive.extractfile(member).read()
                if water not in raw or sucrose not in raw:
                    continue
                fields = (parser.xml_properties(raw) if suffix == ".xml"
                          else parser.properties(parser.mask(raw)))
                for _, block, prop, *detail in fields:
                    if suffix == ".json" and detail[0] in {"Molality, mol/kg", "Mass fraction"}:
                        methods[stem] = check_composition(parser.mask(raw), block, prop)
                    if suffix == ".json" and detail[0] == "Solid-liquid equilibrium temperature, K":
                        article = parser.mask(raw)
                        item, = (b for b in article["PureOrMixtureData"]
                                 if b["nPureOrMixtureDataNumber"] == block)
                        phase, = (p for p in item["PhaseID"] if p["ePhase"] == "Crystal")
                        key, = (c["sStandardInChIKey"] for c in article["Compound"]
                                if c["RegNum"]["nOrgNum"] == phase["RegNum"]["nOrgNum"])
                        transitions.append((stem, block, prop, key))
                    rows[suffix].append((stem, block, prop, *detail))
    if stems[".json"] != stems[".xml"] or Counter(rows[".xml"]) != Counter(rows[".json"]):
        raise ValueError("unpaired records")
    slots = sorted(rows[".xml"])
    return {
        "archive_sha256": parser.PIN,
        "source_records": len(stems[".xml"]),
        "matching_documents": len({r[0] for r in slots}),
        "matching_blocks": len({r[:2] for r in slots}),
        "property_types": dict(Counter(r[3] for r in slots)),
        "slot_count": sum(r[4] for r in slots),
        "declarations": len(slots),
        "columns": ["source", "block", "property", "name", "slots",
                    "with_combined_uncertainty", "evaluator", "phase"],
        "composition_methods_json": methods,
        "transition_crystal_keys_json": sorted(transitions),
        "records": slots,
    }


if __name__ == "__main__":
    print(json.dumps(inventory(Path(sys.argv[1])), indent=2, sort_keys=True))
