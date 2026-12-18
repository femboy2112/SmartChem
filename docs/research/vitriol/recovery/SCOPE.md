# Recovery discriminator · VITRIOL II O3/O4

Baseline `8f4829744fd1d3546e5acf660743e48c37957d83`. This revision
fsyncs temporary file data and replaces a single checkpoint. It does
not synchronize directories or retain progress history. A caller can
miss a progress notification when the process dies after replacement.

## Freeze before the trial

Use Carbonate exchange, with two steps and 298.15 K. The two-position
trial repeats the same specification twice. Preserve both positions and
the full raw, canonical member in every case. The independently retained
initial or first pin is the only trusted progress input. Use the original
plan, clean runtime and a private local filesystem with advisory locking,
durable directory operations, atomic rename and hard links. The trial
covers Linux. No claims about concurrent malicious writers, kernel or
storage failure, critical filesystem bugs or hardware power loss.

1. Start from an externally pinned first member. Kill a real Python
   process with SIGKILL as it commits the second member. Interrupt after
   temporary file fsync, member publication, journal publication and
   pointer replacement before notification. Check that the previous
   committed prefix survives. Exercise a real supervised solver at the
   notification cut and deterministic record replay at earlier cuts.
   Restart in another process. An explicit recovery must validate the
   trusted anchor and replay all promoted members. A stale pin must
   still fail ordinary resume. A subsequent resume may only recompute
   interrupted members. In every case, the final files, complete status,
   ordered work and pins must equal uninterrupted output, byte for byte.
2. Inject the states possible at the assumed atomic operations, including
   an absent latest pointer, a partial temporary write, old pointer with
   prepared generation and failed directory sync. Require parent-directory
   synchronization on creation, file fsync then directory fsync after
   member and generation installation and after pointer publication, with
   notification last. Never publish a partial file or notify before sync.
3. Verify explicit refusal of wrong pin, altered plan or runtime,
   missing/extra/reordered entries, wrong or truncated generation, links
   out of the private directory, oversized files, conflicting work, second
   writer and forged results even if all local hashes are recomputed.
   Ordinary resume trusts the externally retained latest pin. Full
   recovery and verification rely on independent re-execution. Keep
   untrusted and previous records on refusal. Refuse previous checkpoint
   schemas explicitly, preserving individual scientific files.
4. Interrupt actual supervised work. Reap the child and release the
   directory lock. Stop between members and obey the declared work limit.
   Reject cancellation while replaying a lost pointer without publishing.
5. Profile a fresh process, then five repetitions within another coordinator
   for a real one-member start, a complete pinned no-op resume, and explicit
   verified recovery. Include interpreter and module import in fresh-process
   wall time. Report observed median and nearest-rank p95 counts and raw
   samples. Record peak process and child RSS, disk footprint, worker calls
   and numeric thread settings. Require identical scientific output and
   logical work across repetitions. No speed threshold or generalized
   speed claim. Full recovery costs a replay. Keep slower runs.

A bounded journal may retain at most seventeen immutable prefix records
for sixteen ordered members, one current pointer and one working file.
Reject unused or oversized authority files. No new model evidence, change
to scientific resolution or advancement of the release gate is implied.
A new process or copied directory on this machine does not count as another
host. Cross-host evidence requires an independently identified host and
matching source/runtime commitments.
