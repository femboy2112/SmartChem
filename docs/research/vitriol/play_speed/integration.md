# Scope of the optional Linux runner

Start at #210, 68aeb4697db568dd34ea204b42cbfc2cda24e308. Measure real
loopback requests and run the same Chromium challenge as the direct
server. Neither the HTTP handler nor a numerical thread pool may fork.
Only a dedicated single-threaded process may reuse imports. Each request
must have its own limited child. No retained experiment, user-controlled
worker name, Python object deserialization or new listening socket.
Default, other operations, externally pinned execution and CLI records
remain on the direct path. Preserve the one-job bound.

Require exact bytes on canonical requests for all six operations and
equal errors on malformed, duplicate, excessive and rehashed inputs.
Challenge stale sources, cancellation, timeout, missing supervisor and
a subsequent known request. Refuse a failed calculation. Retain direct
execution as the fallback for subsequent requests. Compare cold startup
and repeat median, tail, CPU and memory, including the idle process.
Keep acceleration opt-in even if a limited throughput comparison wins.
Do not change record pins or transfer a journal to a different checkout.
