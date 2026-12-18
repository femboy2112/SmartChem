# Independent channel references · acceptance before implementation

Base d190e00654d9918d77e13e6b5e27268d83cf36f2. Source-only verification of
the admitted, piecewise constant synthetic tracer equations, including
simultaneous reaction and transport. No measured holdout. The native field
records instantaneous face rates and stage boundary totals. An integral
reference must not masquerade as a stored internal transfer or use the
saved amount increments to infer individual channels.

Require an interval for each named integral per sample gap. Use signed
tail to head for the two mobile species, separate nonnegative reaction
directions, positive feeds and negative exits. Every closed face must have
exact zero integrated transfer even across a valve change. Require
chronology, source, input and output replay and exact local interval
balance compatibility. Reject omitted, reordered, negated, substituted and
rehashed data and stale inputs. Fail closed on insufficient work or radius
without providing partial history.

1. Two-cell switch from equal-time closed to open and back with a right
   stock only. Compare a negative integrated flux to a scalar exponential
   computed with at least 60 decimal digits. Include unequal volume and
   conductance scales, zero channels and a nonzero start time.
2. Single-cell reversible conversion plus independent solid release,
   and an open one-cell stock. Check individual one-way channels,
   including flows cancelling at equilibrium. Check zero-rate limits.
3. Coupled 2×2 asymmetric source, exit, release, reaction and switch.
   Independently integrate all channels by augmenting the state with
   individual accumulators using DOP853. Require agreement within 1e-12
   mol plus the reference interval. Include a reaction-free and a
   disconnected case. Require agreement of interval outputs across
   native splitting choices for the same continuous problem.
4. Require identical sparse and direct Taylor witnesses including logical
   product counts. Preserve a stiff failure probe. Replay default and
   monolithic records from CLI. Measure resource use including slower
   paths. No threshold for a speed claim.

Interpretation of the intervals is conditional on the represented model
and input bits. Numerical enclosures concern the unsplit finite-volume
system. Neither empirical prediction, accuracy of physical constants nor
continuum discretization error is under test.
