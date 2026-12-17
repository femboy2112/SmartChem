# Simulation compatibility and migration

This draft applies to the source workbench. The released [1.x contract](../../../COMPATIBILITY.md)
continues to govern its existing package, CLI and machine artifacts. No
research receipt has 1.x route authority. A formal compiler witness cannot
supply a physical model or a phase assignment.

| Object | Authority at this revision | Change policy |
|---|---|---|
| `vitriol/1` | Complete ordered inventory and phases, fixed units, one registered world, model, volumes, schedule, temperature and scheme | No silent fields or unit conversions. Use a new schema for changed semantics, mandatory fields or defaults. Unknown schema or model is refused. |
| `vitriol-receipt/1` | The entire canonical record, including input, both faces of stage changes, diagnostics, versions, source and refined run identity | Require exact replay and an external pin to assert the same experiment. A change in solver, sources or versions can invalidate replay at the same schema. |
| `vitriol-ensemble/1` | One ordered list of full inputs | A reordered, extended or edited list starts a new series, even when completed members happen to coincide. |
| `vitriol-checkpoint/1` | One consecutive prefix of that plan | Retain the separately recorded digest. Recompute on any change of source or runtime. Count duplicates and retain all member files. |

The laboratory canonical writer emits sorted, compact ASCII JSON. Identity
is computed over the parsed representation. Whitespace and object order
can change. Array order matters. Equivalent float spellings can parse to
the same binary64 value. The distinction between integer and float JSON
representations can affect pins. Nonfinite numbers, nonzero values that
underflow to zero and duplicate fields are refused. A recorded decimal
does not assert measurement precision.

## Moving an experiment across revisions

1. Retain original data, the complete source revision, dependency versions
   and independently saved pins. Use a clean installation. Avoid live edits,
   stale bytecode and runtime patches. Verify the old record in its original
   environment. Never repair a broken replay by rewriting its pin.
2. Extract the input alone from an already verified file. For example,
   `python -c 'import json; print(json.load(open("verified.json"))["spec"]["world"])'`
   identifies the old world. Review the full input, especially units, basis,
   schedule faces, boundary flags and models before reusing it.
3. For unchanged input semantics, derive a separate request and execute it
   as a new experiment. Keep both original and replacement pins. A rejected
   schema needs a reviewed conversion and explicit loss record. This preview
   provides no conversion for other schemas.
4. Compare inputs and outputs separately. Compare frames by stage and time,
   respecting both sides of each switch. Include the conservation ledger,
   solver estimate and unknown parameters. Equal sampled values on a finite
   case establish no wider equivalence.

```bash
python -c 'import json; print(json.dumps(json.load(open("verified.json"))["spec"], allow_nan=False))' > migrated-input.json
python -m experiments.vitriol run migrated-input.json > new-experiment.json
```

The `verified.json` in this example must be the trusted replay output,
never unchecked input. Prior registry entries, measurement holds and
scientific decisions belong to their exact source and do not migrate.
This draft guarantees no compatibility period or supported distribution.
Stable review still needs a released schema, reference migration corpus,
independent environment tests and user-facing acceptance.
