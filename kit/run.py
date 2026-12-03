#!/usr/bin/env python3
"""Push one integral ternary quadratic form through the whole pipeline.

usage:  python3 run.py '[[a,b,c],[b,d,e],[c,e,f]]' [--L 12] [--T 7] [--hfem 0.1]
                         [--rstar 1.2] [--work DIR] [--no-cert]

Stages (each writes a json file in the work dir; report.json collects them):
  1 arithmetic      det, Smith, signature, ramified primes, disc of the maximal order, genus
  2 order           a quaternion algebra (a,b) with the same ramification + a maximal order
  3 index           [O_max : C0(Q)] as a module, and the unit index via residue counting
  4 surface         norm-1 units, Dirichlet domain, side pairings, vertex cycles, area, genus
  5 loops           closed geodesics up to length L with multiplicities (class-number formula)
  6 spectrum        P2 finite elements on the glued tile at three mesh sizes
  7 trace formula   Selberg balance with Gaussian test functions
  8-9 certificate   interval-arithmetic proof that no eigenvalue lies in (0, 1/4] (and up to 1/4+r*^2)

Controls (known-bads that must make noise):
  K1 drop the shortest loop from the geometric side   -> balance must break
  K2 certify past the computed lambda_1                -> certificate must FAIL
  K3 orbit/area: Dirichlet area must equal Gauss-Bonnet area to 1e-6
  K4 (cone points only) drop the elliptic terms -> balance breaks AND certificate flags B<0
  Refusals: det > 60 digits, definite forms, split (isotropic) algebras.
"""
import json, os, sys, subprocess, math, argparse, time, shutil
from fractions import Fraction as Fr
KIT = os.path.dirname(os.path.abspath(__file__))

ap = argparse.ArgumentParser()
ap.add_argument('Q'); ap.add_argument('--L', type=float, default=12); ap.add_argument('--T', type=float, default=7)
ap.add_argument('--hfem', type=float, default=0.1); ap.add_argument('--rstar', type=float, default=1.2)
ap.add_argument('--work', default=None); ap.add_argument('--no-cert', action='store_true')
A = ap.parse_args()
Q = json.loads(A.Q)
work = A.work or os.path.join(os.getcwd(), 'run_' + '_'.join(str(x) for r in Q for x in r).replace('-', 'm'))
os.makedirs(work, exist_ok=True)
for f in os.listdir(KIT):
    if f.endswith('.py') and f != 'run.py':
        dst = os.path.join(work, f)
        if os.path.lexists(dst): os.remove(dst)
        os.symlink(os.path.join(KIT, f), dst)
json.dump(dict(Q=Q, L=A.L, hfem=A.hfem), open(os.path.join(work, 'cfg.json'), 'w'))
R = dict(Q=Q, stamps={}, controls={}, notes=[], secs={})
def stamp(k, v, why): R['stamps'][k] = [v, why]; print(f"  [{v:5}] {k}: {why}", flush=True)
def sh(*args, timeout=3600):
    t = time.time(); p = subprocess.run([sys.executable, *map(str, args)], cwd=work, capture_output=True, text=True, timeout=timeout)
    R['secs'][args[0]] = round(time.time() - t, 2)
    if p.returncode: raise RuntimeError(f"{args[0]} failed:\n{p.stdout[-1500:]}\n{p.stderr[-1500:]}")
    return p.stdout
def J(f): return json.load(open(os.path.join(work, f)))
def done():
    json.dump(R, open(os.path.join(work, 'report.json'), 'w'), indent=1)
    print("report:", os.path.join(work, 'report.json')); sys.exit(0)

print("stage 1  arithmetic")
try: sh('stage1_arith.py')
except RuntimeError as e:
    stamp('input', 'DEAD', 'refused at stage 1: ' + str(e).splitlines()[1][:160]); done()
