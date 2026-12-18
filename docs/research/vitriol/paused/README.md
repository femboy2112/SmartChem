# Pause and resume a tracer experiment

The spatial workbench can run a synthetic tracer network one complete
stage at a time. This control is independent of the heat, compiler and
aqueous equilibrium models. A partial trajectory is never drawn as a
completed experiment.

From the integrated source tree run `python -m experiments.vitriol serve`
and open **http://127.0.0.1:8765/field**. Select the **Tracer & solid**
example or edit a tracer draft. Prepare at least two stages to observe
a pause. A one-stage request finishes immediately.

1. Below the map, expand **Stage checkpoints · Tracer** and select **Run
   first stage**. Until the final stage completes, the ordinary result
   and export controls still refer to the previous complete experiment.
2. Inspect the progress count and open **Checkpoint & inputs**. Retain
   the checkpoint SHA-256 separately. **Download pause** saves the entire
   canonical progress document. A tab copy, when available, is scoped to
   this tab and local origin. Download before changing ports, closing
   the tab or clearing browser storage.
3. **Resume one stage** advances the same experiment. If the current draft
   differs, resume is refused. **Load paused inputs** explicitly replaces
   the draft from the verified prefix. **Discard pause** leaves the draft
   and last complete result intact.
4. After a reload choose **Verify tab copy**. On a fresh server choose
   **Verify pause file**. Enter the separately retained pin before
   verification to detect replacement of an entire valid experiment.
   Each recovery recomputes the prefix. An incompatible source or runtime
   requires the original environment or a new experiment.
5. The final stage opens a native field record. Use **Export** to save
   its exact bytes and **Replay** to check it. Cancellation discards the
   pending operation. The last accepted prefix remains available.

The UI stores one paused run per tab on a best-effort basis. It keeps
the raw envelope text separate from the draft, transmits that text
without reserializing numerical fields, and accepts a full record only
from the server's completion response. Local storage and imported
self-hashes are untrusted. The server admits a direct continuation only
when the digest is in its bounded set of recently issued pins and the
checkpoint passes the restart checks. Verify a saved copy again after
eviction or server restart. No pause resumes in the middle of an ODE
step. The browser controls establish no worst-case cancellation latency,
crash durability of tab storage, speedup, or chemical validation.

## Browser verification

The [real Chromium log](browser.txt) records a detached integration of
the following local commits. File hashes in the log bind the overlays.

| Source | Commit |
|---|---|
| HTTP server and worker | `43ebaf95fb36c9c05365d83e1e31d4574a8aac71` |
| `field_restart.py` | `195c00cee5b812bccd8adcec7e3537ffa44b18a5` |
| Browser hooks, `restart.js` and `restart_e2e.py` | `e11469aaed21a19808de9f0f469ff3d85157feae` |

Install the project development dependencies, Playwright and Chromium.
Run from the integrated repository root.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m experiments.vitriol.restart_e2e --screenshots /tmp/smartchem-paused
```

An earlier harness timed out while trying to choose a hidden paint
control. The corrected procedure activates the paint tool before
selecting the material. The [initial browser trace](first-browser.txt)
preserves this failure.

The harness sets 0.017 mol A in cell 0 of the example and uses three
two-step stages. It compares the final bytes to an uninterrupted Python
`field.run` of the same specification. It checks changed-stock refusal,
client cancellation, retained complete output, same-tab reload,
recovery on a second server and a 390 px mobile viewport. It also
checks a stale independent pin and confirms that a fresh server refuses
direct resume using only a self-reported digest. A forged intermediate
sample is moved by one binary64 step while retaining endpoints. The
row tail and checkpoint digest are recomputed. Other controls change
the stock, substitute a completed record, duplicate a field and exceed
the upload budget. Failed imports must preserve the verified pause.
The browser does not consume a completed record from a pause file.

The Chromium 156 run produced 3317-byte and 5337-byte pause files.
The restored 41770-byte experiment matched the direct run byte for byte
and passed the normal field replay. Five HTTP 422 responses in the log
are the expected fresh-server refusal and four malformed or altered file
refusals. The oversized upload was refused before transmission. The
wrong external pin was rejected locally after recomputation, so that
request correctly returned HTTP 200.
