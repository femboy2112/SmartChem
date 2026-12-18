# Cross-check of archived workflow evidence

Freeze before replay on ed44dd7819df5304fc27f4a4123b1d17bfbc43f0.
Independently read the seven-file Actions output. Require the retained
artifact ZIP hash, event head, exact checkout, identical Git tree, GitHub
run identity, full membership of both pinned-byte reports under the
checkout's expected hash list, and consistent receipt fields. Independently
count unique successful JUnit cases in the two files. Every designated
case must occur in the sandbox and every selected module must occur in
the designated file. Require the manifest from the tested tree and
reported counts and floors. Test omitted files, hidden skips, duplicate
or swapped cases, wrong checkout, omitted pin, false installed status,
substituted digests and self-consistent altered summary counts.

This probe covers current workflow outputs only. The input hashes and
run IDs need to come from a trusted GitHub response. No code or paths
from the ZIP are executed. A digest cannot prove scientific independence
or computational correctness. A superseded head stays superseded even
when its archived results are internally consistent.

## Initial replay

The [recorded recheck](rechecked.json) covers thirteen archives through
#202, including the superseded checks on #189 and #196. Each had nine
mutations rejected and zero missing designated cases. Each measured
verdict remained UNVERIFIED. Five production lanes reported PENDING
and eight NOT_EVALUATED at the time of the science runs. No inferred
production green.

From a complete local repository with the listed test-merge commits,
use Python 3.12. Run from the root. No network requests are made.

```bash
D=docs/research/vitriol/checks/ii
python "$D/archive_check.py" "$D"/artifacts/*.zip > replay.json
cmp "$D/recheck-latest.json" replay.json
```

The original workflow ZIPs are archived next to the GitHub digests.
If a generated test-merge commit is missing, first try fetching that
exact checkout SHA from origin. The source trees have the same Git tree
hash as the corresponding event heads. Do not relabel an event head
as an actual tested checkout if the original object is unavailable.

The [updated reconciliation](recheck-latest.json) also includes #203
and #204. Use the current set of ZIPs for the reproduction above. The
first result file preserves the smaller original sample.
