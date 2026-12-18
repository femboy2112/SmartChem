# Three experiments you can pick up halfway through

[Start the Playground](../README.md) and choose **Open file** at the
bottom of the page. In the source folder, open
`docs/research/vitriol/playground/examples` and pick a JSON file.
You can change what happens next. **Save file** gives you a new copy.

### Where did the sugar go?

Open [glasses.json](glasses.json). Someone warmed the glass, cooled it,
then poured off the liquid. Why does the display say zero crystals?
Choose **Switch glasses**. The 24.75 g of crystals are still there.
Choose **Keep for comparison**. Add 10 g of water to the crystals,
then **Mix back**. How much is solid now? The model gives 5.7 g.
Reopen the original and try adding twice as much water instead.

### Can a formula tell you what you found?

Open [atoms.json](atoms.json). This formula has six carbon atoms,
twelve hydrogen atoms and six oxygen atoms. Glucose and fructose
share those counts. The card can add up an approximate molar mass.
It cannot tell those structures apart. Compare a lookup for
`CH3COOH` with `CH3CoOH`. One small letter changes the elements.

### Who else takes part?

Open [partners.json](partners.json). Follow the links from acetic acid
through hydronium to carbonic acid. **My path** shows what else the
two steps require and what is left. Can you find the same inputs by
asking **What leads to it?** from the opposite end? The atom map checks
the drawings. Time, yield and physical feasibility are unknown.

---

These are model outputs and formal records. They contain no executable
experiment instructions. A trusted, separately held pin is needed to
detect substitution with another valid record. Keep your source version
when saving experiments.

[File hashes, record pins and replay checks](examples.txt) ·
[Browser requests](examples-http.log) · [Check script](check.py)

Verified with the editable source installation at
c08cc116722c2f9f5e5c110f5dfc9ad8e1a28671. The script is a developer
check, separate from opening a JSON file. It compares Python output,
CLI execution and pinned replay, starts the real server on loopback
and verifies both execution modes in Chromium, including changing the
second glass. From the same source tree with the example folder present,
CPython 3.12, Linux pidfds, Playwright and Chromium installed, run

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m docs.research.vitriol.playground.examples.check
```

The optional `--generate` switch creates files only if absent.

The earlier files remain [with their original source](https://github.com/femboy2112/SmartChem/tree/1eaf2a41c524b81d8e6e5caa5e7ada656055d7c4/docs/research/vitriol/playground/examples).
The [comparison](../../checks/ii/refresh/starter-diff.log) lists every changed field. Use a matching checkout to replay a saved record.
