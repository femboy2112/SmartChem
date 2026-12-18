# Signed transfer inspector

## Acceptance before implementation

At `83a6261dc71f6e31a0dd9685b0c3cb46325cc107` the Spatial page
has no field-transfers request. Its face inspector already presents sampled
flux and the full-stage reference. Preserve both.

Use the real loopback server, Chromium and the existing switched 3 × 2
fixture in `experiments/vitriol/field_e2e.py`. Require all of the following.

* Only request a diagnostic for a tracer record, on explicit action. Pass
  its original wire bytes. Require a successful history tied to the record
  and matching steps. A stale response must leave no attached result.
* On a selected face distinguish instantaneous mol/s, reconstructed signed
  net mol in the transport subflow ending at the sample and the full-stage
  unsplit reference in mol. Verify zeros at closed faces and a negative
  transfer against the indicated orientation. Show signed external ports,
  the dense comparison and the diagnostic scope.
* At the switched stage start show no inherited step, even at the preceding
  end time. Export exactly the server history, independently reproduce its
  bytes with the Python API, and clear it on a fork or replay.
* Preserve the original field record across cancellation or refusal of
  simultaneous reaction and transport. Hide the diagnostic for aqueous
  projections. Check desktop and phone widths for overflow.

These checks exercise presentation and record binding. They cannot
establish model accuracy, an integration error bound, gross throughput or
empirical agreement.
