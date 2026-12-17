# Local conservation, Green diagnostics and the limits of a balanced solve

SmartChem baseline `68d35dc0f7a13a70a46516d94a8260123aa41f17`. Mathematical donor at SUCC `58fc90ef24ef75d0dd070b023979db06a1524b5d`. The donor's boundary-sensitive quadratic forms and Schur source contracts motivated the construction. The chemical instrumentation and checker are original and run without SUCC. [SUCC Green donor](https://github.com/femboy2112/SUCC/blob/58fc90ef24ef75d0dd070b023979db06a1524b5d/observational_succ/carry_defect_energy.py) · [SUCC Schur donor](https://github.com/femboy2112/SUCC/blob/58fc90ef24ef75d0dd070b023979db06a1524b5d/observational_succ/observer_schur.py)

## Source-bound coupled ledger

Let an inventory slot index a compartment and its declared species, including phase. Each active transfer has one ordered channel, with tail `−1` and head `+1` in its incidence column. Reaction columns contain the signed stoichiometric coefficients at their own compartment. Every external port records signed molar exchange into its slot. A drain has a negative integral in the zero-reservoir control. For any accepted subflow the local balance residual in moles is

\[
  \delta = n_1-n_0-N\xi-Bj-q.
\]

The inherited coupled-world stepper orders the subflows. The instrumented BDF integrates the sandbox's inventory RHS together with signed boundary flux, reaction extents and oriented transfers as separate state coordinates. The extra coordinates can affect BDF's error norm and step choice. The unit tests compare the same coupled-world request with its uninstrumented endpoint to the declared acceptance tolerance.

A separate checker assembles the affine generator and a second block that integrates its state, then propagates each observed subflow with a dense matrix exponential. This checker derives its channel predictions from the declaration and its stock endpoint independently of the BDF execution. Positive and negative feed, sink and flow comparisons all use the same molar basis. The digest binds the expected kernel certificate, initial inventory, scheme, duration, step count, tolerances and ledger units. The checker also binds stage order and requires a single continuous inventory history. An altered continuation is refused even if its last frame looks plausible. The expected world and inputs come from the caller. The digest and replay provide reproducible content authentication under those inputs. Experimental source validation requires independent evidence.

The domain is the bounded concrete sandbox coupled world with built-in first-order mass action in each active direction, fixed interfaces and affine external boundaries, and no fast-equilibrium projection or bulk exchange. Each segment is one fixed world. Embedded solves and their replay comparison use floating-point arithmetic. The tolerance is an acceptance threshold against this declared computational reference. Its measured agreement supplies no rigorous truncation or physical prediction bound. [Instrumented ledger and reference](../../../experiments/sandbox_foundation/green_coupled.py)

## Green theorem and independently checkable witnesses

Use the finite oriented graph of inventory slots and the unit edge metric. Graph edges connect slots that the declared transport can actually link. Explicitly retain disconnected and immobile slots. Define \(L=BB^\mathsf T\), and write \(\delta=h+d\), with \(h\) equal to each component's mean residual and \(d\) component-centered. For every finite graph as constructed here, \(\ker B^\mathsf T\) is exactly the component constants. This follows from equality of potentials at both ends of every edge and propagation along graph walks. Thus \(\operatorname{range} B\) is exactly the component-centered subspace, and an exact correction for the full \(\delta\) exists precisely when \(h=0\).

Choose a potential \(u\) with one ground vertex fixed to zero per component, and solve \(Lu=d\). Then \(z=B^\mathsf T u\) has \(Bz=d\). For any other feasible correction \(z+v\), \(Bv=0\) and \(\langle z,v\rangle=\langle u,Bv\rangle=0\). Therefore \(z\) is the unique minimum-norm correction and

\[
  J=\|z\|_2^2=\langle u,d\rangle=\langle d,L^+d\rangle .
\]

Here \(L^+\) is the inverse on the centered subspace with component-constant kernel. In bra-ket notation the two views are \(J=\langle d|L^+|d\rangle=\langle z|z\rangle\). This is a squared molar flow correction, with unit \(\mathrm{mol}^2\). The reported harmonic residual travels alongside \(J\). For two disconnected isolated vertices with residual \((+1,-1)\) the global residual and \(J\) both vanish, yet the full residual is uncorrectable. On a unit path, opposite unit residuals separated by \(k\) edges force one unit of correction through each of those edges and yield \(J=k\).

The exact verifier checks the mean, grounding, divergence, gradient and norm equations without running the solver or Gaussian elimination. It works on exact rational values decoded from the recorded binary64 inputs. Independently, rectangular SVD least squares recovered the same minimum flow in the control with parallel edges and disconnected components and on 175 generated graphs. Graph divergence cannot detect a cycle. Projecting an edge-wise discrepancy onto the divergence-free subspace and checking all ordered channels against a source-derived replay exposes that information. In the square control, an added cycle of \(1/8\) mol on four directed edges leaves every residual exactly zero and fails replay. [Exact diagnostics](../../../experiments/sandbox_foundation/green_residual.py) · [Independent controls](../../../experiments/sandbox_foundation/tests/test_principia_green.py)

