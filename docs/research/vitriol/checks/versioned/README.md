# Versioned maintenance candidate

[PR #195](https://github.com/femboy2112/SmartChem/pull/195) at
`8d0cf843daaa610f743c6e99ebb96886d0d0665f` changes the single version
source, five CLI fixtures and release documentation. Reference before
bump is `779337cc65cc06e22c1f51daa4df72d40d72c51f`. [Prerequisites](../main779/README.md).

## Identity transition

- The [guarded CLI comparison](161-goldens.json) reports five changed examples
  and one unchanged refusal. Only the result digest and tool version moved in
  those five. The [quick historical check](rc161-drift.txt) still reports 115
  archived differences. In the **live** before/after comparison,
  [103 fingerprint fields](changed-fingerprint-keys.txt) changed. These are
  the package version, two hashes per updated fixture, one
  [CLI output](plan-diff.txt), and seven derived values for each of 13 service
  responses. The plan probe returns exit code 3 at both versions. An initial
  invocation assumed exit code 0 and stopped before comparing it.
- The [transition comparison](161-compare.txt) checks the underlying response
  fields on the maintained finite corpus. It reports 29 expected changes
  and zero unexpected ones. To reproduce, invoke
  `experiments.v1_0_version_transition.capture()` in a new Python process at
  each revision. Use `diff(previous, candidate)` from that module on the two
  JSON snapshots. The archived fingerprint and the live raw objects are
  different comparisons. Do not re-freeze historical data.
- [Two clean candidate exports](candidate-exports.json) had byte-identical
  archives and manifests. [Eight clean installs](candidate-install.json)
  agreed across 3.10–3.13. The [independent archive reader](exports.py)
  checked all members, matched 197 package files against the git commit
  in each archive and refused a mutated wheel copy with one byte appended.

## Why an old answer can load and still fail exact replay

The original same-version consumer reported a
[refusal](old-harness-refusal.txt) when run across a version change.
[COMPATIBILITY §2](../../../../../COMPATIBILITY.md) excludes stability of
a result digest across versions. The exact re-execution check compares
that digest after rerunning the request. Preserve the original tool when
reproducing an old record. For an upgrade, recompile from the original
request and store a new record.

The [three-revision consumer](consumer.py) left the verifier unchanged and
[checked](rc161-consumer.txt) the following separately.

- The two genuine tagged 1.6.0 records loaded canonically under 1.6.1.
  Exact replay was refused on the changed version-bound digest.
- All four stale positives from the release were refused on readiness
  with and without an exact replay requirement.
- All six corrected pre-bump answers loaded canonically. The corresponding
  fresh 1.6.1 answers verified with exact replay. Every corrected payload
  differs only by tool version and result digest.

Generate each wire with [the existing probe](../../v0/cross_revision.py)
from clean checkouts of v1.6.0, 779337c and the versioned source. Retain the
probe directory externally. From an isolated wheel environment, use these
commands. The archive reader needs a checkout containing the selected commit.
The build commands are in the [V0 dossier](../../v0/README.md).

```bash
python "$EVIDENCE/exports.py" "$ARTIFACTS" "$SHA"
python -I "$EVIDENCE/consumer.py" "$ARTIFACTS" "$OLD" "$MERGED" "$VERSIONED"
```

## Full versioned trials

At 8d0cf84, the [local suite](../regression/rc161.txt) ran all 42 batches
in the [PySCF environment](rcqc-versions.txt). It recorded 8,326 passes,
zero failures and 50 skips. The [identities and reasons](../regression/rc161.json)
match those on e53a3e4. A [separate run](rc161-depiction.txt) covered the
18 RDKit-dependent files with 171 passes, zero skips. The [real benchmark](bench.txt)
retained the coverage exclusions. Reuse the [regression commands](../regression/README.md).

The [PR science run](pr-science.json) and [direct run](direct-science.json)
used the [same tree](test-merge.txt). The [test merge](pr-science-logs.json)
and [direct checkout](direct-science-logs.json) each passed 79 designated tests
and 1,562 sandbox tests with zero skips. The two groups overlap and include
four SciPy warnings each. No physical validation is inferred.

## Merged source

[PR CI](pr-ci.json) and [job extracts](pr-ci-logs.json) passed before
merging #195. The [merge](merged-tree.txt) at
`14dfec86a3f03237e134d2152019f32fb39e3f79` preserved the test tree.
[Focused cases](merged-focus.txt) passed 243/243. The
[merged science receipt](merged-science.json) and [log extracts](merged-science-logs.json)
record 79 designated passes and 1,562 overlapping sandbox passes, zero skips
and four SciPy warnings in each run.

[Two fresh builds](merged-builds.txt) agreed on all four files. The
[member check](merged-exports.json) matched 197 package files in each
archive. [Four hosted builds](merged-build-jobs.json) reproduced the
[local hashes](merged-SHA256SUMS). All 13 probes in the
[clean matrix](merged-install.json) agreed in eight wheel and sdist
installs. The [isolated wheel consumer](merged-wheel.txt) confirmed
the six cases described above.
