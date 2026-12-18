# 1.x compatibility after the integrity and Playground changes

This is an additional packaging check on the two recorded source
revisions. The published release remains
[v1.6.1](https://github.com/femboy2112/SmartChem/releases/tag/v1.6.1).
No new release or file was published. Neither wheel nor source distribution
contains the laboratory or its launcher. Use the
[verified research download](../../install/b32332f/README.md) for those.

| Source | Artifacts | Installation |
|---|---|---|
| Released tag 14dfec8 | [Rebuild](rebuild-tag.log) · [manifest](tag-manifest.json) | [Release reference](../../../versioned/merged-install.json) |
| Main 1f195f4 | [Double build](1f195f4/sha256) · [manifest](1f195f4/release_manifest.json) | [Eight environments](1f195f4/install_matrix.json) · [output streams](1f195f4/streams.zip) |
| Source preview b32332f | [Double build](b32332f/sha256) · [manifest](b32332f/release_manifest.json) | [Eight environments](b32332f/install_matrix.json) · [output streams](b32332f/streams.zip) |

[Independent archive walk](check.py) · [result](member-review.txt).
With setuptools 84.2.1 the tag rebuild reproduced all four hosted
asset hashes in the [published release record](../../../versioned/published161.json).
Both new builds were repeatable at a fixed commit. Commit times determine
SOURCE_DATE_EPOCH. The new archive byte hashes differ from the tag.
All 203 wheel members and all 210 sdist members from main matched the
released contents. The preview changed README text, package description
and wheel RECORD. No executable package member changed. No reliance
on an equal version string or implementation digest alone.

The initial runner found only CPython 3.12 and 3.13 for [main](1f195f4/first/install_matrix.md)
and [preview](b32332f/first/install_matrix.md). Locating the existing
3.10 and 3.11 installations and using fresh environments gave both
[full](1f195f4/install_matrix.md) [matrices](b32332f/install_matrix.md).
[Stream recount](wire.py) · [result](wire.txt). Across two source trees
and 16 installations, every one of the 13 fixed commands matched the
historical stdout and stderr digests and return code. This finite suite
does not establish arbitrary external API or historical record compatibility.

## Repeat

[Two-build driver](build.sh) · [complete matrix driver](install-all.sh).
These include workstation paths. Use clean worktrees, Python 3.12 with
the same builder, uv with 3.10–3.13 available, and empty destinations
outside each source tree. In each checkout build using
`python scripts/build_release.py --out "$output/one"`, repeat with
`"$output/two"`, then run the matrix command in the complete driver.
Store each command's stdout, stderr and exit code as in the raw ZIPs.

From the evidence checkout, set `release` to the four downloaded
release assets. Set `rebuild` to an empty output path. Set `main_build`
and `preview_build` to the directories with the two runs each.

```bash
d=docs/research/vitriol/checks/ii/build/current
python scripts/build_release.py --ref v1.6.1 --out "$rebuild"
python "$d/check.py" "$release" "$rebuild" "$main_build" "$preview_build" | diff - "$d/member-review.txt"
python "$d/wire.py" | diff - "$d/wire.txt"
```
