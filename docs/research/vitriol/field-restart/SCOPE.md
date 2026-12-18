# S · switched tracer restart discriminator

Freeze baseline `47da18f6bdb84b6942ab9297e3a91d55cb52dc03` before scoring
the implementation. Only bounded `vitriol-field/1` tracer runs are in scope.
The existing XXV `run_reactive_grid(..., start=...)` checks exact frame
and ledger continuity at whole valve segments. Preserve those checks and
the public tracer receipt. No spatial validation or generic checkpoint claim.

* Preserve the entire exact saved trajectory including signed binary64
  inventories, ledgers, original request, stage cuts, source and runtime
  identity, the initial state and every segment handoff. Check both current
  request and prior prefix. Data-only checkpoint, separately retained pin
  from trusted execution, no callbacks or serialized Python objects in data.
* Require canonical **byte** equality against `field.run` and ordinary
  `field.replay`. Test lie, strang and monolithic. Use a three-stage
  switched scene with nonzero source, sink, solid release and localized
  conversion, plus a held-out fourth switch on the stock field example.
  Include two-sided frames, switch digests, grain remainders, balances,
  integrated reference transfers and numerical error evidence.
* Count integrations and their named stages independently. Trusted restart
  must skip every completed stage. No preliminary full trajectory. Compute
  the full independent numerical reference and rendering after integration
  completes. Explicit replay for an untrusted prefix may redo just that
  prefix. Report cost under those distinct contracts.
* Test cancellation before integration, after a stage and before publishing
  results, resumed cancellation, invalid budgets, incomplete progress and
  cross-process CLI restart. Corrupted or stale pins, mismatched future
  schedules, source or runtime drift, malformed JSON, altered prefix
  histories, ledger and handoff tampering must fail. A rehashed untrusted
  checkpoint must not become trusted without verification.
* Measure elapsed CPU and wall time, stage calls, peak process RSS and bytes
  in a representative three-stage warm run. Exact record equality and skipped
  integrations are the acceptance criteria. A timing difference cannot
  substitute for correctness. Interrupts inside one stage may lose that
  stage. No claim of cross-platform reproducibility or durable storage.
