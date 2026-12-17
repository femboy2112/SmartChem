# Independent synthetic reference for air-saturated fresh water

**Scope.** No post-2010 measurements, candidate data or new holdout evaluation. Only the assigned 6 × 5 synthetic grid was computed. Oxygen in air and oxygen dissolved in pure water at atmospheric equilibrium are the system. The dry-air composition is implicit in the model. The pressure law uses total barometric pressure and subtracts saturated water vapour at water temperature. This does not support arbitrary gas compositions, unknown equilibrium, partial saturation or dissolved solutes outside the chosen zero-salinity slice.

**Equation authority.** USGS Office of Water Quality Technical Memorandum 2011.03, July 13, 2011, [Change to Solubility Equations for Oxygen in Water](https://water.usgs.gov/admin/memo/QW/qw11.03.pdf), downloaded as `usgs-memo.pdf`, 265171 bytes, SHA-256 `3e1c50979cbaadbf88bf832e7a3e14e30b883a438f0e6f50082fec01254eec12`. Re-fetch using `curl -fsSL https://water.usgs.gov/admin/memo/QW/qw11.03.pdf -o usgs-memo.pdf` and verify the hash. Attachment A2 (PDF p. 4) gives the domain and equation (1). A4 (p. 6) transcribes the pre-2010 Benson–Krause law, equations (7) through (11). I checked the extracted text and page image. A10 (p. 12) lists the earlier studies. The [USGS DOTABLES documentation](https://water.usgs.gov/water-resources/software/DOTABLES/) independently documents adoption and the same applicable range. Both sources describe the same model family. No values were requested from DOTABLES.

For 0 ≤ t ≤ 40 °C, T = t + 273.15 kelvin, 0.5 ≤ P ≤ 1.1 atm, and S = 0‰, use natural exponentials.

```
C0 = exp(-139.34411 + 1.575701e5/T - 6.642308e7/T^2 + 1.243800e10/T^3 - 8.621949e11/T^4)
F_S = 1
theta = 0.000975 - 1.426e-5*t + 6.436e-8*t^2
u = exp(11.8571 - 3840.70/T - 216961/T^2)
F_P = (P-u)*(1-theta*P)/((1-u)*(1-theta))
C_mg_per_L = C0*F_S*F_P
```

Here u is the water vapour pressure in atm. The second factor in F_P corrects for nonideal gas behaviour. The C0 formula already represents air equilibrium at 1 atm. Multiplication by a separate air oxygen fraction would be incorrect. Neither an exact dry mole fraction nor general applicability to lab gases was verified here.

**Source family and uncertainty.** The USGS A4 description identifies the simplified fitted expressions as approximations to the authors' thermodynamic calculations. The references below are one lineage. Do not count them as independent measurements of the predictive performance of this law.

* Benson, Krause & Peterson 1979, [DOI 10.1007/BF01033696](https://link.springer.com/article/10.1007/BF01033696). The publisher abstract reports 37 oxygen points from 0 to 60 °C, a 0.018% fit precision (one standard deviation) for an earlier three-term Henry coefficient expression, and oxygen random error below 0.02%. This concerns Henry coefficients. OpenAlex indexes the 1979 paper as referenced by the 1980 paper. The exact experimental subset propagated into each later formula has not been independently audited.
* Benson & Krause 1980, [DOI 10.4319/lo.1980.25.4.0662](https://doi.org/10.4319/lo.1980.25.4.0662), Limnol. Oceanogr. 25, 662–671. The [indexed abstract](https://api.openalex.org/works/https://doi.org/10.4319/lo.1980.25.4.0662) reports approximately 0.02% estimated Henry coefficient accuracy and estimated derived equilibrium accuracy limited by vapour interactions to approximately ±0.07% at 0 °C and 0.04% at 40 °C. No interpolation rule follows from these endpoints.
* Benson & Krause 1984, [DOI 10.4319/lo.1984.29.3.0620](https://doi.org/10.4319/lo.1984.29.3.0620), Limnol. Oceanogr. 29, 620–632. The [indexed abstract](https://api.openalex.org/works/https://doi.org/10.4319/lo.1984.29.3.0620) estimates possible error no greater than ±0.1% for unit standard atmospheric concentrations at 1 atm. This is an author estimate. Confidence level, coefficient covariance, model approximation error and a uniform envelope after pressure correction remain unspecified here. Avoid treating it as a definition of a statistical coverage interval or a rigorous bound. Original journal PDFs could not be retrieved. The USGS publication supplies the operative equations.

**Synthetic discriminator.** `python reference.py > reference.json` uses Python 3.12.14 and mpmath 1.3.0 with exact rational polynomial arithmetic followed by arbitrary precision exponentials, repeated at 100 and 160 decimal places. `python decimal_check.py` independently substitutes into equations (1), (7) and (9)–(11) using Python Decimal at 120 digits. All 30 results agree on rounding to 65 significant figures. Agreement is numerical corroboration for those exact inputs on this published formula. These digits do not describe physical precision.

SHA-256 of `reference.py` is `580b80e4690b91909b1b0029ab09326d0cb5aabb182e397094eb496a49e92c0d`. SHA-256 of `reference.json` is `20d57d7de95cafb28f275060ec5bd711b648ec06d586ed8c41a3a85334a6beef`. Rows carry t in °C, P in atm and mg_L in mg/L, all as decimal strings. Source metadata response hashes refer to the retrieved bytes only, since API responses and HTML can change. Data rights for the journal papers were not established. Do not redistribute their texts on this basis.
