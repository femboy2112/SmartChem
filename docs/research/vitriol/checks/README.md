# Reproduce a hosted check

Use the GitHub CLI authenticated for read access. Choose the exact head,
workflow, event, branch and run ID before checking the result. The script
records the latest attempt of that specific run. The following commands
reproduce the charter check and the coordination candidate's science check.

```bash
cd docs/research/vitriol/checks
python -m pytest -q test_hosted.py
python hosted.py ci 50040972847 2dc92a849aada783fc09d9bc04a373dd0c9d3e4c pull_request docs/operation-vitriol-2.0
python hosted.py science 50048312718 e53a3e4c7c01f2d900f6646f562d17fd9e1e36c6 pull_request vitriol/v0-oracle
```

Exit zero requires the expected repository, workflow, branch, event and
head SHA, a successful run and complete attempts, exact job names and
multiplicity, and successful named steps. The expected steps come from
`.github/workflows/ci.yml` and `.github/workflows/science.yml` at
`b4209dd4e2e71fa907e9037be2da56263d3ff11c`. Manual CI additionally requires
the geometry check. Science requires the manifest comparison on PRs.
The [three tests](test_hosted.py) exercise missing and duplicate entries,
incorrect heads, stale attempts, skipped checks and event-specific conditions.

**Scope.** This reads GitHub metadata. A PR run reports the source head but
normally executes a test merge. Confirm the checkout in the job log. Inspect
the scientific receipt and test-level skips separately. Recheck the current
PR head, base, governance, reviews and required checks immediately before a
merge. Confirm push CI and science against the merged SHA before making a
release decision. A run can subsequently be superseded or rerun.

Local science logs retain four numeric differentiation warnings on the
open-calcite steady-state control. The local script records database checks,
test counts and execution environment. It excludes the separate hosted
manifest and deliberate red controls.
