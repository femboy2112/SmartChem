This maintenance release corrects false positive recognition in the bounded chemical compiler. **Recompile affected requests before relying on stored readiness results.**

## What changed

- An acetal can no longer earn an etherification verdict through the masked carbonyl in the reproduced cases.
- Mixed acyl phosphates, reversed scission witnesses and unsupported phosphate coordination now lose the alkyl oxoacid esterification verdict on the affected fixtures. The compiler retains the formal candidate.
- The stricter rules can also abstain on alpha-halogen substitution, some nitrogen spectators and other unsupported drawings. [The changelog](https://github.com/femboy2112/SmartChem/blob/v1.6.1/CHANGELOG.md) gives the limits.

The compiler still recognizes 25 classes. Request schema, candidate identity and verdict definitions remain unchanged. A formal candidate establishes no physical mechanism or feasibility. The 1.x archives exclude the experimental virtual laboratory.

## Upgrading

The new verifier rejected four stale positive claims. Both genuine 1.6.0 controls still loaded canonically. Exact re-execution compares a version-bound digest, so keep the original environment for an exact historical rerun. Regenerate the record under 1.6.1 when upgrading. All six fresh records passed exact replay.

Install the attached wheel in a clean Python 3.10–3.13 environment.

```sh
python -m pip install https://github.com/femboy2112/SmartChem/releases/download/v1.6.1/smartchem-1.6.1-py3-none-any.whl
smartchem --version
```

## Qualification

[Maintenance evidence](https://github.com/femboy2112/SmartChem/blob/v1.6.1/docs/research/vitriol/V0_1_6_1.md) · [Recognition PR](https://github.com/femboy2112/SmartChem/pull/186) · [Release PR](https://github.com/femboy2112/SmartChem/pull/195) · [Merged CI](https://github.com/femboy2112/SmartChem/actions/runs/50100597920) · [Merged science](https://github.com/femboy2112/SmartChem/actions/runs/50100633905)

This release comes from `14dfec86a3f03237e134d2152019f32fb39e3f79`. Use the linked CI for 1.6.1 counts. The README's V1_6_RELEASE_GATE link records the previous 1.6.0 run.

All nine CI jobs passed. Core tests recorded 8,284 passes and 88 optional skips per interpreter. The PySCF job recorded 8,325 passes and 51 skips. Standard sandbox jobs each recorded 1,516 passes and 11 skips. SciPy issued four warnings on Python 3.10 and five on 3.12, including an invalid subtraction inside BDF on the schedule-split control. The sandbox is excluded from both maintenance archives.

The separate live-reference job passed 1,562 sandbox tests and 79 overlapping designated checks with zero skips. The calcite comparison produced four SciPy warnings in each group. Physical validation remains unverified.

Two clean builds agreed byte for byte. All four hosted build jobs reproduced both hashes. All 13 installation probes agreed in eight fresh wheel and source environments. To reproduce from the tag use `python scripts/build_release.py --ref v1.6.1 --out dist` with the toolchain in the attached manifest. After downloading both package archives and SHA256SUMS, run `sha256sum -c SHA256SUMS`. GitHub's automatic source snapshots are distinct from the attached Python source distribution.

```text
e7a112bdfe03f8680f18a46aa5b07f41eed4cec764c89027b4a9c44411ee3286  smartchem-1.6.1-py3-none-any.whl
2f657e84e660953462ea91f502fc235f2eda30a23e3ba59ef239462ee7f3b436  smartchem-1.6.1.tar.gz
```
