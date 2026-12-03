# kit — one ternary form in, one certified surface out

```
python3 run.py '[[-3,1,6],[1,3,-2],[6,-2,2]]'            # full run, ~90 s
python3 run.py '[[...]]' --no-cert                       # stop after the trace balance
python3 run.py '[[...]]' --L 14 --T 8 --hfem 0.07 --rstar 1.3 --work DIR
```

Needs: python3, numpy, scipy, sympy, mpmath, `triangle`. Every stage writes a json file in the work dir. `report.json` collects them, with a LIT / AMBER / DEAD stamp on each.

| stage | script | output |
|---|---|---|
| 1 arithmetic | stage1_arith.py | det, Smith invariants, signature (exact), ramified primes, disc of O_max, e2, e3, area, genus |
| 2 order | stage2_order.py | an algebra (a,b) with the same ramification, and a maximal order E |
| 3 index | stage3_maxorder.py, stage3_unitindex.py | [O_max : C0(Q)] as a module; the unit index from residue counts mod p^k |
| 4 surface | stage4_units.py (+ units.c, compiled on first use; `--python` forces the old search), stage4_domain.py | norm-1 units, Dirichlet domain, pairings, cycles, area, Euler genus |
| 5 loops | stage5_loops.py (+ cls.py) | closed geodesics up to L, with multiplicities from narrow class numbers |
| 6 spectrum | stage6_fem.py | P2 FEM on the glued tile at h, 1.4h and 2h |
| 7 balance | tf.py | Selberg trace formula with Gaussian tests (σ = 2, 2.5, 3) |
| 8–9 proof | stage8_opt.py, exact.py, stage9_certify.py | interval certificate: no eigenvalue in (0, 1/4], then (0, 1/4 + r*²] |

The kit refuses some inputs:

- det over 60 digits: it stops at stage 1.
- definite forms: the unit group is finite.
- split algebras: the surface has cusps.

Cone points (e2 or e3 > 0) are handled since H449: the balance and the certificate both carry the elliptic terms, per cone point of order m, sum over k=1..m-1 of 1/(4m sin(pi k/m)) * integral of h(r) cosh(pi(1-2k/m) r)/cosh(pi r) dr (in u-space: g against 2cos(pi a/2)cosh(u/2)/(cosh u + cos pi a)). A self-glued side in the tile is an order-2 point; a vertex cycle summing to 2pi/3 is an order-3 point.

Each run includes controls (known-bads) that must make noise:

- **K1:** drop the shortest loop. The balance must break.
- **K2:** try to certify past the computed λ₁. The certificate must be refused.
- **K3:** the Dirichlet area must equal the Gauss–Bonnet area.
- **K4** (cone points only): drop the elliptic terms. The balance must break, and the certificate must find B < 0 and refuse (INCONSISTENT).

The certificate refuses any enclosure of B lying entirely below 0. B is a sum of h(r_j) >= 0, so that can only mean a missing or wrong term.

Since H451 the unit search runs in C: Fincke–Pohst over three coordinates, with the fourth solved exactly from nrd = 1 as an integer quadratic. Its cost grows like e^{1.5T}, where the old four-loop search grew like e^{2T}. It gave identical unit sets to the Python search on two surfaces (K6). A failed K3 now stops the run, and T may rise to 16.

Limits:

- FEM eigenvalues are not certified.
- The certificates assume the loop list is complete to length L and the multiplicities are right. Both are checked by the balance, not proved.
- The unit index is read off once two consecutive k give the same ratio. That is a stabilisation test, not a proof of the conductor. For a prime p with p^8 > 4·10^7 only k = 1 fits, and the index is stamped AMBER.
