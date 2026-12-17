# Uniform square-cell geometry

`vitriol-geometry/1` compiles a field draft. The caller supplies `edge_m`
(h), uniform `thickness_m` (b) and a `diffusivity_m2_s` object for A and
B. The nested `field` carries every [field parameter](../field/README.md)
except `cell_volume_L` and `conductance_L_s`. Both are derived. Only existing
field models are eligible. The aqueous models require equal assumed bulk
diffusivities and retain the instrument's sealed, dilute domain. Neither
parameter fitting nor physical calibration is performed.

```python
from experiments.vitriol import geometry

scene = geometry.example()
scene.update(edge_m=0.06, thickness_m=0.17)
print(geometry.metrics(scene))
record = geometry.run(scene)
verified = geometry.replay(record, expected_sha256=record["verification"]["record_sha256"])
```

`geometry.admit` validates and copies a scene without integrating it.
`geometry.compile_spec` returns the complete input for `instrument.run`.
The wrapper preserves the child result and its complete
`verification.field_verification`. The geometry record binds the
declaration and metrics separately because distinct grids can share V
and k. Keep an independent parent record pin for identity-sensitive replay.

## Units and scope

Vertical face area A = h b m². Centers are h m apart. Cell volume
V = 1000 h² b L. The two-point Fick coefficient k = 1000 D A/h L/s
multiplies a concentration difference in mol/L. The common rate k/V
therefore equals D/h² per second. Boundary feed and drain parameters
are already per-cell quantities in mol/s and L/s. They are unchanged.

`geometry._prepare` interprets a JSON number via its shortest round-trip
decimal representation after parsing. It evaluates the dimensions as
rational numbers, then rounds V and k separately to binary64 for the
field. `verification.geometry.exact` records the fractions.
`projected_minus_exact` gives the signed changes in V, k and k/V from
this projection. These quantities exclude later solver arithmetic and
source decimal digits lost during parsing. Both exact and projected
fields must satisfy V in [0.1, 2] L and k in [1e-8, 1] L/s. All dimensions
and both diffusivities must be positive and finite. The derived field
retains every resource and numerical refusal of the underlying instrument.

The adapter supplies only declarations. The field's numerical discrepancy
estimates apply to the projected finite-volume problem. They exclude
continuum truncation, uncertain dimensions and empirical model error.
There is no per-face anisotropy, thermal coupling or arbitrary operator.

## Receipts

Local baseline `eb80131e7dc5fa4b9ada36463058909a8743693d` plus
`experiments/vitriol/instrument.py` from
`385931bdebf54bf31c5a85ab6a961ea1750cecad`.
[Controls](controls.md) were frozen at
`4d4a0ed485218664b05848f68e42d4fed414ab81`.
[Raw results and file hashes](tests.txt) at
`37e29dec6c2d2f89390e9784eb5994edb015370a` include 32 passing controls
on each of Python 3.10 and 3.12. Two-cell analytic discrepancies were
below 1.4e-12 mol on the stated fixtures. The 0.4 m strip RMS error
ratios were approximately 3.81 and 3.95. Thickness scaling, distinct
geometry pins for equal operators, source changes, rounded bound aliases,
six freshly self-hashed mutations and independent child dispatch for
three field models are covered in `test_vii_geometry.py`.

On the integrated tree, run the following from the repository root.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m pytest -q -s -rs -p no:cacheprovider experiments/sandbox_foundation/tests/test_vii_geometry.py
```

The next geometric discriminator is a fixed-area two-dimensional
refinement at a fixed physical time, with face-specific flux error and
boundary behavior checked independently. No general convergence or
measured spatial qualification follows from the present strip.
