# Independent hostile world checks

Frozen against e63d7b849e72508b0ebf4ad0ae51a48a61710f40 before running
the probes. This suite uses a single cell independent of the demos, two
coincident law families and raw input bytes to the same worker the browser
uses. The only modeled assertions are about admission, identity and
provenance. No measurement or solver qualification is attempted.

* Use independently specified signed decimal rationals for equivalent
  inventory units and the absolute binary64 projection error. An equivalent
  declaration may share a native record but changing units must preserve
  a distinct outer identity. A changed unit without a corresponding amount
  correction must either change native quantities or fail. Check exact
  concentration, dose floor, and geometric volume constraints.
* Over-precise decimal tokens on the wrong side of a declared threshold
  must either be refused or retain the distinction with an explicit
  precision boundary. Try 100000.000000000001 umol versus 100000.0 umol,
  0.00999999999999999999 umol versus 0.01 umol, 298.15000000000000001 K,
  and 1.000000000000000001 mmol as a modified imported record. Arithmetic
  over a rounded JSON number cannot recover the original decimal.
* Refuse higher-authority client claims, matter in the wrong compartment,
  guessed provider aliases, a stock code in another family's law, hidden
  kinetics, unrecognized units and malformed observation requests. Empty
  declared stock is distinct from a required omitted material.
* Check that the native child corresponds to the projected source, that
  independently rehashed nested record substitution fails, and that replay
  binds an external expected pin. Challenge an accidental wrong child
  return separately from hostile file imports. Treat process compromise
  as out of scope.
* Keep both positive controls and failures, including unanticipated
  rejections. Recheck the same cases after any fix.
