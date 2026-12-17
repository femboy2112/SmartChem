# Documentary screen for independent speciation measurements

This source-only screen starts from
`4ee8b046f1936a849c07b8200ed5bcf351b6e596`. It applies the original
[VITRIOL §4](../../../OPERATION_VITRIOL_2_0.md#4-independent-measurement-campaign-critical-path)
and VITRIOL II E1–E4, charter revision
`15729f34f3dcf14b93f4f31ea1ca541a284b3b89`. No candidate outcome,
comparison, fitted parameter, threshold, or model score may be used
to decide eligibility. This is a discovery filter only. A future
preregistration and independent review are required before a holdout run.

## Scope before discovery

Seek independent primary measurements of aqueous acid-base speciation
or dissociation at room temperature, preferentially acetate in water or
dilute aqueous reference materials with methods outside Harned-cell and
Bates–Guggenheim calibration. Screen optical, NMR, direct conductivity
or other unshared observables. Prefer measured ratios of species to
thermodynamic constants inferred by extrapolation. Include primary
methods describing other relevant dilute solutions as leads when
their domain can be matched without inventing physics.

Read title, provenance, methods and direct table metadata. Mask numeric
responses and avoid model evaluation. Preserve byte pins and identify
previous exposure. Supplements, instrument standards, conversions,
fitted endpoint spectra, reprints and data compilations can carry common
lineage. Keep authors' budgets distinct from compiler annotations.
Exclude reused NIST 191d/186g comparisons, calibration data and the
previously screened [ThermoML leads](../ii/THERMOML.md) as new holdouts.

## Conditions for further review

- Require traceable study, version, byte-level source and use terms.
- Require the exact composition and solvent including isotope,
  counterions, contaminants and co-solutes, amount basis and its
  conversion, temperature and uncertainty, equilibration and relevant
  boundaries. For acetate at 298.15 K apply the exact source-temperature
  admission in `aqueous_equilibrium.py` and the actual activity-model
  domain. A closed nonvolatile model needs evidence that gas exchange or
  losses are immaterial. Do not equate an unreported pressure to an
  experimentally controlled one.
- Require independent preparations or equilibrations with replicate
  count and identity, per-condition measured response definition and
  uncertainty with stated interpretation. Separate independent sampling,
  instrument averaging and systematic calibration. Require a valid
  bridge between the observed signal and the model observable.
- Require provenance independent of calibration and fitted constants,
  plus an exposure audit. Exclude a fraction assigned using the tested
  equilibrium law, a tabulated dissociation constant or a pH calibration
  with unverified shared metrology. Unresolved overlaps remain unknown.
- Keep all reversals, exclusions and retrieval failures visible.
  Pass unresolved candidates to documentary review only. Never mark
  missing evidence as a successful experiment. No registry update,
  validation claim or release advancement belongs to this screen.
