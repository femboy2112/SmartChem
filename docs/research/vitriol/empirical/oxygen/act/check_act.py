"""Fetch public sources on explicit execution. Verify bytes and methods anchors only."""
import hashlib
import json
import subprocess
import urllib.request
from pathlib import Path


def main():
    pins = json.loads(Path(__file__).with_name("act-pins.json").read_text(encoding="utf-8"))
    for doi, spec in pins.items():
        with urllib.request.urlopen(spec["url"], timeout=45) as response:
            data = response.read(16_000_000)
        if hashlib.sha256(data).hexdigest() != spec["sha256"]:
            raise ValueError(f"{doi} source bytes differ from reviewed copy")
        for page, anchors in spec["method_anchors"].items():
            text = subprocess.check_output(
                ["pdftotext", "-raw", "-f", page, "-l", page, "-", "-"], input=data
            ).decode("utf-8")
            if not all(anchor in " ".join(text.split()) for anchor in anchors):
                raise ValueError(f"{doi} check method anchors on p. {page}")
        print(doi, "hash and method anchors matched", flush=True)


if __name__ == "__main__":
    main()
