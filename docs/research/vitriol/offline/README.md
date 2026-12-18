# Run the research lab without an index connection

Use a trusted copy of the research source and a matching Linux wheel
cache. This recipe targets CPython 3.12 with venv and pip, Linux x86-64
with glibc 2.27 or later, and Bash. It deliberately excludes experimental
code from the installed 1.x distribution. Run from the extracted source
root. Keep that root and the environment separate from imported documents.

## Once on a connected computer

From a compatible Linux installation in the source root, create a new
cache directory. This downloads two pinned binary wheels, about 51 MB.

```bash
bash docs/research/vitriol/offline/setup.sh cache ../vitriol-wheels
```

Copy the trusted source and the cache to the offline machine, with
`vitriol-wheels` next to the source directory. Do not copy a live venv.
The cache should contain exactly two unmodified files. Pin the source
revision independently of any submitted experiment. Use an empty
destination for each installation.

## On the offline computer

```bash
bash docs/research/vitriol/offline/setup.sh install ../vitriol-wheels ../vitriol-env
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
../vitriol-env/bin/python -m experiments.vitriol serve
```

Open http://127.0.0.1:8765/create in a local browser on the combined
preview. The original workbench lives at http://127.0.0.1:8765/.
Use Ctrl+C to stop the server. The same Python runs the
[CLI and browser lab](../../../../experiments/vitriol/README.md).
A wheel or editable install of SmartChem itself is unnecessary for this
source mode. Keep the terminal in the trusted source root when starting
any worker. Do not run Python from an untrusted experiment directory.

## What was tested

[Controls](acceptance.md) on source 870a44f0abdb16f3d174865664fc69c8feb3fb62.
The first environment used a conventional editable install. The second
used only the two cached binary dependencies, pip with no index, no
dependency resolution and no package cache. The two environments share a
Linux host and CPython 3.12.14. This tests local installation without an
index, not network isolation, other platforms, cross-version replay,
research dependencies for the full science suite or a release artifact.
An alternate 3.12 executable can be selected with VITRIOL_PYTHON.

The [allowlist](runtime.txt) matches the [NumPy](numpy.json) and
[SciPy](scipy.json) wheel metadata, sizes and SHA-256 digests retrieved
from the respective PyPI project version JSON endpoints. SHA-256 checks
identity against these pins, without independent authorship verification.
No wheels are redistributed here.

[Download](cache.log), [initial install](offline.log) interrupted after
pip check and [restart](offline-replay.log). The first HTTP client omitted
the JSON media type and received the correct 415. The corrected
[probe](check.py) also checks the missing application header denial.
The final [fresh retest](check-full.log) at
98b837f21f04d176a1c6d8f461872473c2294233 includes the intended denials
for a missing wheel, an appended byte and an existing destination, then
the positive controls. CLI exchange and integrated transfer outputs
match their original bytes. The browser API exchange equals the CLI
exchange with the terminal newline removed. The [host script](final.sh)
records the original absolute paths and the independently saved record pin.
