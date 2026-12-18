# Run the actual Playground download

[Source ZIP](https://github.com/femboy2112/SmartChem/archive/b32332f6b1a4e4de4b99b27a47f5af5d691456f1.zip)
at b32332f6b1a4e4de4b99b27a47f5af5d691456f1, Linux x86-64 and Python 3.12.
From the extracted folder run `bash play.sh` and open
[Simple mode](http://127.0.0.1:8765/play). Try **Explore paths** or
use the [starter files](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/playground/examples/README.md).
The experimental code is in the source tree. Stable 1.x wheels omit it.

## From the public link

The [download](public-b32332f.log) and the [local Git archive](SmartChem-lab-b32332f.sha256)
have different ZIP headers and path prefixes. [All 3,088 files](download-check.log)
matched by relative path and SHA-256 of their full uncompressed contents.
The [check](download-check.py) then launched the downloaded copy in a
temporary directory with the real Linux terminal command. A phone-width
Chromium window heated the glass and switched to Explore paths. After
SIGINT, a second launch succeeded with pip index, cache and search
locations disabled. [Local launch](launch-b32332f.log) repeated the two
runs in an extracted directory with spaces in its name. No network
isolation or arbitrary platform support is claimed.

From the research checkout with Playwright and Chromium installed, use an
unused port 8765. The check script must come from the reviewed evidence
tree. A trusted local Git revision supplies the expected contents.

```bash
ref=b32332f6b1a4e4de4b99b27a47f5af5d691456f1
d=docs/research/vitriol/checks/ii/install/b32332f
git archive -o SmartChem-lab-b32332f.zip "$ref"
curl -Lf "https://github.com/femboy2112/SmartChem/archive/$ref.zip" -o public-b32332f.zip
PYTHONPATH=. python "$d/download-check.py" SmartChem-lab-b32332f.zip public-b32332f.zip
git diff --exit-code d0a0e17 "$ref" -- smartchem experiments tests scripts play.sh pyproject.toml
```

## Responsiveness

[13 paired requests](loopback-b32332f.json) · [HTTP](loopback-b32332f.log) ·
[method, limits and previous runs](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/play_speed/loopback.md).
The [probe](https://github.com/femboy2112/SmartChem/blob/30345bd737ae02ca76cb5b42cf52c58d9ad7947c/docs/research/vitriol/play_speed/http_probe.py) required exact returned
bytes and recorded the operation order. One logical CPU was selected
while tests were running on the cloud VM. No exclusive reservation.
Timing covers loopback HTTP and worker execution, excluding page rendering
and initial server construction. The first request includes helper startup.

| Observed milliseconds | Ordinary worker | Warm imports |
|---|---:|---:|
| First sugar request | 1,460 | 1,357 |
| Six repeats, median | 1,573 | 21 |
| Six repeats, maximum | 1,815 | 24 |
| First material search | 3,382 | 2,166 |
| Path replay | 4,893 | 1,041 |

The optional helper retained 89,476 KiB RSS at idle. The direct child's
largest sample was 85,500 KiB. The warm sampler missed the short-lived
child entirely. Its peak is unknown. Neither value bounds total memory.
These are small finite samples on one busy machine. Keep the default
ordinary worker. To repeat with a permitted CPU index from the source
checkout at the stated revision, run

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
taskset -c 2 python -m docs.research.vitriol.play_speed.http_probe
```
