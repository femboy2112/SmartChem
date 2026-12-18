# Neutral tracer fields

This source-tree experiment supports one well-mixed compartment, a strip or
a rectangular array. The same XXV coupled kernel advances all three. A and
B are aqueous labels, S is immobile solid and each carries one neutral
formal unit X. Every rate, conductance and initial stock is assumed.
There is no measured validation or physical parameter uncertainty model.

## Run, inspect and verify

From the repository root after installing the development dependencies,
use a single BLAS thread on small machines. Save the original JSON bytes.
Keep the expected digest separately if the choice of experiment matters.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python - <<'PY'
from pathlib import Path
from experiments.vitriol import core, field

s = field.example()
s["scheme"] = "monolithic"
s["inlet_mol_s"][0] = 0.0002
s["outlet_L_s"][11] = 0.05
record = field.run(s)
pin = record["verification"]["record_sha256"]
print(pin)
path = Path("field-record.json")
path.write_bytes(core.encode(record))
saved = core.decode(path.read_bytes())
checked = field.replay(saved, expected_sha256=pin)
for frame in checked["result"]["frames"]:
    print(frame["time_s"], frame["side"], frame["totals_mol"])
PY
```

`field.admit(spec)` returns a checked private copy. It can refuse invalid
shape, topology, unsupported parameters or resource excess. Numerical
admission is separate and may still fail during `run`. `replay` repeats the
solve and checks every canonical field. A self-hash identifies content
only. Rewriting JSON numbers, including changing 1.0 to 1, can invalidate
the record. The source guard assumes a trusted, fresh import. A source
or runtime change may invalidate byte-for-byte replay. The verification
runtime records Python, SmartChem, NumPy and SciPy versions. It does not
pin BLAS binaries, processor instructions or a complete environment.

## Wire and capability matrix

All `vitriol-field/1` fields are required. See `field.example` for the complete
object and `field.admit` for exact type checks. Imported data cannot contain
custom rate functions, plug-ins, visual grain counts, measurement claims or
arbitrary additional fields. Nonzero numeric inputs have a 1e-8 lower guard
in their declared units. That guard gives no accuracy guarantee.

| Subject | Admitted | Explicit scope |
|---|---|---|
| Cells | `nx`, `ny` integers 1–8, product ≤ 36. Common `cell_volume_L` 0.1–2 | Index i = y nx + x from top left. x right, y down. No prescribed physical face area or distance. Conductance is supplied directly. |
| Inventory | `initial_mol` with A, B and S arrays in cell order, each entry 0–0.1 mol | Ideal aqueous concentration in mol/L only for A and B. Fixed volumes. No hydration, precipitation, ion, gas or charge model. |
| Internal faces | `walls` and `valves` lists of [tail, head] pointing right or down. Each pair at most once | Unmarked interior connections always open. Open valves act in both directions. Exterior sealed except specified sources and drains. |
| Transport | `conductance_L_s` has A and B entries 0–1 L/s | F = k (n_tail − n_head) / V in mol/s. Positive flow points to head. No advection or S transport. |
| Boundaries | Per-cell `inlet_mol_s` 0–0.001 and `outlet_L_s` 0–1 | Constant feed and first-order drain of A only, acting throughout. Net mol/s equals inlet − outlet × n_A/V. |
| Local kinetics | `forward_s`, `reverse_s`, `dissolution_s` each 0–1 per second | Reversible A ⇌ B in `reactive_cells` only. Empty list disables conversion. Synthetic first-order S → A in all cells. |
| Environment | `temperature_K` fixed at 298.15 | Isothermal. Refuses heat inputs, thermal schedules and unsupported temperatures. |
| Schedule | 1–4 ordered `stages`, each with positive integer `steps` and `open` list of declared valve faces. Total ≤ 24 steps, `dt_s` 0.01–2 | One frame per macro step plus START for each stage. END and next START share state and time, with distinct face configuration and flux. |
| Model and solver | `model` tracer, `scheme` monolithic, lie or strang | XXV's coupled BDF integration. No silent step or resolution changes. Numerical accuracy, positivity, conservation and applicability are separate. |
| Output | `vitriol-field-receipt/1`, complete record at most 1 MiB | Source-only research interface. Fixed unit and quantity meanings. No continuation file, imported executable or equipment channel. |

## Reading the evidence

The kernel checks exact integer stoichiometry. In this model both reactions
move one X into one X. Every internal transport column has coefficients
−1 and +1. Their exact sums vanish independently of the numerical method.
The kernel then integrates external exchange as extra state and checks
the component ledger at accepted macro samples. The per-stage
`external_mol` and `change_mol` concern total X. `max_residual_mol` is the
largest absolute sampled discrepancy for X over all stages. Check
`positivity` and `negative_minima_mol` separately. No field code clips stocks.

`frames[].faces[].flux_mol_s` records instantaneous flow.
`ledgers[].reference_integrals` carries signed per-stage mol from an
**unsplit numerical reference**. It uses XXV's independently assembled
transport and reaction matrices and a matrix exponential on augmented
state (n, 1, I) with n′ = (T+R)n + q and I′ = n. The reference continues
from its own previous endpoint, resetting only I. For each face the
reference computes k(I_tail − I_head)/V once and scatters equal and
opposite changes. Local net conversion, release, source and drain use
the same integrals. The adapter refuses any reference whose per-cell,
per-species balance residual exceeds 1e-11 mol. These edge integrals
describe the reference, while the kernel trajectory has its own integrated
external ledger. Integrating a reference cannot reconstruct the actual
internal split substeps.

The state estimate compares every sampled cell and species to this
reference and reports the largest absolute difference in mol. Both paths
share the declared finite-volume model. This is a numerical comparison.
It excludes error between samples, spatial truncation and model or
parameter uncertainty. Only the specific fixtures in [controls](controls.md)
test convergence or an independent direct implementation from the wire.
The reported commutator norm is a diagnostic in the chosen mol/s unit
system, with no threshold for admitting a prediction.

Grain counts use q = 1/1024 mol. `residual_mol` strings are exact rational
remainders of binary64 S stocks. For each cell and frame,
`Fraction(grains,1024) + Fraction(residual_mol) == Fraction(S)`.
This illustrative projection adds no material and drives no motion.

### Implementation coordinates

At implementation commit `a8dbf2666492dda626db02a38aa72af23f680071`,
`experiments/vitriol/field.py` implements admission at lines 80–202,
compilation at 203–265, event projection at 266–308, reference checks at
309–385 and records and replay at 386–492. In
`experiments/sandbox_foundation/`, see `general_kernel.py` at
`ChemicalSystem._assert_conservation`, `general_coupled.py` at
`CoupledWorld._transport_rhs_and_flux` and `integrate`,
`reactive_grid_xxv.py` at `run_reactive_grid`, `reference_generator`
and `frame_dict`, and `particles_xxv.py` at `GrainProjection.of`.
[Source hashes](sources.sha256) identify the tested files independently
of branch integration. [Results](results.md) include numerical controls,
failure notes, timings and remaining gates.
