# Recover an interrupted experiment series

O3/O4 research on a private Linux filesystem. Use the
[workbench checkout and Python environment](../../../../experiments/vitriol/README.md).
The code lives in [ensemble.py](../../../../experiments/vitriol/ensemble.py)
and [journal.py](../../../../experiments/vitriol/journal.py).

## Work one experiment at a time

Save a trusted copy of the plan and progress pins **outside** the run
directory. Keep the newest pin. Changing the order, any experiment,
the implementation or the declared runtime changes the commitment.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
series() { python -m experiments.vitriol.ensemble "$@"; }
pin() { python -c 'import json, sys; print(json.load(sys.stdin)["pin"])' < "$1"; }
python -m experiments.vitriol demo 3 > calcite.json
python -m experiments.vitriol demo 1 | series compose - calcite.json > plan.json
series anchor plan.json > initial.json
series start - trials --pin "$(pin initial.json)" --limit 1 < plan.json > first.json
series resume plan.json trials --pin "$(pin first.json)" --limit 1 > final.json
series verify plan.json trials --pin "$(pin final.json)" > checked.json
cmp final.json checked.json
```

Every committed prefix emits its count and pin to stderr. If the second
command doing work died before you received its new pin, recover using
the one you last saved. For example, with the first experiment confirmed,

```bash
series recover plan.json trials --pin "$(pin first.json)" > recovered.json
series resume plan.json trials --pin "$(pin recovered.json)" --limit 1 > continued.json
```

For the same operations in Python,

```python
from threading import Event
from experiments.vitriol import ensemble

with open("plan.json", "rb") as stream:
    plan = ensemble.read_plan(stream)
stop = Event()
anchor = ensemble.initial_pin(plan)
first = ensemble.start(plan, "python-trials", pin=anchor, limit=1,
                       cancelled=stop.is_set, notify=lambda n, pin: print(n, pin, flush=True))
