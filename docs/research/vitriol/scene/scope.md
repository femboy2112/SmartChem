# Local scene controls

Freeze the following checks before implementing the scene editor. The starting
branch at `0e2a1635f341e573b4dbaa9bacab1119d1bfe3b0` has two well-mixed
worlds. The XXV grid, renderer and particle tests alone cannot establish a
working interactive experiment.

1. On desktop Chromium load `/field` through the local HTTP server. Confirm
   a complete example record can be replayed with an identical hash. The
   page must make no cross-origin requests.
2. From a fresh rectangular grid, declare a new inventory and at least one
   wall, one valve and two successive stages. Inspect the draft separately
   from any earlier run. Execute with the actual worker. Check the exported
   configuration against the declared edits and the returned data against
   a separate Python replay.
3. Select a cell and an oriented face. Check the displayed values and units
   against the recorded fields and flux, including both closed and open
   stages. Inspect a solid/grain entry when present. Time controls may only
   choose recorded indices. No invented intermediate simulation values.
4. Save a record, fork, change the inventory, run and compare the same cell
   at the same event and time. Verify a notebook load via the backend.
   Replay while an unsolved draft exists. Do not overwrite draft edits.
   Check playback pause and a saved viewing checkpoint at a selected frame.
5. Cancel an active job. Reject a tampered export, including after replacing
   the digest. Refuse an oversized file, stale or modified notebook data,
   malformed topology and unexpected model declarations. Previously
   completed results must remain recoverable after each refusal.
6. Import the same file into a new browser context and export again. Compare
   the canonical records byte for byte. Exercise narrow mobile layout
   at 390 CSS pixels and desktop at 1,390 CSS pixels. Reject uncaught
   JavaScript errors and page-level horizontal overflow at both widths.

The intended controls evaluate the local presentation and its connection to
the model. They do not address independent physical validation, mathematical
error bounds or transfer between real hosts. A checkpoint in this page saves
the viewing position of a completed run. It does not promise partial solver
recovery. The baseline browser controls are one-shot observations.
