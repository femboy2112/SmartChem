# Simple mode on a CPU-only Linux laptop

Run from a trusted source checkout using the [normal installation](../../../../experiments/vitriol/README.md#first-run).
Choose once at startup.

* `python -m experiments.vitriol serve` minimizes persistent processes.
* `python -m experiments.vitriol serve --warm-play` keeps the imports
  for Simple mode in a dedicated process between clicks. Open
  [the Playground](http://127.0.0.1:8765/play). Use Ctrl+C to stop.

Requires Linux with pidfds, /proc and a single-threaded supervisor.
The bounded warm path covers sugar, lookup and path run and replay.
The remaining operations, CLI and serial journal continue to use their
ordinary paths. The [new sources](../../../../experiments/vitriol/warm_play.py)
change the journal context. Open earlier checkpoints in the checkout that
created them. Preserve your original pins.

## How the boundary works

The threaded HTTP application keeps the original admission rules and
one computation slot. A private socket pair passes one fixed action name
and two anonymous file descriptors. No TCP control port, submitted
pickle or retained user record exists. The single-threaded helper
preloads trusted dependencies, loads structure support on first demand
and forks a separate limited child per request. Only the child reads
the experiment. It calls the normal worker entry point. The parent waits
for termination and checks the exit status and output size. A malformed
submission receives the same refusal. Cancellation closes the channel,
and the supervisor kills and reaps an outstanding child. A failed helper
returns an error, then future requests use the direct worker.

Run only against immutable trusted software. Module hashes check changes
to loaded project sources across a calculation. They cannot authenticate
the host, detect every transient edit or freeze third-party libraries.
A supervisor failure does not confer scientific evidence. Correctness
here concerns observable output and resource limits.

## Measurements

[Selection rules](integration.md) follow the [offline trial](README.md).
The [loopback probe](http_probe.py) compared the direct and optional
servers with the Python authority, including a pinned replay. All 13
timed pairs and one additional sampling pair matched byte for byte
on b23d551884d04c3d27f58a67801f65c0d4d4f586. [Raw JSON](warm-last.json)
and [HTTP log](warm-last.log) include individual cases. Linux x86-64,
CPython 3.12.14, a shared four-core allocation with concurrent regression
runs. The first submitted glass changes to 50 °C. Subsequent times use
six alternating identical questions with independent calculations.
The first request includes helper startup but excludes initial HTTP
server construction. It is not a cold machine benchmark.

| Milliseconds | Direct | Warm imports |
|---|---:|---:|
| First glass | 2,275.85 | 1,956.68 |
| Repeat median | 3,859.35 | 60.24 |
| Repeat maximum | 5,029.06 | 125.61 |
| Repeat median worker CPU | 1,781.38 | 20 |
| First acetic acid lookup | 12,145.66 | 3,994.05 |
| Checked path replay | 6,909.39 | 2,891.28 |

The warm CPU readings have 10 ms ticks. The extra idle helper reported
88,856 KiB RSS. Largest sampled child RSS was 84,476 KiB direct
(939 samples), 64,988 KiB warm (8 samples). These are different sampling
windows. Shared pages make simple addition misleading. Total peak memory,
tail percentiles and speed on another laptop remain unknown. The one-off
lookup is still costly. The results do not justify changing the default.

The [first timing](warm-http.json) started from b000c42 with an uncommitted
implementation. Its 35 file hashes match 4c9aac4. Retain it only as a
development observation. [Second trial](http-recheck.json) on 35dda7e
predates the deferred structure import. In that run the short-lived
child escaped RSS sampling. Missing data cannot imply zero memory.

## Adversarial controls

The [first tests](warm-red.log) failed before implementation. A
[first pass](warm-initial.log) missed two shutdown races. A
[separate probe](close_races.py) replaces a child workload with a
sleeping sentinel and tests a delayed HTTP body after closure.
On [4c9aac4](close-races-4c9aac4.json) a child survived supervisor
death and a late request executed. On [19cb4ba](close-races-19cb4ba.json)
and [b23d551](close-races-b23d551.json) the child died and the late request
received 503 without dispatch. The corrected child arms a parent-death
signal and checks the parent PID. The server closes admission before
waiting for current work. [A disposable checkout](stale.py) reproduced
a [refusal on stale code](warm-stale.log).

[Initial Chromium](warm-browser.log) and [later Chromium](warm-browser2.log)
each ran 38 warm requests. The latter used f3e580563472a171ed8e3f5ec892e205880f94bc.
An oversized request test raced a client send against early HTTP 413
on [two](warm-joined.log) [runs](warm-p2.log). The combined run
spanned source changes and receives no qualification credit. The
corrected client must receive 413 after headers alone without sending
the oversized body. No admission threshold changed.

From the source root at b23d551, using this evidence directory for the
later verification scripts and a trusted Linux host, repeat with

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m experiments.vitriol.play_e2e --warm-play
python -m docs.research.vitriol.play_speed.http_probe
python -m pytest -q experiments/sandbox_foundation/tests/{test_vii_warm_play,test_vitriol_server,test_vii_catalog,test_vitriol_lab,test_vii_playground}.py
python -B "$evidence/close_races.py" "$(git rev-parse HEAD)"
python -B "$evidence/stale.py"
```

The [corrected combined run](warm-fixed.log) passed 76 tests on
b23d551 with no skips. The subsequent guide and logs change no
executable workbench source. This is a selective research branch,
pending the hosted and integrated checks.
