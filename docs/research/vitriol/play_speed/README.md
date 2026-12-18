# What costs time when a glass changes?

An **offline Linux worker study** for [Simple mode](../playground/README.md).
The installed server still starts one interpreter per operation. This
experiment measures a narrower boundary inside each click, after the
input bytes are available and before HTTP delivery.

[Criteria](criteria.md) at 833aecc999199a739ca965ece93cb3a4abe5949a
follow Playground 7dcfbd497ea8fb669ba8efe9ff84e327495ae469. The
[probe](probe.py) alternates two paths using one parent and one child
at a time. The direct path calls the ordinary server.execute. The other
path starts with the trusted imports already in a single-threaded
parent. It forks a separate child, supplies the raw input through an
anonymous file, and runs the actual worker command-line entry point.
Each child exits after one record. The parent checks completion with a
Linux pidfd. Neither path caches a scientific result. They use different
output transports, so these times include that difference.

## Observed time per request

The short case changes the default glass to 50 °C in one step. All
times below are milliseconds on a shared Linux x86-64 host, CPython
3.12.14, one thread per listed numerical runtime. First means the
first measured request **after** the parent imports. Median and maximum
use the next six pairs in each run. These are small samples.
The [first receipt](trial.json) is from
4bb6eb1039a48e5fff366d90241acf53f23bf468 and the
[second receipt](recheck.json) from
47b7578c498595ed8cf8d7aa2ae1a2b74503b4ea. Both include script hashes.

| Trial | Parent imports | Path | First | Repeat median | Repeat maximum |
|---|---:|---|---:|---:|---:|
| First | 4426.02 | Direct | 2475.44 | 2378.14 | 4105.69 |
| First | shared | Forked | 17.77 | 16.83 | 46.96 |
| Second | 3570.77 | Direct | 4051.10 | 2333.96 | 5520.94 |
| Second | shared | Forked | 70.66 | 21.97 | 48.78 |

The second trial measures cumulative child CPU differences for each
request. Repeat medians were 1552.82 ms direct and 10.32 ms forked.
The single 24-addition case took 3608.27 ms and 69.58 ms wall time
respectively. A dedicated supervisor would incur its own preload cost.
For example, the first trial's 4426.02 ms parent import alone took
longer than that trial's first direct job. The measurements exclude
interpreter startup for the parent, browser rendering and any
interprocess link to a threaded server.

Parent peak RSS was 87,892 and 85,868 KiB, respectively. The largest
reported successful forked child peak was 63,640 and 61,548 KiB.
Linux RSS counts shared pages and these peaks need not coincide.
Total or incremental memory savings remain unknown. A persistent
supervisor alongside a server may cost additional memory.

## Identity and recovery

All 15 pairs in the first trial and 16 in the second matched on complete
success bytes or exact refusal messages. They included a trusted replay,
wrong pin, rehashed incorrect phase amount, duplicate key, excess
decimal precision, invalid temperature and recovery. The first forged
control was rejected by the external pin comparison. The second trial
also removed the external pin and required the independent regeneration
of the submitted history to detect the forgery. The second trial
confines the precision and temperature mutations to the changed action.

Both trials checked the worker soft limits after each completed job
(50 CPU seconds, 2 GiB address space or stricter). A remembered digest
mutation in the parent made the child refuse the stale source. No live
source was edited. Cancellation and deadline checks killed and reaped
deliberately blocked children. The parent observed no remaining children
and the next normal execution reproduced the original bytes.

## Reproduction and open checks

From the pinned source root in a trusted clean Python environment,
run only the standalone module with its built-in fixtures.

```bash
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m docs.research.vitriol.play_speed.probe > /tmp/vitriol-sugar-worker.json
```

Never fork the threaded HTTP process. Even a single-thread check cannot
prove fork safety for arbitrary native libraries. Before live use, isolate
a separate trusted supervisor, enforce its own preload and idle limits,
measure its full memory and IPC costs, test process death and stale imports,
and challenge cancellation through the real client on target hardware.
The direct worker remains the sole production path for these operations.
No new chemical or empirical claim follows from this trial.
