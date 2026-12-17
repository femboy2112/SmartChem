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