s1 = J('stage1.json'); R['stage1'] = s1
if s1.get('STOP'): stamp('input', 'DEAD', 'refused at stage 1: ' + s1['STOP']); done()
if not s1['indefinite']: stamp('input', 'DEAD', 'definite form: no Fuchsian group (the unit group is finite)'); done()
if not s1['ramified_finite']: stamp('input', 'DEAD', 'algebra is split (M2(Q)): surface has cusps, outside this kit'); done()
stamp('arithmetic', 'LIT', f"det {s1['det']}, ramified {s1['ramified_finite']}, disc {s1['disc_max']}, genus {s1['genus_max']}, 4|det|/disc = {s1['law_4det_over_disc']}")

print("stage 2  quaternion order")
sh('stage2_order.py'); cfg = J('cfg.json'); R['stage2'] = dict(a=cfg['a'], b=cfg['b'], E=cfg['E'], disc=cfg['disc_check'])
stamp('order', 'LIT' if cfg['disc_check'] == s1['disc_max'] else 'DEAD', f"(a,b)=({cfg['a']},{cfg['b']}), reduced disc {cfg['disc_check']} vs {s1['disc_max']}")

print("stage 3  index of the Clifford order")
sh('stage3_maxorder.py'); sh('stage3_unitindex.py'); s3a = J('stage3a.json'); s3b = J('stage3b.json'); R['stage3'] = dict(s3a, unit=s3b)
ok3 = all(v['stable'] for k, v in s3b.items() if k != 'index')
stamp('index', 'LIT' if ok3 else 'AMBER', f"module index {s3a['module_index']}, unit index {s3b['index']}" + ('' if ok3 else ' (a local ratio did not stabilise)'))

e2, e3 = s1['e2'], s1['e3']
print("stage 4  units and Dirichlet domain")
T = A.T
while True:
    dj = os.path.join(work, 'dom.json')
    if os.path.exists(dj): os.remove(dj)
    sh('stage4_units.py', T); X = 2 * math.cosh(T); out = sh('stage4_domain.py', 'units.txt', X)
    if not os.path.exists(dj):          # polygon not yet closed: not enough units, raise the radius
        if T >= 16: stamp('domain', 'DEAD', f'domain did not close by T={T}'); done()
        T += 1; continue
    D = J('dom.json')
    if 2 * D['Rmax'] <= T + 1e-9: break
    if T >= 16: break
    T = max(T + 1, math.ceil(2 * D['Rmax']))
area_pi = D['area'] / math.pi; target = float(Fr(s1['area_over_pi']))
gen_line = [l for l in out.splitlines() if 'genus' in l]
R['stage4'] = dict(T=T, Rmax=D['Rmax'], sides=len(D['K']), area_over_pi=area_pi, units=D['units'], euler=gen_line[-1] if gen_line else None)
stamp('domain', 'LIT' if 2 * D['Rmax'] <= T + 1e-9 else 'AMBER', f"{len(D['K'])} sides, 2Rmax={2*D['Rmax']:.3f} <= T={T}" + ('' if 2 * D['Rmax'] <= T + 1e-9 else ' (exactness gate NOT met)'))
R['controls']['K3_area'] = dict(dirichlet=area_pi, gauss_bonnet=target, ok=abs(area_pi - target) < 1e-6)
stamp('area', 'LIT' if R['controls']['K3_area']['ok'] else 'DEAD', f"Dirichlet {area_pi:.9f}π vs Gauss–Bonnet {target}π")
if not R['controls']['K3_area']['ok']:
    stamp('stop', 'DEAD', 'area check failed: the tile is wrong, so nothing downstream is computed on it'); done()
TORS = bool(e2 or e3)
if TORS:
    R['notes'].append(f"cone points: e2={e2} of order 2, e3={e3} of order 3; elliptic terms enter stages 7 and 9 (H449). The domain's printed Euler count is not a genus here.")
    stamp('cones', 'LIT', f"e2={e2}, e3={e3}: elliptic terms switched on")