replayed = ensemble.recover(plan, "python-trials", pin=first["pin"], cancelled=stop.is_set)
final = ensemble.resume(plan, "python-trials", pin=replayed["pin"], cancelled=stop.is_set)
assert ensemble.verify(plan, "python-trials", pin=final["pin"]) == final
```

Use `ensemble.compose(spec1, spec2, ...)` with in-memory specifications.
Only 1–16 admitted `vitriol/1` experiments enter a `vitriol-ensemble/1`
plan. The whole plan, including its unseen tail, passes the same
`core.compile_spec` checks before starting. A spatial `vitriol-field/1`
specification requires its own execution path. Every CLI plan argument
accepts `-` for stdin. Composition permits one stdin operand, at most
one MiB combined raw input and a one-MiB canonical plan.

## What each operation trusts

- **Start** creates a new owner-only directory. Its optional pin checks
  the precomputed empty prefix. A retained anchor permits recovery even
  if initialization stopped before the first notification.
- **Resume** requires a trusted external pin of the current pointer. It
  checks all previous canonical files, their order, digests, runtime
  and sources. It runs only new experiments. An incomplete prefix uses
  `complete=false`. A full prefix performs zero solver calls.
- **Verify** requires the current pin and re-executes the entire committed
  prefix without modifying it. A matching digest alone cannot establish
  authorship, physical validity or agreement with measurements.
- **Recover** accepts an independently retained pin from the same history,
  then re-executes every member it would trust. A missing pointer can be
  rebuilt from a contiguous journal. A malformed or contradictory pointer
  fails closed. An older pin protects only through that position. It
  cannot detect deletion of all later progress. With no trusted plan and
  pin, preserve the files and create a new run.
- **Cancel** by setting the event from the caller or pressing Ctrl-C.
  Cooperative cancellation is checked between members, while the child
  runs, and before publication. The supervisor kills and reaps a cancelled
  child. A publication already in progress can finish. Use recovery after
  interruption. The `--limit` budget applies to new members, independently
  of replay. Full verification or recovery can run up to sixteen workers
  sequentially. Each Linux child retains the 60 s wall, 50 s CPU and 2 GiB
  virtual address-space limits and one numerical thread. The caller and
  cumulative series have no hard CPU cap.

## Storage invariant

The new `vitriol-checkpoint/2` includes the complete ordered member
digest list, plan digest, kernel and worker sources including the journal,
Python, NumPy, SciPy and SmartChem versions. The checkpoint pin is the
SHA-256 digest of canonical content excluding the pin field. To cover
shared dispatch without importing additional modules, the journal binds
every top-level Python file under `experiments/vitriol`. Even adding or
editing a local helper there can invalidate a checkpoint. Individual
scientific records retain the existing wire. Preserve old `vitriol-checkpoint/1`
runs and verify them at their original source and runtime. Start a separate
series from the retained plan for the new journal. Never relabel a pin.

The initial empty prefix follows a sync of the new directory's parent.
For member *i*, synchronize and install the complete numbered file,
then `prefix-NNNN.json` for *i*, then `checkpoint.json`. Each installation
syncs file data before linking or renaming and syncs the directory before
proceeding. Notification comes last. The previous prefix already exists
before each step. Under ordered durable sync and atomic rename, seeing
a new pointer therefore implies that the records it names were installed
first. An old pointer leaves at most one prepared neighbor. Resume
recomputes that experiment and requires the same bytes before advancing.
A sync error leaves durability uncertain. Retain the previous trusted
pin and investigate storage errors before recovery.

The directory admits sixteen one-MiB members, seventeen 16-KiB prefix
files, one 16-KiB pointer and one reserved one-MiB `.pending` file at
most. Only this reserved working name can be discarded after validation.
If no journal marker exists yet, recovery requires this file's bytes
to be an exact prefix of the expected initial write.
An interrupted link can temporarily give one file both names. Other hard
links, symlinks, unexpected entries and nonregular files are refused.
Restart synchronizes a validated copy before appending. Stop all writers
before copying. Assume a trusted parent path, a private directory and
cooperating writers. Advisory locks cannot prevent concurrent malicious
file edits. Use a local filesystem
supporting atomic rename, hard links, directory sync and `flock`.

## Trial and scope

Tested implementation revision
`ead2cf342c133c7586015559dbcd08ec0bc9ea17` passed all 135 affected
checks on both [CPython 3.12.14](tests-3.12.14.txt) and
[CPython 3.10.22](tests-3.10.22.txt), without skips. The
[three-demo trial](series.txt) exercises a planned one-member stop,
copy, resume, replay and uninterrupted comparison. These are local
workbench checks. Hosted CI, target laptop and cross-host replay remain
independent obligations.

[Prior commitments](SCOPE.md) were frozen at
`10a361b3e1c9afe8d864b29527c77901e6c0f30d` against
`8f4829744fd1d3546e5acf660743e48c37957d83`. Ten controls initially
failed. Journal implementation `0225d9501ea76b54747cc63b9d39f37297fd5d06`
also synchronizes copied files on adoption. The temporary-write kill
trigger was narrowed to the actual working file so it cannot fire during
adoption. Nine additional CLI controls at
`60ed4780677eadf0847d074ad09803c956bedf28` failed before the CLI
implementation. The first CLI implementation is
`f60d2554651db761ab4172f147a48c30697fcdf7`.

The SIGKILL trials stop a separate writer just after working-file sync,
member link, prefix link or pointer replacement. The fourth uses a
supervised run. The first three inject a previously computed member.
Recovery executes real workers. All four final directories match the
uninterrupted reference byte for byte. An additional filesystem model
restores each of eight synchronized directory images with deterministic
worker responses. It models loss of subsequent changes. No hardware
power interruption or independent machine was tested.

The [compatibility trial](compatibility.txt) replayed an original v1
checkpoint at its old revision. The new reader rejected it unchanged.
Fresh runs produced byte-identical members at equal scientific sources.
CPython 3.10.22 rejected a 3.12.14 checkpoint without mutation. Its
original runtime recovered a local copy. Both runtimes ran on the same
host. Matching version strings do not prove equivalent numerical hardware
or native libraries. Preserve the original if replay differs.

### One-member timing

[Raw profile](profile.json) and [measurement code](measure.py) use a
two-step carbonate exchange under CPython 3.12.14 on shared Linux x86-64.
All six trials produced identical files. Each used one run worker, zero
for a complete trusted resume and one full replay. The fresh process took
4.731 s including interpreter startup, imports and the entire sequence.
The second coordinator repeated the sequence five times with a new
directory and fresh workers each time. The warm p95 is the nearest-rank
maximum of five. File caches were uncontrolled.

| Operation | First trial (s) | Warm median (s) | Warm p95 (s) |
|---|---:|---:|---:|
| Start | 2.154 | 3.618 | 3.629 |
| Complete trusted resume | 0.062 | 0.079 | 0.123 |
| Recover by replay | 1.627 | 3.002 | 3.976 |

Peak coordinator and worker RSS reached 88,424 and 89,108 KiB respectively.
Linux `getrusage` reports cumulative peaks separately. Simultaneous
whole-system memory was unmeasured. Files occupied 30,229 logical bytes and 40,960
allocated bytes excluding directory metadata. Samples include per-operation
coordinator and child CPU seconds. This host was shared with other test
jobs. Laptop, thermal, swap and cross-host performance remain unmeasured.
No speedup, physical qualification or release milestone follows.

### Reproduction

Use a clean checkout with the versions in the test transcripts.
Run the pytest command under each target interpreter. The compatibility
script additionally requires the original revision in local Git history
and a second installed runtime. Run the mutation challenge on a clean
checkout. It copies source into temporary directories and changes one
condition at a time. Each intervention must turn its selected test red.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
d=docs/research/vitriol/recovery
python -m pytest -vv -rs --tb=short -p no:cacheprovider \
  experiments/sandbox_foundation/tests/test_vitriol*.py \
  experiments/sandbox_foundation/tests/test_vii_restart*.py
bash docs/research/vitriol/series/reproduce.sh
bash "$d/compatibility.sh" /path/to/second/python
PYTHONPATH=. python "$d/measure.py"
python -u "$d/mutations.py"
```

