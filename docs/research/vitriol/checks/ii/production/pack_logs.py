"""Pack plain-text source inventory and original per-batch JUnit reports."""

import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def pack(out, trace, inventory, batches):
    files = {"runner.log": trace, "inventory.json": inventory}
    for source in sorted(batches.glob("batch_*")):
        if source.suffix in (".log", ".xml"):
            files[source.name] = source
    if not any(name.endswith(".xml") for name in files):
        raise ValueError("No batch records")
    with ZipFile(out, "x") as z:
        for name, path in files.items():
            z.writestr(
                ZipInfo(name),
                path.read_bytes(),
                compress_type=ZIP_DEFLATED,
                compresslevel=9,
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("out", "trace", "inventory", "batches"):
        parser.add_argument(name, type=Path)
    opt = parser.parse_args()
    pack(opt.out, opt.trace, opt.inventory, opt.batches)
