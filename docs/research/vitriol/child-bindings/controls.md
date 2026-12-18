# Admission and dispatcher fault controls

Review target `8a78a6f17ca88c3fc910fd90f050d5804c9c2424`.

Initial analytical totals have an upper bound of 1/40 mol/L each.
Use exact decimal ratios of round-tripping numbers. Both the supplied
and projected declaration must pass. Keep the existing numerical slack
for computed samples distinct. On this baseline the direct spatial
route modeled 0.0025000000000000005 mol in 0.1 L while world admission
refused. The optional conditional and propagated pH bounds were both
ENCLOSED. This is an input domain disagreement, independent of the
small size of the error or the pH certificate's mathematical validity.

Test both analytical totals, both activity laws, and three distinct
rounding cases. Reject the first excess above 0.0025 mol in 0.1 L.
Keep the exact endpoint 0.00355 mol in 0.142 L even when multiplying
0.142 by 0.025 underestimates it in binary64. Reject 0.0027000000000000006
mol for edge 0.1 m and thickness 0.010800000000000002 m despite the
rounded cell volume being large enough. Compare world, native field,
geometry and the acid stock bridge where applicable.

Inject a successful sibling solve with the same totals but different
locations. Check the delegated tracer beneath aqueous equilibrium and
the field beneath geometry. Demand an early refusal under both ordinary
substitution and an in-place request mutation. Reject stale child
sources, changed dispositions, empirical and uncertainty claims,
incorrect specification pins and damaged results. A new self-hash
must not confer source or scope authority. Preserve the existing
world guard. These are trusted software fault tests. They do not assume
that a hostile Python interpreter can be made trustworthy.

## Local scope of #204

The original [unsuccessful run](first.txt) and [corrected injection](red.txt)
include the downstream stock bridge. The standalone world compiler has no
stock bridge, so its corresponding three endpoint checks exercise the
world declaration directly. See the stock PR for the additional route.
