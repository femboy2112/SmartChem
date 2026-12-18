# Heat diffusion control

The standalone source module `experiments.vitriol.thermal` evolves a
bounded rectangular network of idealized thermal cells. It uses
assumed positive heat capacities and conductances. There is no link to
chemical rate or equilibrium models. Chemical experiments keep their own
temperature restrictions. Heater commands, reaction heat, phase changes,
state-dependent material properties and hardware interfaces are excluded.

```python
from experiments.vitriol import thermal

scene = thermal.example()
record = thermal.run(scene)
digest = record["verification"]["record_sha256"]
checked = thermal.replay(record, expected_sha256=digest)
for ledger in checked["result"]["ledgers"]:
    print(ledger["stage"], ledger["external_J"], ledger["residual_J"])
```

`thermal.admit(scene)` checks and copies the input. Save records with
`experiments.vitriol.core.encode` and reload with `core.decode` before
replaying. Retain the original digest separately to detect substitution
of an entirely different valid experiment. Replay compares the complete
canonical record, including runtime, operator, source and experiment pins.
Bitwise replay assumes a trusted fresh import and compatible numerical
environment.

## Input

The closed schema is `vitriol-thermal/1`. The [field](../field/README.md)
and thermal adapter share row-major indices, nearest-neighbor orientation
and topology limits. An internal edge is recorded once, pointing right
or down. Rows increase toward S.

| Field | Meaning and bounds |
|---|---|
| `nx`, `ny` | Each dimension 1–8 cells, at most 36 cells total |
| `initial_K` | One temperature per cell, 278.15–318.15 K |
| `capacity_J_K` | Uniform heat capacity C, 1–100 J/K per cell |
| `conductance_W_K` | Uniform thermal conductance G, 0.01–1 W/K per open internal face |
| `walls`, `valves` | Disjoint lists of oriented adjacent cell pairs. A wall or closed valve is insulating. Unmarked interior faces conduct. |
| `dt_s`, `stages` | Macro interval 0.01–2 s. One to four stages, each with a positive `steps` count and an `open` list of declared valves. Total ≤ 24 steps. |
| `stages[].baths` | Zero or more contacts. Each has `cell`, `side` (N/E/S/W), `temperature_K` in the same range and `conductance_W_K` between 0.01 and 1. At most one contact per exterior side. Every other exterior face is insulated. |

The size of a cell and the underlying conductivity are unspecified.
Conductance already includes any geometric factors. These are assumed
lumped parameters for a discrete graph. No continuum spatial resolution
or measured heat-transfer coefficient is implied.

## Heat, energy and verification

The governing law is the same ideal Fourier contact law used by
`experiments/sandbox_foundation/twocell.py` in `thermal_step`. Cell energy
U = CT uses absolute temperature and a 0 K reference. Every open face
contributes power G(T_tail − T_head) in W. Fixed-temperature contacts
supply G_b(T_b − T_cell). Summing over cells cancels internal terms
because each face contributes once with each sign. The exact operator
has nonnegative off-diagonals. At the largest temperature among the
cells and baths the derivative cannot point upward. The corresponding
minimum cannot decrease. These statements concern the declared ODE.
Numerical samples are checked separately.

`thermal._operator` builds each stage's symmetric generator using XXV
rectangular adjacency and sandbox `ThermalBoundary` reservoir objects.
Let θ = T − 298.15 K. The evolution θ′ = Aθ + q uses one augmented
matrix exponential on (θ, 1, I), with I′ = θ and I reset at every
macro interval. For a stage with no baths, each connected component
has a constant null mode. No matrix inverse is required.

`frames[].faces[].transfer_J` is the signed heat over the preceding
interval, computed from G(I_tail − I_head). The thermal adapter checks
equal and opposite contributions to the cell accounts. Bath transfer
is positive into the cell. Its `reservoir_change_J` is the exact opposite
sign. `power_W` is the instantaneous flow at the sampled temperature.
On a switch, the prior END and next START have identical temperatures
and potentially different instantaneous powers. START has no elapsed
time or cumulative transfer. `change_J` is the per-cell energy increment
computed as C Δθ to avoid subtracting large absolute energies. Deriving
the same change from rounded `energy_J` samples can differ by roundoff.

