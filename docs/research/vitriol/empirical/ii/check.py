"""Offline documentary controls. Run with a verified screen.py cache."""
import json
import sys
import tempfile
from pathlib import Path

from screen import archive, page, require, screen, verified_bytes


def rejects(label, fn, error, reason):
    try:
        fn()
    except error as exc:
        require(reason in str(exc), f"{label} failed for a different reason")
        print(f"refused {label}")
    else:
        raise AssertionError(f"accepted {label}")


def main(cache):
    data = verified_bytes(cache, False)
    expected = Path(__file__).with_name("screen.json").read_text(encoding="utf-8")
    require(json.dumps(screen(data), indent=2) + "\n" == expected, "receipt mismatch")
    print("matched documentary receipt")
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp)
        for name, blob in data.items():
            (copy / name).write_bytes(blob)
        source = copy / "hamme.pdf"
        source.write_bytes(data[source.name] + b" ")
        rejects("changed byte stream", lambda: verified_bytes(copy, False),
                ValueError, "hamme.pdf source mismatch")
        source.unlink()
        rejects("missing paper", lambda: verified_bytes(copy, False),
                FileNotFoundError, "hamme.pdf")
    # Exercise method checks independently of the byte pins.
    rejects("swapped DOI", lambda: archive(data["gypsum.json"], "10.17632/z24ggxmg5f.3"),
            ValueError, "archive DOI mismatch")
    rejects("simulation relabelled as measurement",
            lambda: page(data["linnemann.pdf"], 4, "data from experiment"),
            ValueError, "method anchor missing")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
