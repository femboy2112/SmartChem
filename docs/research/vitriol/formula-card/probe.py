"""Cross-check a local copy of CIAAW's pinned 2024 table. No live dependency."""

import argparse
import hashlib
import io
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path

from experiments.vitriol import formula_card
from smartchem.data.periodic_table import ATOMIC_NUMBER

SHA256 = "f9e9554471749c55a624aec55151922470a7f4104c62811eb194fed9731b907d"


class Table(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.active = False
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "table" and dict(attrs).get("id") == "mytable":
            self.active = True
        if self.active and tag == "tr":
            self.row = []
        if self.active and tag == "td":
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag == "table":
            self.active = False
        if self.active and tag == "td":
            self.row.append("".join(self.cell).strip())
            self.cell = None
        if self.active and tag == "tr" and self.row:
            self.rows.append(self.row)


def inspect(stream):
    document = stream.read(18_490)
    if hashlib.sha256(document).hexdigest() != SHA256:
        raise ValueError("different CIAAW source")
    table = Table()
    table.feed(document.decode("utf-8"))
    table.close()
    if len(table.rows) != 118:
        raise ValueError("incomplete elemental inventory")
    present = 0
    for index, (z, symbol, name, weight, _) in enumerate(table.rows, 1):
        if index != int(z) or ATOMIC_NUMBER[symbol] != index:
            raise ValueError("wrong row or symbol")
        card = formula_card.read(symbol)
        if card["names"] != {symbol: name} or card["atoms"] != {symbol: 1}:
            raise ValueError("wrong name or count")
        mass = card["molar_mass_g_mol"]
        if weight == "—":
            if mass is not None:
                raise ValueError("unsupported mass")
        else:
            present += 1
            expected = Decimal(weight.partition("±")[0].strip())
            if Decimal(str(mass)) != expected:
                raise ValueError("wrong standard weight")
            # Second test per known weight, with a group and independently summed H.
            added = formula_card.read(f"({symbol}H2)3")
            if Decimal(str(added["molar_mass_g_mol"])) != 3 * expected + Decimal("6.048"):
                raise ValueError("wrong additive formula weight")
    print("document", SHA256)
    print("reader", formula_card.source())
    print("rows", len(table.rows), "standard", present, "without weight", len(table.rows) - present)
    print("verified grouped examples", present)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=Path)
    args = parser.parse_args()
    with args.table.open("rb") as source:
        inspect(source)
    try:
        inspect(io.BytesIO(args.table.read_bytes() + b"x"))
    except ValueError as exc:
        print("one byte appended, rejected", exc)
    else:
        raise ValueError("altered source passed")
