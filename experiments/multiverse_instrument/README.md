# Multiverse thermal instrument

This opt-in read-only fixture uses the standalone synthetic heat worker from
[#208](https://github.com/femboy2112/SmartChem/pull/208) as the source of every
sample. SmartChem owns the input, temperatures, signed transfers, power and
provenance. The fixture projects three worker channels into a versioned bounded
record for external presentation. It leaves the browser workbench and the
SmartChem 1.x compiler and wire contract independent of Gibson World.

The grid has six cells and ten samples. Stage 0 heats cell 2 through bath E
with valve 1 → 4 shut. At 1 s stage 1 opens the valve and introduces a
cooling bath on cell 3 at W. The end and start at the switch are separate
observations with identical time and temperature. Positive face transfer flows
from cell 1 to cell 4. Positive bath transfer enters the named cell. A
transfer in J covers the preceding interval. Power in W is instantaneous.
The start of a stage has no preceding interval, so its transfer is absent.
An inactive bath also has absent values. The closed valve records a genuine
zero. The worker reports `MODELED`, `SYNTHETIC`, `UNVERIFIED` empirical
evidence and `UNKNOWN` parameter uncertainty.

## Source and replay

The exact source checkout is `672e526fa5c6c5d5863ef50ad3744aafbb586b77`.
The committed input and raw record were produced and replayed with Python
3.12.14, NumPy 2.3.5, and SciPy 1.17.0. The pinned replay produced exactly
the original bytes. These commands use a separate source checkout containing
the thermal worker and an absolute path to this directory as
`SMARTCHEM_INSTRUMENT_ROOT`. Use the workshop's shared build lease if
available. Output goes into a temporary directory.

```sh
record_pin=76e6b8d4e403a4542bd35643a97fcfd2976b9f393a6853aea3e9bf4df5445536
run_dir=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python3 -B -m experiments.vitriol thermal-example > "$run_dir/input.json"
cmp "$run_dir/input.json" "$SMARTCHEM_INSTRUMENT_ROOT/fixtures/thermal-reference.input.json"
python3 -B -m experiments.vitriol thermal-run "$run_dir/input.json" > "$run_dir/record.json"
python3 -B -m experiments.vitriol thermal-replay "$run_dir/record.json" --pin "$record_pin" +  > "$run_dir/replayed.json"
cmp "$run_dir/record.json" "$run_dir/replayed.json"
cmp "$run_dir/replayed.json" "$SMARTCHEM_INSTRUMENT_ROOT/fixtures/thermal-reference.json"
```

From the SmartChem checkout containing this adapter, verify the retained byte
digest, regenerate the renderer-neutral projection and run the positive and
mutation controls. The retained byte digest checks transport integrity. The
worker replay checks the scientific record and its own internal receipt pin.

```sh
fixture=experiments/multiverse_instrument/fixtures
(cd "$fixture" && sha256sum -c thermal-reference.sha256)
read -r artifact_pin _ < "$fixture/thermal-reference.sha256"
projected=$(mktemp)
python3 -B -m experiments.multiverse_instrument.export "$fixture/thermal-reference.json" +  --sha256 "$artifact_pin" > "$projected"
cmp "$projected" "$fixture/instrument.json"
python3 -B -m unittest discover -s experiments/multiverse_instrument/tests -v
```

## Desktop, terminal and offscreen projections

The standalone Rust executable uses one application controller and semantic
tree. Its Linux X11 window and CPU offscreen renderer use the same exact
[LibGibson candidate](https://github.com/femboy2112/libgibson/commit/7396971dbe20b9532a9cec92c837a99d64136053).
The ordinary terminal projection builds with the window features disabled.
Enable software rendering by itself for windowless PPM output. The core
Python install has no Rust or window-system requirement.

```sh
manifest=experiments/multiverse_instrument/native/Cargo.toml
cargo test --locked --manifest-path "$manifest" --no-default-features
cargo test --locked --manifest-path "$manifest" --features x11
cargo run --locked --manifest-path "$manifest" -- --terminal
cargo run --locked --manifest-path "$manifest" --features x11 -- --native
cargo run --locked --manifest-path "$manifest" --features software -- --offscreen wide.ppm wide
cargo run --locked --manifest-path "$manifest" --features software -- --offscreen narrow.ppm narrow
```

Use Previous and Next to step through recorded samples. The cell buttons show
the selected temperature as text. Select a valve or bath to see its recorded
signed transfer and power. Zoom to Sample centers a five-sample view on the
selected observation when possible and retains the same vertical scale as the
full trace. Open Provenance to inspect the worker revision and scientific
receipt. Tab and Enter operate the same read-only controls as pointer clicks.

The fixture includes its pinned synthetic record in the binary. An optional
external executable consuming a versioned artifact is the candidate for
dynamic SmartChem integration. The process boundary keeps Python workflow
ownership and supplier versioning independent. The next integration gate is
to validate bounded worker artifacts and explicit stale-source, refused,
cancelled and restarted states across that process boundary.