print("stage 5  loops")
sh('stage5_loops.py', A.L); lp = J('loops.json'); R['stage5'] = dict(L=A.L, classes=len(lp), shortest=min(x[1] for x in lp))
print("stage 6  spectrum (P2 FEM, 3 meshes)")
hs = [round(A.hfem * 2, 4), round(A.hfem * 1.4, 4), A.hfem]
NEIG = max(40, math.ceil(12 * float(Fr(s1['area_over_pi'])) / 4) + 20)   # Weyl: enough notes that the sigma=2 tail is < 1e-9 (H452)
for h in hs: sh('stage6_fem.py', h, 'p2', NEIG, 'klein')
sp = J(f'spec_klein_p2_{A.hfem}.json'); vals = sorted(sp['vals']); lam1 = vals[1]
R['stage6'] = dict(meshes=hs, dofs=sp['dofs'], lambda1=lam1, first=vals[:6], fem_area_over_pi=sp['area'] / math.pi)
print("stage 7  trace formula balance")
sh('tf.py'); tf = J('tf.json'); bal = tf['2.0']; R['stage7'] = {k: dict(resid=v['resid'], drop=v['drop_loop'], shift=v['shift_l1']) for k, v in tf.items()}
ok7 = abs(bal['resid']) < 1e-3; R['controls']['K1_drop_loop'] = dict(resid=bal['resid'], drop=bal['drop_loop'], ok=abs(bal['drop_loop']) > 100 * abs(bal['resid']) + 1e-3)
stamp('balance', 'LIT' if ok7 else 'AMBER', f"σ=2 residual {bal['resid']:+.2e} (λ1 ≈ {lam1:.5f})")
stamp('K1', 'LIT' if R['controls']['K1_drop_loop']['ok'] else 'DEAD', f"drop shortest loop → {bal['drop_loop']:+.4f} (must dwarf the residual)")
if TORS:
    sh('tf.py', '--no-elliptic'); r4 = J('tf.json')['2.0']['resid']; sh('tf.py')
    R['controls']['K4_drop_elliptic_balance'] = dict(resid=r4, ok=abs(r4) > 100 * abs(bal['resid']) + 1e-3)
    stamp('K4a', 'LIT' if R['controls']['K4_drop_elliptic_balance']['ok'] else 'DEAD', f"drop the cone-point terms → balance off by {r4:+.4f}")
if A.no_cert: done()

print("stage 8-9  certificates (interval arithmetic)")
rs = round(min(A.rstar, math.sqrt(max(lam1 - 0.25, 0)) * 0.9), 2)
rbad = round(math.sqrt(lam1 - 0.25) * 1.05, 2)
sh('stage8_opt.py', A.L / 2, 0, f"{rs:.2f}", f"{rbad:.2f}")
def cert(cf, r):
    args = ['stage9_certify.py', cf, 0, 4000] + ([f"{r:.2f}", 2000] if r > 0 else [])
    out = sh(*args); c = J('cert.json'); c['line'] = [l for l in out.splitlines() if 'certified' in l.lower()][-1]; return c
c0 = cert('c_0.0.npy', 0); stamp('cert_1/4', 'LIT' if c0['ok'] else 'AMBER', c0['line'])
c1 = cert(f"c_{float(f'{rs:.2f}')}.npy", rs); stamp('cert_real', 'LIT' if c1['ok'] else 'AMBER', c1['line'])
cb = cert(f"c_{float(f'{rbad:.2f}')}.npy", rbad)
R['controls']['K2_past_lambda1'] = dict(r=rbad, lam=0.25 + rbad ** 2, certified=cb['ok'], ok=not cb['ok'])
stamp('K2', 'LIT' if not cb['ok'] else 'DEAD', f"certify past λ1 (to {0.25+rbad**2:.3f}) → {'refused, as it must' if not cb['ok'] else 'CERTIFIED — the gate is broken'}")
if TORS:
    out = sh('stage9_certify.py', 'c_0.0.npy', 0, 4000, '--no-elliptic'); c4 = J('cert.json')
    R['controls']['K4_drop_elliptic_cert'] = dict(consistent=c4['consistent'], certified=c4['ok'], ok=(not c4['ok']) and (not c4['consistent']))
    stamp('K4b', 'LIT' if R['controls']['K4_drop_elliptic_cert']['ok'] else 'DEAD', "certify without cone-point terms → " + ('B < 0, flagged INCONSISTENT and refused' if R['controls']['K4_drop_elliptic_cert']['ok'] else 'NOT caught'))
R['stage9'] = dict(quarter=c0['ok'], real=dict(r=rs, lam=0.25 + rs ** 2, ok=c1['ok']))
done()
