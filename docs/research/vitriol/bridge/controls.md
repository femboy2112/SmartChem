# Formal input bridge controls

Freeze before implementation on `474adda2da4e446d851e4e0858a0d9ad2104ee2c`.
Support one formal proton relocation on neutral, isotope-unspecified
acetic acid and water. One acid molecule and one water are required
together. Require reciprocal recovery of the exact stock, including
unused copies. Freeze the explicit input order C C O O H H H H O H H.
Move H7 from O3 to O8. O3 loses one unit of charge, O8 gains one.
Product order is acetate then hydronium. Require source-to-target map
[0,1,2,3,4,5,6,10,7,8,9] and corresponding inverse. Check all atom labels,
localized bonds and charges against an independent hand graph. Cross-check
the four explicit-H graphs with RDKit when installed.

The only transferable identity is the original neutral, unlabelled
acetic acid input. The caller must provide its matching aqueous stock
identity, positive dose and location in a separately admitted acetate
or exchange declaration. Formal copy counts never set a molar dose.
Require exact unit equivalence at 10 mmol, 10000 umol and 0.01 mol.
Recheck the original world before edits and the projected one afterward.
Only the requested acid row may change. Retain the prior row if replaced.
Record the water and product projection losses. No solve may execute.

Mutate oxygen sites, charge shifts, map multiplicity, bonds and isotope
labels. Refuse missing water, the existing labelled lactate provider's
acid alias, formula-only and same-formula alternatives, wrong phase, units,
location, out-of-domain concentrations, bool aliases, invalid original
world, stale source and newly self-hashed output alterations. Require
NO_MODEL and no world for rate inference. Test both acetate and exchange
model families and fail on any unexpected trajectory or parameter edits.