A second propagation diagonalizes A and evaluates each mode using
exp(λt) and t exprel(λt), including the removable zero-rate limit.
The reported state discrepancy is the maximum absolute difference
at samples between these two numerical propagations of the same
operator. There is no claim about inter-sample or spatial error. The
adapter refuses spectral or maximum-principle discrepancies larger
than 1e-10 K, per-cell step energy residuals above 1e-9 J and stage
balance residuals above 1e-8 J. No clipping is applied. Physical
uncertainty remains unknown.

## Local evidence

[Preregistered controls](controls.md) at
`c2f7ad54c94e103e4b80a0341604ac2b9abc6fed` preceded the implementation
at `dd6573832d8fba5f424c5762746c8d595acde783`.
[Raw results](tests.txt) include environment and source hashes.
On each of Python 3.10 and 3.12, 39 new tests and 17 existing thermal
probe tests passed with no reported skips. In
`experiments/sandbox_foundation/tests/test_vii_thermal.py`, the
independent absolute-temperature DOP853 calculation on the two-stage
example found maximum discrepancies of 3.98e-13 K and 6.52e-13 J.
Leaving the valve closed changed the reference by 0.356 K.
The 36-cell, 24-contact, 24-step record used less than 306000 bytes.
The tests include a pair of opposing reservoirs with zero net exchange,
alterations to the state and temperature-integral channels, and
freshly rehashed record mutations.

Reproduce in the source environment from the repository root.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pytest -q -s -rs -p no:cacheprovider experiments/sandbox_foundation/tests/test_vii_thermal.py experiments/sandbox_foundation/tests/test_probe_b_thermal.py
```

The next discriminator for extension would use unequal capacities
and the corresponding weighted symmetric operator. No chemical
temperature coupling is authorized by these calculations.

## Local browser

From the integrated source tree, run `python -m experiments.vitriol serve`
and open **http://127.0.0.1:8765/heat**. The same screen is linked at the foot
of the spatial laboratory. It uses the standalone model above. No thermal
output feeds the chemical solver.

1. Select a cell and enter its starting temperature. **Grid & internal
   faces** lets you replace the grid or set walls and scheduled valves.
   A new grid clears the network's contacts, barriers and stages.
2. Select each stage to edit its step count, valve openings and exterior
   baths. N, E, S and W refer to the top, right, bottom and left edges.
   The green edge marks a bath. The cell heat capacity and internal link
   conductance apply throughout.
3. Choose **Run model**. Editing the draft hides the last result until
   you run again or use **Restore result**. Refused imports never become
   a display source.
4. Inspect temperature and signed heat by sample. Move the slider through
   consecutive END and START samples to inspect the switch at a common
   time. Select any internal face, stage bath or total external heat.
   The signed bars represent joules over the previous interval. An inactive
   bath leaves a gap. The watt reading is instantaneous for an individual
   face or contact. No aggregate power is inferred from a heat integral.
5. Inspect **Energy balances** and **Source & verification pins**. Keep the
   original **Download JSON** file. **Import & verify** recomputes a record
   before showing it. Compare the displayed record pin to a trusted copy.

The [Chromium log](browser.txt) records the UI from
`12108059453bba25fc5f100196c0f513827aae59` on
`f32130050737587eabf881f07395224a2a0c820f`, tested with the HTTP server,
worker and world decoder from `e198b296d3c62379f11c3937c4ade576bd83cbd0`.
The commands below require the integrated tree, Playwright and Chromium.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m experiments.vitriol.thermal_e2e --screenshots /tmp/smartchem-heat
```

The harness checks both 1440 and 390 px viewports. It compares every
displayed custom face sample and cell temperature to the replayed JSON.
It exercises layout, per-stage contacts and signs, keyboard selection,
event continuity, typed decimal guards, client cancellation, an unchanged
prior result after rejection and byte-identical Python replay of browser
downloads. Five HTTP 422 responses are intentional. They cover a
freshly rehashed transfer mutation, excess decimal precision, underflow,
a duplicate field and unknown input. A sixth oversized upload is refused
locally. The synchronous cancellation control checks the client outcome
only. It does not measure termination latency of an active solver.
