"""Check each captured CLI stream and exit code against the merged release reference."""

import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

here = Path(__file__).resolve().parent
source = here.parents[2] / "versioned" / "merged-install.json"
reference = json.loads(source.read_bytes())


def verify(tag):
    record = json.loads((here / tag / "install_matrix.json").read_bytes())
    expected = {f"py3.{v}-{kind}" for v in range(10, 14) for kind in ("sdist", "wheel")}
    if (record["interpreters_unavailable"] or record["failures"]
            or set(record["environments"]) != expected
            or record["implementation_digest_source"] != reference["implementation_digest_source"]
            or record["reference"] != reference["reference"] or len(record["reference"]) != 13):
        raise ValueError("matrix, reference or implementation mismatch")
    with ZipFile(here / tag / "streams.zip") as z:
        if len(z.namelist()) != (1 + len(expected)) * 13 * 3:
            raise ValueError("stream count mismatch")
        for env in sorted(expected | {"source"}):
            for command, receipt in reference["reference"].items():
                prefix = f"{env}/{command}"
                if int(z.read(prefix + ".rc")) != receipt["rc"]:
                    raise ValueError(prefix + " exit code")
                for channel in ("out", "err"):
                    digest = hashlib.sha256(z.read(prefix + "." + channel)).hexdigest()
                    if digest != receipt[f"std{channel}_sha256"]:
                        raise ValueError(prefix + " std" + channel)
    print(tag, "source and all eight installs match 13 historical stream pairs and exit codes")


if __name__ == "__main__":
    for tag in ("1f195f4", "b32332f"):
        verify(tag)
