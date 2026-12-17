"""Offline negative controls for the ThermoML documentary screen."""
import io
import json

from thermoml import H2O, PARTNERS, mask, properties, scan


def check(ok, label):
    if not ok:
        raise AssertionError(label)
    print(label)


def labels(article):
    return list(properties(mask(json.dumps(article).encode())))


def main():
    try:
        scan(io.BytesIO(b"not the pinned archive"))
    except ValueError as exc:
        check(str(exc) == "unrecognized archive", "unknown bytes refused before parsing")
    else:
        raise AssertionError("accepted unpinned source")

    key = next(k for k, v in PARTNERS.items() if v == "benzoic acid")
    value = {"nPropNumber": 1, "nPropValue": 42, "CombinedUncertainty": {}}
    group = {"synthetic": {"ePropName": "Mole fraction"}}
    prop = {"nPropNumber": 1, "Property-MethodID": {"PropertyGroup": group}}
    block = {"Component": [{"RegNum": {"nOrgNum": i}} for i in [1, 2]],
             "nPureOrMixtureDataNumber": 1, "Property": [prop],
             "NumValues": [{"PropertyValue": [value]}]}
    article = {"Compound": [{"RegNum": {"nOrgNum": i}, "sStandardInChIKey": identity}
                            for i, identity in enumerate([H2O, key], 1)],
               "PureOrMixtureData": [block]}
    expected = [("benzoic acid", "1", "1", "Mole fraction", 1, 1, None, None)]
    check(labels(article) == expected, "binary fixture indexed with unknown evaluator")
    for payload in [42, 1e-6, -0.2]:
        value["nPropValue"] = payload
        if mask(json.dumps(value).encode())["nPropValue"] is not None:
            raise AssertionError("numeric outcome retained")
        if labels(article) != expected:
            raise AssertionError("outcome affected inventory")
    print("numeric changes masked without affecting the inventory")
    del value["CombinedUncertainty"]
    check(labels(article)[0][5] == 0, "omitted uncertainty detected")
    article["Compound"][1]["sStandardInChIKey"] = "unknown"
    check(not labels(article), "unrecognized structural identity excluded")
    article["Compound"][1]["sStandardInChIKey"] = key
    block["Component"].append({"RegNum": {"nOrgNum": 3}})
    check(not labels(article), "third component excluded")


if __name__ == "__main__":
    main()
