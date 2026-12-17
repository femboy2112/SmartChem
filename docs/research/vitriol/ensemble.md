# Portable experiment series

## Acceptance conditions frozen before execution

Run one to sixteen ordered specifications from the closed laboratory registry.
Preserve duplicates and every observation. Every completed member must match
the standalone run byte for byte. A prefix is incomplete. Limit new work in
whole members. A cancelled or failed member must leave the last committed
prefix usable. On a single writer's filesystem, move the completed files
and a separately retained digest to another directory. Resuming the copy
must produce the same final checkpoint and results as a continuous run.
Require a full replay operation independently of fast resume.

Reject a changed plan including its unseen tail, modified or missing
committed data, a stale external checkpoint pin, wrong runtime or changed
scientific implementation before doing further work. Reject false completion
and rehashed outputs. A user with only files and no trusted pin can issue
a new run from the plan. Local filesystems and trusted installations are
assumed. Do not infer authorship, agreement between machines, physical
validity or behavior under power loss from these checks.

## Run a series on a laptop or a private CPU worker

Use a source checkout containing this module and the [laboratory environment](../../../experiments/vitriol/README.md).
This command emits one plan containing the three examples. You may edit the
specifications before starting. The plan freezes the order and contents of
every experiment, including those still waiting to run.

```bash
python -m experiments.vitriol.ensemble example > plan.json
python -m experiments.vitriol.ensemble start plan.json trials --limit 1 > first.json
pin=$(python -c 'import json; print(json.load(open("first.json"))["pin"])')
python -m experiments.vitriol.ensemble resume plan.json trials --pin "$pin" > final.json
pin=$(python -c 'import json; print(json.load(open("final.json"))["pin"])')
python -m experiments.vitriol.ensemble verify plan.json trials --pin "$pin" > checked.json
cmp final.json checked.json
```

Python callers can use `example()`, `start(plan, directory, limit=1)`,
`resume(plan, directory, pin=first["pin"])` and
`verify(plan, directory, pin=final["pin"])` in the same module. A successful
partial verification returns `complete: false`. The flag describes the plan,
independently of integration error, model fidelity or empirical validation.
Each numbered file is a full laboratory record. Import one in the browser
or use the standalone replay command. Inspect unrounded data in the record.

Keep progress digests outside the result directory. The CLI prints a pin to
standard error after each committed checkpoint. Python accepts a
`notify(completed, pin)` callback. To pause, supply a limit of 1–16 **new**
members or interrupt the process. A stopped member restarts from its own
input. To change machines, stop the writer, copy the plan and directory to
the same trusted source and versions and transfer the latest trusted digest
separately. Run the same resume command there. No upload or cloud account is
built in. For returned untrusted data, compare the plan to your retained
original and run full verification in your own trusted installation. A
digest supplied by the same party as the results does not authenticate them.
If a pin was lost during interruption, replay every committed record before
trusting a locally recovered pin. Preserve the original files.

### Storage and trust

The plan and each member use the same one-MiB bounded JSON reader as the
workbench. Members execute sequentially in the same supervised processes.
The Linux limits apply to each child. There is no cumulative CPU cap.
The reader rejects missing, oversized and symbolic-link member files.
The single writer needs a private local directory on a filesystem supporting
hard links and atomic replacement. Avoid concurrent writers and live edits.
A record is linked into place before replacing the checkpoint. A stranded
uncommitted record counts for no work. The runner recomputes it before
accepting identical content and refuses a conflicting file. Temporary files
left by abrupt termination have no authority. Power-loss durability and
hostile concurrent filesystem changes have not been established.

The checkpoint contains the plan hash, source and worker hashes, declared
runtime, ordered hashes of the complete canonical records and progress.
The pin covers canonical JSON excluding its own field. Every resume checks
the whole prefix and its binding to the plan. It skips recomputing prior
science only on the strength of the separately retained trusted pin. Full
verification reruns each committed member. It does not advance the series.
Different machines with the same version numbers may produce different
floating-point results. Replay then refuses the mismatch. No approximate
fallback, silently dropped member or scientific verdict is produced.

See also the [research compatibility and migration rules](simulation-compatibility.md).

## Observations

[External prefix controls](series/red.txt) at
`3f1bea79172ef28f676fd7a811d27121a9f48232` first failed to import the
missing module. The [loaded lab test](series/drift.txt) also detected that
a notebook could produce records with the hash of subsequently edited disk
files. The series and lab guard at
`cad99df4b763d31354fe2aecd0f31ff2c196f299` passed 79 tests on
[3.12](series/312.txt) and [3.10](series/310.txt) without skips. Both
include the lab's earlier controls. Reproduce with the following commands.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pytest -q -rs experiments/sandbox_foundation/tests/test_vitriol_*.py
bash docs/research/vitriol/series/reproduce.sh
```

[Three-member CLI result](series/roundtrip.txt) records identical full runs,
one-member stop plus copy and resume, and replay. All records and the
checkpoint compared byte for byte. The first member matched standalone
execution after accounting for the CLI's trailing newline.
The copy was on the same Linux host. No remote execution or power failure
was tested.

The formal compiler had the [same stale file problem](series/marked-red.txt).
The [116 tests](series/marked.txt) in the [marked dossier](marked.md) ran
with the new guard, committed at
`df5e8afa423a47101534995e741aaf8e375daf76`. The changed source pins apply
to new records. Replay old records on their original source. These checks
require a trusted interpreter with a clean import and unchanged runtime.
They cannot detect an attacker controlling the process.

## Aligned with the comparison workbench

At `34741e0db4cc441ae5207af4eda7685ad9091c7a`, 82 workbench and series
tests passed on both [3.10](series/series161-310.txt) and
[3.12](series/series161-312.txt). The drift checks for the lab and the
marked provider are now in the parent branches. Each still requires a
trusted clean process. Run the tests with
`python -m pytest -q --tb=short experiments/sandbox_foundation/tests/test_vitriol*.py`.

An unpacked archive stopped at [the script's Git query](series/zip-missing-head.txt)
before any simulation. At `a1fa40f5cbe5d0a0c4795863b834835d82bf1119`
the script reports a kernel hash and identifies a missing Git revision.
An earlier [interrupted invocation](series/live-script-interruption.txt)
was still reading the script while it was being edited and failed in
the shell. It is excluded. On the fixed checkout, the
[complete rerun](series/series161-checked.txt) matched the uninterrupted
run, copied prefix, verified resume and standalone exchange bytes.
Different branches containing additional scientific modules can have
different source and checkpoint digests even for the same plan.
