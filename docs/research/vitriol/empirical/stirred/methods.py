"""Static checks only. Never execute a downloaded source or inspect a measured trace."""

import argparse
import hashlib
import io
import json
import urllib.request
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from docs.research.vitriol.empirical.ii.screen import archive, page, require

LIMIT = 4_000_000


def verify(blob, pin):
    require(
        len(blob) <= LIMIT and hashlib.sha256(blob).hexdigest() == pin,
        "source mismatch",
    )


def read_sources(cache, fetch):
    pins = json.loads(Path(__file__).with_name("sources.json").read_bytes())
    require(len(pins) == 19, "unexpected source count")
    if fetch:
        cache.mkdir(parents=True, exist_ok=True)
    data = {}
    for name, pin in pins.items():
        require(
            Path(name).name == name and pin["url"].startswith("https://"), "invalid pin"
        )
        path = cache / name
        download = fetch and not path.exists()
        try:
            stream = (
                urllib.request.urlopen(pin["url"], timeout=45)
                if download
                else path.open("rb")
            )
        except OSError as exc:
            raise OSError("could not read " + name) from exc
        with stream:
            blob = stream.read(LIMIT + 1)
        verify(blob, pin["sha256"])
        if download:
            with path.open("xb") as out:
                out.write(blob)
        data[name] = blob
    return data


def paper(blob, doi, sections):
    doc = ET.fromstring(blob)
    require(
        doc.findtext(".//article-id[@pub-id-type='doi']") == doi, "article mismatch"
    )
    for key, anchors in sections.items():
        node = doc.find(f".//sec[@id='{key}']")
        require(node is not None, "missing section")
        text = " ".join("".join(node.itertext()).split())
        require(all(x in text for x in anchors), "missing method anchor in " + key)


def dashboard(blob):
    readings = {
        "Water Conductivity (ms/cm)": "water_conductivity",
        "Input Flow Rate": "flow_rate",
        "Stirrer (rpm)": "flow_rate_2",
        "Water Temperatures": "water_temperature",
    }
    panels = [p for p in json.loads(blob)["panels"] if p["type"] == "timeseries"]
    require(sorted(p["title"] for p in panels) == sorted(readings), "dashboard changed")
    for panel in panels:
        query = panel["targets"][0]["query"]
        field = readings[panel["title"]]
        require(
            'r["entity_id"] == "${device_id}_' + field + '"' in query,
            "channel mismatch",
        )
        require(
            "aggregateWindow(every: v.windowPeriod, fn: mean, createEmpty: false)"
            in query,
            "window mismatch",
        )


def sheffield(d):
    record = archive(d["mostr.json"], "10.17632/z24ggxmg5f.3")
    require(
        record["url"].endswith("/z24ggxmg5f/3") and not record["contentUrl"],
        "archive changed",
    )
    paper(
        d["PMC13196060.xml"],
        "10.1016/j.ohx.2026.e00776",
        {
            "s0195": ["Grafana", "Download CSV"],
            "s0235": [
                "main.cpp",
                "NaCl",
                "5-second averaged intervals",
                "aggregate uncertainty",
            ],
            "s0240": [
                "integration of the outlet concentration",
                "tail of the tracer decay curve",
            ],
        },
    )
    require(d["rig-LICENSE"].startswith(b"MIT License"), "software license changed")
    # Check task construction, not the default periods in the class declarations.
    code = d["rig-main.cpp"].decode().splitlines()
    for number, task, period in [
        (123, "HomeAssistantTask", "2 * TASK_SECOND"),
        (150, "ConductSensorTask", "100 * TASK_MILLISECOND"),
        (154, "ThermocoupleTask", "1000 * TASK_MILLISECOND"),
        (157, "FlowSensorTask", "500 * TASK_MILLISECOND"),
    ]:
        line = code[number - 1]
        require(
            "new " + task + "(" in line and ", " + period + ");" in line,
            "period mismatch",
        )
    for number, key, event in [
        (40, "flow_rate", "FLOW_SENSOR_1_DATA"),
        (42, "flow_rate2", "ENCODER_1_DATA"),
    ]:
        line = code[number - 1].strip()
        require(line.startswith('{"' + key + '",') and event in line, "event mismatch")
    require(
        b"ec.readEC(ecVoltage, temperature)" in d["rig-ConductSensor.cpp"],
        "missing correction",
    )
    require(
        b"(freq * (60 / kValue)) / flowCorrectK" in d["rig-FlowSensor.cpp"],
        "flow conversion",
    )
    report = d["rig-HomeAssistant.cpp"]
    anchors = (
        b"/ (sensors[i].valueCount + 1)",
        b"sensors[i].valueCount++",
        b"if (sensor.valueCount > 0)",
        b"payload[sensor.id] = sensor.value",
        b"if (ok)",
        b"sensor.valueCount = 0",
    )
    require(all(t in report for t in anchors), "reporting changed")
    dashboard(d["rig-mostr.json"])


