# Declaration latency

On b3e3bed the browser launches a full scientific worker just to list
locally shipped input examples. Compare loopback GET /api/demos,
/api/world-catalog, /api/field-example, /api/field-aqueous and
/api/thermal-example. No user inputs, solver output or formal graph
may enter this path. Require literal response bytes, one-job limit,
host/origin rejection and the same solver refusal and cancellation behavior.
Alternate supervised and in-process delivery over the same inputs,
record first request after binding, five repeats, median and nearest-rank
p95. Keep single-thread BLAS. Measure parent peak and worker high-water RSS
separately. Require lower median per declaration without any change to
request/output, and preserve isolated worker fallback. No general simulation
speed claim. These are loopback requests with interpreter and OS caches,
not cold machine or end-to-end application startup measurements.