## Exact reduction and an adaptive diagnostic

Grounding gives a positive-definite system on all non-grounded vertices. For a retained/interior split \(\begin{pmatrix}A&C\\ C^\mathsf T&D\end{pmatrix}(u,v)^\mathsf T=(f,g)^\mathsf T\), exact elimination gives the retained system with matrix \(A-CD^{-1}C^\mathsf T\) and source \(f-CD^{-1}g\). The retained matrix is positive definite by minimizing the full quadratic over \(v\). Reconstruction gives \(v=D^{-1}(g-C^\mathsf T u)\). The prototype carries both the source shift and the reconstruction, then applies the independent full-system Green checker. An adversarial control places all positive forcing on the eliminated coordinates. Ignoring that forcing would erase a nonzero retained potential.

A source-bound trial potential gives a separate bound for approximating the diagnostic. In a connected component with \(k\) slots, a grounded potential difference \(w_i\) along a simple path is a sum of at most \(k-1\) edges. Cauchy–Schwarz gives \(\sum_i w_i^2\le k(k-1)\|B^\mathsf T w\|_2^2\). Hence if \(r\) is the centered Laplacian residual on non-grounded slots, the squared flow error is at most \(k(k-1)\|r\|_2^2\) in that component. This is a rational certificate for a trial applied to this exact graph and source residual. In the implementation the summed bound uses each component's own size.

For any trial \(v\), the dual value \(2\langle d,v\rangle-\|B^\mathsf T v\|^2\) is a lower bound for \(J\), differing from it by exactly \(\|B^\mathsf T(u-v)\|^2\). Adding the grounded error bound yields an upper bound. The threshold probe computes supported trial potentials on successively larger sets of free slots and stops when the accumulated interval decides the centered-stress budget. If the supplied apertures cannot decide it, the result is `UNRESOLVED`. Component means must be checked separately. Exact Schur elimination presently uses dense rational arithmetic. There is no measured acceleration from the Schur path in this prototype.

## Executed discrimination and negative result

| Scheme and steps | Max local balance residual, mol | Max final inventory error vs unsplit affine propagation, mol |
|---|---:|---:|
| Monolithic, 2 | 3.943e−15 | 4.722e−12 |
| Lie, 2 | 2.211e−15 | 2.754e−3 |
| Strang, 2 | 2.182e−15 | 6.767e−4 |
| Strang, 8 | 1.456e−16 | 4.381e−5 |

All four held-out six-cell histories passed ordered channel checks. The case contains a reaction, an open valve, a closed wall, differing species conductances, a feed and a drain. Tiny Green stress coexists with sizable splitting error. Conservation detects accounting errors even when global component checks cancel them. Time or mesh adaptivity for physical state error requires an additional contract for the solver and requested observations. An exact balance check supplies no such bound.

Single-process record elapsed time ranged from 0.052 s to 0.155 s, independent replay from 0.0007 s to 0.0024 s, and process peak RSS was 71,116 KiB on Linux x86-64 with Python 3.12.14, SciPy 1.17.0 and NumPy 2.3.5. These are scoped observations on one recorded run. [Machine-readable receipt](green_receipt.json)

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m experiments.sandbox_foundation.principia_green_probe
PY="$PWD/.venv/bin/python" OPENBLAS_NUM_THREADS=1 scripts/run_suite.sh experiments/sandbox_foundation/tests/test_principia_green.py
```

| Claim | Status | Next obligation |
|---|---|---|
| Minimum-correction and range law | PROVED LOCAL | Extend to declared positive edge metrics and compare an independent sparse solver. |
| Exact Schur and diagnostic interval | PROVED LOCAL, OBSERVED controls | Compare adaptive graph neighborhoods against exact solutions and record factor reuse costs. |
| Source-bound replay on six-cell affine model | OBSERVED | Challenge matrix/channel agreement on larger sparse fixed-interface worlds. |
| Node balance certifies ordered edge history | REFUTED | Keep edge or valid cycle observations when history is required. |
| Small Green stress bounds splitting error | REFUTED as a standalone criterion | Derive an independent state-error enclosure and validate at matched tolerance. |
| Empirical chemical or transport validity | OPEN | Existing 2.0-alpha requirements need independent boundary measurements and replicates. |

A useful next experiment is a sparse repeated-RHS solve with fixed topology. Retain interface and cycle witnesses, freeze the response tolerance and compare total time and peak memory against the dense exact certificate on unseen graph cuts. Coupling it to an adaptive physical solver additionally requires a separately validated state-error and positivity contract.