def loughborough(d):
    article = json.loads(d["lboro-rights.json"])
    data = json.loads(d["lboro.json"])
    require(
        article["resource_doi"] == "10.1021/acs.cgd.8b00853"
        and article["license"]["name"] == "CC BY-NC-ND 4.0"
        and article["files"][0]["id"] == 16823102,
        "manuscript metadata changed",
    )
    require(
        data["doi"] == "10.17028/rd.lboro.6429194"
        and data["version"] == 1
        and data["license"]["name"] == "CC BY-NC 4.0"
        and "https://doi.org/" + article["resource_doi"] in data["references"],
        "dataset mismatch",
    )
    page(
        d["lboro-rights.pdf"],
        10,
        "intrusive pulse tracer measurements",
        "(NaCl)",
        "a pair of conductivity probes",
        "operated at 100 ml of DI water",
        "connected in series",
    )
    page(
        d["lboro-rights.pdf"],
        11,
        "probe placed in MSMPR 2",
        "simultaneously",
        "s interval",
        "returned to zero",
    )
    page(
        d["lboro-rights.pdf"],
        12,
        "volumetric flowrates of 25, 50, and 70",
        "imperfect pulse method",
    )
    files = data["files"]
    require(
        len(files) == 7
        and sum("FBRM" in f["name"] for f in files) == 5
        and [f["id"] for f in files if "RTD" in f["name"]] == [13612217],
        "file set changed",
    )
    # Structural metadata only. Never open graphics or extract coordinates.
    with zipfile.ZipFile(io.BytesIO(d["rtd.docx"])) as z:
        images = sorted(n for n in z.namelist() if n.startswith("word/media/"))
        require(
            images == [f"word/media/image{i}.emf" for i in (1, 2, 3)], "media changed"
        )
        require(
            not any(
                n.startswith(("word/charts/", "word/embeddings/")) for n in z.namelist()
            )
            and b"<w:tbl" not in z.read("word/document.xml"),
            "recheck tabular availability",
        )


def read_header(worksheet):
    """Stop at the third row delimiter, even on the fixture construction path."""
    prefix = bytearray()
    count = 0
    for _ in range(4096):
        char = worksheet.read(1)
        if not char:
            break
        prefix.extend(char)
        if prefix.endswith(b"</row>"):
            count += 1
            if count == 3:
                return bytes(prefix)
    raise ValueError("header missing")


def headers(blob):
    # Consume only the first three rows, which contain shared-string indices.
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        require(
            [n for n in z.namelist() if n.startswith("xl/worksheets/")]
            == ["xl/worksheets/sheet1.xml"],
            "sheet set changed",
        )
        labels = ET.fromstring(z.read("xl/sharedStrings.xml"))
        require(labels.get("count") == "11", "recheck labels")
        with z.open("xl/worksheets/sheet1.xml") as stream:
            head = read_header(stream) + b"</sheetData></worksheet>"
        rows = ET.fromstring(head).findall("{*}sheetData/{*}row")
        require(
            [row.get("r") for row in rows] == ["1", "2", "3"]
            and all(c.get("t") == "s" for row in rows for c in row),
            "unexpected header type",
        )
        return [
            ["".join(labels[int(c.findtext("{*}v"))].itertext()) for c in row]
            for row in rows
        ]


def zurich(d):
    archive(d["eth.json"], "10.3929/ethz-c-000799375")
    paper(
        d["PMC13141772.xml"],
        "10.1016/j.mex.2026.103925",
        {
            "sec0006": [
                "dual-tank feed",
                "switching valve",
                "heat exchanger",
                "flow-through cuvette",
            ],
            "sec0010": ["0.02 s", "148 g", "All runs were performed in triplicate"],
            "sec0011": ["tracer saturation plateau", "normalization"],
            "sec0020": ["10.3929/ethz-c-000799375"],
        },
    )
    rows = headers(d["eth5.xlsx"])
    require(
        rows[0][0].startswith("Figure 5A: Normalized intensity data from step-input")
        and rows[1]
        == ["Column Label", "Time"]
        + [f"Normalized intensity ({t}°C)" for t in (25, 65, 105)]
        and rows[2] == ["Unit", "s", "-", "-", "-"],
        "figure schema changed",
    )


def inspect(data):
    sheffield(data)
    loughborough(data)
    zurich(data)
    paper(
        data["PMC9603591.xml"],
        "10.3390/ijerph192013556",
        {
            "sec3dot2-ijerph-19-13556": [
                "8-m³",
                "outdoor CO2 concentration",
                "initial concentration",
                "chamber temperature was maintained at 25 °C",
                "fan was halted",
                "1.0 ACH",
            ],
        },
    )
    park = ET.fromstring(data["PMC9603591.xml"])
    require(
        any(
            n.findtext("title") == "Data Availability Statement"
            and n.findtext("p") == "Not applicable."
            for n in park.findall(".//notes")
        ),
        "recheck chamber data availability",
    )
    paper(
        data["PMC10339722.xml"],
        "10.1021/acs.est.3c00756",
        {
            "sec2.4": [
                "supply and return air volumes were individually controlled",
                "AirMaster AM6",
                "center, return",
                "validation, model development",
            ],
        },
    )
    supplement = json.loads(data["du.json"])
    require(
        supplement["doi"] == "10.1021/acs.est.3c00756.s001"
        and supplement["license"]["name"] == "CC BY-NC 4.0"
        and [f["id"] for f in supplement["files"]] == [41390300],
        "supplement mismatch",
    )
    paper(
        data["PMC6508632.xml"],
        "10.1016/j.flowmeasinst.2018.03.004",
        {
            "S4": [
                "constant injection",
                "exhaust duct",
                "NIST PVTt",
                "steady conditions",
            ],
            "S7": ["repeatability", "standard deviation"],
            "S9": ["calibration", "uncertainty"],
        },
    )
    return {
        "pins_verified": len(data),
        "mostr_nominal_report_seconds": 2,
        "mostr_export_window": "v.windowPeriod",
        "mostr_v3_trial_archive_verified": False,
        "loughborough_rtd_docx_emf_images": 3,
        "eth_paper_reports_triplicates": True,
        "eth_figure_5a_temperature_columns": 3,
        "nist_steady_duct_method": True,
        "park_fan_halted": True,
        "du_sensor_positions": ["center", "return"],
        "holdout_scored": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    print(json.dumps(inspect(read_sources(args.cache, args.fetch)), indent=2))