[Raw challenge transcripts](challenges.json) include the original failures,
commands, exit codes and SHA-256 hashes. Concatenate the strings in each
`stdout_stderr` array without separators to recover the exact output.
The six controls passed on intact code and failed individually when
[the mutations](mutations.py) removed a directory sync, bypassed replay
of rehashed false evidence, ignored the retained pin, disconnected worker
cancellation, collapsed equal experiment positions or discarded an
unrelated working file.

### Changes after the original controls

The initial suites each passed 125 tests without skips. Commit
`cfe033e67065a1a055accef49c3dee84db2a3c73` preserves both transcripts
and the first timing trial, including its 7.155 s warm recovery maximum.
The [guide trial](guide.txt) compared complete CLI and Python directories
and recovered a missed notification at the first CLI revision.

At `7653c9635b214b379059d0697b874374c3913894` an unrelated private
directory containing only a file named `.pending` could be mistaken for
a torn initialization. The correction at
`d52b6b3a48a5b101d2e78ab4557be5aa80b6268b` passed five cuts of the
actual first write and preserved unrelated contents. This supersedes
the earlier simulation of arbitrary scratch bytes before the first marker.
Commit `2d77b13277318b203322a68b5f89e871695bad3a` retains both 130-test
transcripts and the repeat timing trial for that correction.

At `43ec94f42fc9a0cea2dc99bcb2f377405ab9c65f` five new controls showed
that introducing shared dispatch modules could leave the checkpoint pin
unchanged. A worker can delegate a conventional `vitriol/1` plan through
such a module. The final package commitment covers adding, editing and
removing these dependencies, including `world.py` when present. The
[projected integration trial](dispatch-overlay.txt) used a temporary
archive of `c2f7ad54c94e103e4b80a0341604ac2b9abc6fed` with the two
recovery modules and three test files listed by digest in the transcript.
All eight selected tests passed. This is a local combination check only.

**Remaining discriminator.** On a second independently identified Linux
host install the exact same source and runtime, transfer a stopped run
and original plan, retain the latest pin through a separate trusted
channel, and verify locally. Resume there and compare every file with an
uninterrupted reference. Record environment, hosts, source and digest
coordinates and any incompatibility. Never replace a mismatching result
or weaken byte identity to make transfer appear successful.
