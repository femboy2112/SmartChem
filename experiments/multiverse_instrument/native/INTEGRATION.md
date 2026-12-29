# SmartChem integration decision

SmartChem will integrate experimental Gibson World instruments as optional
external executables consuming bounded, versioned observations from existing
SmartChem experiments. The synthetic heat ledger embeds one pinned observation
file to keep the forcing case independently reproducible. Its control route
handles sample, cell, channel, zoom and provenance selection. SmartChem retains
the input and worker contracts, scientific classification and receipt identity.

An external client leaves Python environment and numerical dependency
selection with SmartChem. It brings a process launch and data transfer cost,
independent failure and restart, and a separate packaging surface for each
opted-in desktop. Prefer a short-lived worker artifact and read-only receipt
handoff for the next slice. Bound input before parsing, accept only the explicit
schema/version, carry worker identity, and show refusal or stale-source status
as such. A future incremental producer must carry observed progress,
cancellation and retained-result status on the same application-owned route.

An in-process binding would give shared address space, a smaller data transfer
surface and tighter lifecycle integration. It would couple native crashes,
memory ownership, Python-version wheels and the Python event loop to the
graphics installation. Reserve the frozen Gibson C ABI v1 for its existing
released contract. Revisit a bounded binding if measurements show that process
launch or artifact transfer is a practical constraint in the chosen workflow.

The existing browser remains available with its current SmartChem science
and controls. Its Chromium runner remains a reference witness. The Rust
fixture’s standalone package is experimental and qualifies the fixed dataset.
Incremental input, recovery, packaging and production distributions have
separate gates.
