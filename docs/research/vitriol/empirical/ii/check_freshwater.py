"""Replay the current oxygen screen and distinguish archival bytes from method checks."""
import json
import sys
from pathlib import Path

from check import rejects
from freshwater import SOURCES, historical, inspect, jats
from screen import require, verified_bytes


def main(cache):
    data = verified_bytes(cache, False, manifest="freshwater-sources.json", names=SOURCES)
    expected = json.loads(Path(__file__).with_name("freshwater.json").read_bytes())
    # A current-only replay cannot verify the historical PDF.
    del expected["historical_memo_sha256"], expected["historical_passages_match"]
    require(inspect(data) == expected, "current-only receipt differs")
    print("matched current-only projection of the two-source receipt")
    rejects("current archive substituted for historical PDF",
            lambda: historical(data["usgs.pdf"]), ValueError, "wrong historical memo")
    rejects("article source swap",
            lambda: jats(data["pensieri.xml"], "10.1021/acsomega.4c09084", "sec3.9"),
            ValueError, "wrong article")
    rejects("seawater relabelled as distilled water",
            lambda: jats(data["pensieri.xml"], "10.3390/s16050702",
                         "sec2dot1-sensors-16-00702", "distilled water"),
            ValueError, "section method anchor missing")
    rejects("absorbance count relabelled as independent equilibrations",
            lambda: jats(data["pai.xml"], "10.1021/acsomega.4c09084",
                         "sec3.9", "six independent equilibrations"),
            ValueError, "section method anchor missing")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
