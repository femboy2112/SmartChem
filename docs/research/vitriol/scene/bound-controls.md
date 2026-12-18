# Recorded inventory bound controls

These checks extend the [scene controls](scope.md). They apply to a separate,
optional bound for the completed tracer trajectory. Freeze this before adding
the check to the browser. The initial field editor at
`c824b4f109ba3dd73673a45d671a960e8d773f01` offers the sampled state discrepancy.

```bash
grep -F 'Check error bound' experiments/vitriol/web/field.html
```

The initial search returned exit 1. The corresponding server at
`385931bdebf54bf31c5a85ab6a961ea1750cecad` offers run and replay only.

* In Chromium execute a supported, switched tracer experiment. Request the
  optional check through the local worker using the exact exported record.
  Require an explicit status and scope. Show the worker's mol upper values
  for the run and current sample only when supported by the response.
  Preserve both sides of a switch. Compare to a separate call in Python.
* Download the exact certificate bytes. Keep this separate from the original
  record, which must stay byte-identical after the check.
* Show no optional action or inherited claim for the aqueous equilibrium
  models. Keep any refused, incomplete or cancelled check distinct from a
  verified bound. Clear stale claims when a different run becomes current.
* Never infer parameter, empirical, spatial truncation, face flux, pH or
  continuous-time guarantees from this inventory calculation.
