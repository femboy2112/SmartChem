# What can a formula tell me?

Type **Ca(OH)₂**. The 2 following the parentheses applies to both
oxygen and hydrogen, so one formula unit contains one calcium, two
oxygen and two hydrogen atoms. The estimated molar mass is 74.092 g/mol.
Try **CO** beside **Co**. The capital O adds an oxygen atom to carbon.
The lowercase o makes a single cobalt symbol.

A formula can leave the molecule ambiguous. For example, glucose and
fructose both have the counts C₆H₁₂O₆. The reader reports only the
written atom inventory and an approximate standard molar mass. It does
not infer structure, actual charge, existence, suitability, a synthesis
path or a physical model. A card gives no simulation permission.

## Supported input

[Reader](../../../../experiments/vitriol/formula_card.py) at
`812d3e0c8988028780db8018312b46448baa1143`. From the source checkout,

```python
from experiments.vitriol import formula_card

print(formula_card.read("Ca(OH)₂"))
print(formula_card.source())
```

Only ordinary element symbols, integer atom counts and round parentheses
are admitted. Use uppercase first letters, lowercase second letters and
either ASCII or subscript digits per count. A few outer ASCII spaces
are trimmed. The formula field keeps groups and folds subscripts into
digits. The limits are 80 input characters, four levels of grouping and
9,999 total written atoms. Zero counts, leading zeros, coefficients,
explicit charge and isotope syntax, D and T aliases, unsupported elements,
adduct separators, spaces inside a formula and mixtures with punctuation
return `None`. Parenthesized Roman numerals are refused to avoid
mistaking oxidation states for elements. Plain digits after a symbol
are counts. A label such as C13 is read as thirteen carbon atoms. Omitted
charge, isotope or mixture annotations cannot be recovered from the text.

The [existing parser](../../../../smartchem/formula_expr.py#L572)
supplies the counts. The [mass function](../../../../smartchem/experiment/units.py#L112)
uses the repository's [abridged standard atomic weights](../../../../smartchem/data/periodic_table.py#L112).
If any symbol lacks a standard atomic weight, the mass is `None`.
Rounding to at most four fractional digits removes binary addition
artifacts at the resolution of this table. Even a precise-looking sum
is an estimate, since samples vary in isotopic composition.

## Checks

[Source](https://ciaaw.org/abridged-atomic-weights.htm) is the CIAAW
*Abridged Standard Atomic Weights 2024* table, id `mytable`, columns
Z, Symbol, Element and Abridged Standard Atomic Weight. Two HTTP
retrievals yielded the same 18,489-byte HTML document with SHA-256
`f9e9554471749c55a624aec55151922470a7f4104c62811eb194fed9731b907d`.
The symbols and English names in the reader are from this table. Reading
a card needs no network access. The source digest covers the names and
code, the parser, decompiler, contracts, mass function and periodic data.

The independent [table parser](probe.py) checked all 118 names and
atomic numbers, the 84 standard weights, all 34 unavailable weights,
and 84 grouped calculations using decimal reference arithmetic. It
rejected a one-byte extension of the document. This checks one source
family by two implementations. The two retrievals do not supply
independent measured evidence.

[Initial missing module](red.txt), [CPython 3.10.22 and 3.12.14 results](tests.txt),
[3.10 probe](probe-10.txt), [3.12 probe](probe-12.txt). Each test run
passed 236 cases including 86 [formula card cases](../../../../experiments/sandbox_foundation/tests/test_vii_formula_card.py).
Independent count controls include 64 nested expressions expanded
directly as strings. Decimal sums compare against the returned numbers.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pytest -q -p no:cacheprovider -rs --tb=short experiments/sandbox_foundation/tests/test_vii_formula_card.py tests/test_{formula_expr,units,units_audit}.py
curl -fsSL https://ciaaw.org/abridged-atomic-weights.htm -o table.html
python -m docs.research.vitriol.formula-card.probe table.html
```

A changed page requires a fresh review before updating the pin.
