# S · restart a switched tracer run

This source-only interface can interrupt and resume a bounded
`vitriol-field/1` **tracer** experiment between complete valve stages.
The 2D field solver, reference law, units, observations and final receipt
are unchanged. Acetate equilibrium, thermal fields and other laws need
their own continuation contracts.

## Run from the checkout

Keep the source tree, Python environment and thread settings fixed. Use
the pin from a trusted process and keep it separately from saved files.
The CLI writes one JSON object to stdout. Here the shell saves each
completed call to a new file.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m experiments.vitriol field-example > field.json
python -m experiments.vitriol.field_restart start field.json > first.json

# In the trusted session, retain the SHA before handing the file elsewhere.
pin=$(python -c 'import json; print(json.load(open("first.json"))["sha256"])')
python -m experiments.vitriol.field_restart resume field.json first.json \
  --pin "$pin" > finished.json
python -c 'import json; print(json.load(open("finished.json"))["status"])'
```

Pass `--stages K` to start or resume for a quantum of 1–4 complete
stages. One stage is the default. Use `-` for a single input from stdin.
The output status is `PAUSED` when more work remains, or `COMPLETE`
with the normal field record in `record`. A malformed checkpoint,
mismatched pin or failed solve produces a nonzero exit and no progress
on stdout. Keep the last good file until its successor is safely stored.
A shell redirect can leave an empty or truncated file after interruption.
No journal, atomic write or power-loss recovery is provided here.

For a file from another party or a lost pin, verify it against your own
specification first. This operation deliberately re-integrates the saved
prefix, including the whole schedule if cancellation occurred just before
publication. Only a matching reconstruction returns `PREFIX_VERIFIED`
and a usable checkpoint digest.

```sh
python -m experiments.vitriol.field_restart verify field.json first.json
```

A checkpoint's self-reported digest is **insufficient** to authenticate
an imported experiment. Never use the importer's self-supplied pin as a
trusted identity. Verification against an externally chosen specification
establishes reproducibility under this source and runtime. It does not
establish authorship.

## Python

```python
from experiments.vitriol import core, field, field_restart as restart

spec = field.example()
part = restart.advance(spec)
assert part.status == "PAUSED" and part.record is None
pin = part.sha256
result = restart.advance(spec, checkpoint=part.checkpoint, expected_sha256=pin)
assert result.status == "COMPLETE"
# Optional full independent replay of the published record.
assert core.encode(field.replay(result.record)) == core.encode(result.record)
```

The optional zero-argument `cancelled` callback is polled before each
new segment, before final diagnostics and before publication. A true
value returns `CANCELLED`, with no record. There is no checkpoint if
nothing has run yet. A cancellation after final integration retains the
whole numerical prefix. Resuming it recomputes pending diagnostics and
publishes without integrating any more physical segments. A callback
cannot stop a BDF invocation mid-stage. A supervisor may kill the process
and use the last saved checkpoint. No partial computation is marked complete.

`dispatch(raw, expected_sha256=...)` accepts UTF-8 JSON with exactly
`spec`, `stages` and `checkpoint`. Start with null for the checkpoint.
The result has schema `vitriol-field-progress/1` and includes `status`,
`completed`, `total`, `checkpoint`, `sha256` and `record`.
`read_progress(raw, expected_sha256=...)` checks a resumable envelope.
With no independently trusted pin, call
`verify(spec, core.encode(progress["checkpoint"]))` before resuming.
Preserve JSON number types. Converting 1.0 to 1 changes request identity.
Raw imports reject excess decimal precision, duplicate keys, nonfinite
numbers and data over one MiB. Python objects already converted to float
cannot retain the original token.

## What is preserved

* The cursor embeds the full original declaration, including future
  valve positions. It binds the original source digest, restart adapter,
  Python, SmartChem, NumPy, SciPy, platform, endianness, selected numerical
  thread settings and solver tolerances. These checks are conservative.
  Matching version strings alone cannot ensure identity across BLAS builds
  or machines. Reuse within a fixed environment and replay on migrations.
* A chain of SHA-256 digests covers exact hexadecimal binary64 frame
  inventories and all stage ledger fields, including material change,
  external exchange, tolerance, residuals, positivity and minima. The
  separately retained pin covers canonical `core.encode(checkpoint)`
  bytes. The status envelope is validated separately. Stage names, time,
  coordinates and valve positions derive from the admitted declaration.
* Reconstructing the immutable XXV frames uses the same global step indices
  and originally sampled states. The original initial digest, all transition
  digests, model identity and component ledger closures are checked before
  continuation. Structural checks alone cannot rule out an altered
  nonterminal sample in a deliberately rehashed chain. This is why
  untrusted bytes require independent prefix replay.
* Each valve segment is its own existing BDF solve. The next solve's inputs
  are the exact last inventories, original model, numerical settings and
  next declared valve stage. There is no persistent integrator state
  across these physical segments. XXV receives the complete prefix as
  `start` and only the new segment as work. No synthetic boundary
  observations or inferred rates are introduced.
* On completion, `field._result` renders all frames and runs the independent
  affine reference over the entire integrated trajectory once. Future
  topology and full-run numerical evidence affect frame identity, so
  partial records are never published. The receipt labels are a local
  copy of the pinned `field.run` serializer because no public projection
  from a completed trajectory exists there. A changed `field.py` fails
  closed until those labels and output parity are reviewed.

[Acceptance controls](SCOPE.md) · [Evidence](EVIDENCE.md)
