# Local declaration latency

On 6a5ec6593b528e621a8dbd223b45414d32fcfaf1 the default server generates
only five built-in example or catalog responses locally. No arbitrary
input, execution, compiler graph, replay or solver result enters that
path. Each declaration is regenerated on demand. The supervised worker
remains available via `LabServer(port, local_declarations=False)`.

[Criteria](criteria.md) · [previous failure](baseline.txt) ·
[focused tests](catalog-trial.txt) · [timings and hashes](catalog-timing.json)
· [loopback log](catalog-profile.log)

Six alternating requests per mode and path had identical bodies across
both modes. These are elapsed milliseconds for the five repeats after
the first pair. The p95 estimate with five repeats is just their maximum.

| GET /api/ | Worker median | Local median | Worker p95 | Local p95 |
|---|---:|---:|---:|---:|
| demos | 1810.941 | 1.958 | 5484.230 | 8.686 |
| world-catalog | 1930.872 | 2.788 | 2868.040 | 3.171 |
| field-example | 3386.911 | 1.665 | 5942.248 | 16.142 |
| field-aqueous | 1926.773 | 1.667 | 2396.370 | 3.672 |
| thermal-example | 2783.845 | 1.680 | 3964.204 | 8.332 |

The first local demos request took 379.4 ms. On this shared Linux host
the parent and largest child each reported a peak of 87,108 KiB. Those
high-water marks cannot establish total memory savings. The process
was warm for later paths. This short benchmark measures only listing
examples and includes loopback overhead and host contention.

Reproduce on Python 3.12 from the pinned checkout with
`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m docs.research.vitriol.catalog.profile`.
