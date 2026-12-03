LMAX=float(__import__('json').load(open('cfg.json'))['L'])
import json,math,numpy as np,glob,sys
from scipy.integrate import quad
loops=json.load(open('loops.json'))
from fractions import Fraction as _F
A4=float(_F(json.load(open('stage1.json'))['area_over_pi'])/4)
def hfun(r2,s):  # r2 = r^2 (may be negative)
    return math.exp(-s*s*r2/2)
def spectral(vals,s): return sum(hfun(l-0.25,s) for l in vals)
def ident(s): return 2*A4*quad(lambda r:r*math.exp(-s*s*r*r/2)*math.tanh(math.pi*r),0,40/s,limit=400)[0]
_s1=json.load(open('stage1.json')); E2=int(_s1.get('e2',0)); E3=int(_s1.get('e3',0))
NOELL='--no-elliptic' in sys.argv
def ell_terms():
    # (weight, a): per cone point of order m, sum over k=1..m-1 of 1/(4m sin(pi k/m)) * int h(r) cosh(pi(1-2k/m) r)/cosh(pi r) dr
    out=[]
    for m,cnt in ((2,E2),(3,E3)):
        for k in range(1,m): out.append((cnt/(4*m*math.sin(math.pi*k/m)),1-2*k/m))   # even part of Hejhal's e^{-2pi k r/m}/(1+e^{-2pi r}) form
    return out
def elliptic(s):
    if NOELL: return 0.0
    return sum(w*2*quad(lambda r:hfun(r*r,s)*math.cosh(math.pi*a*r)/math.cosh(math.pi*r),0,40/s,limit=400)[0] for w,a in ell_terms() if w)
def g(u,s): return math.exp(-u*u/(2*s*s))/(s*math.sqrt(2*math.pi))
def geom(s,drop=None):
    tot=0
    for t,l,m in loops:
        if drop and abs(l-drop)<1e-9: continue
        k=1
        while k*l<LMAX:
            tot+=m*l*g(k*l,s)/(2*math.sinh(k*l/2)); k+=1
    return tot
specs={}
for f in sorted(glob.glob('spec_*.json')):
    d=json.load(open(f)); specs[d['h']]=sorted(d['vals'])
hs=sorted(specs)
out={}
for s in (2.0,2.5,3.0):
    I=ident(s); G=geom(s); El=elliptic(s); rhs=I+G+El
    Sh={h:spectral(specs[h],s) for h in hs}
    # fit a + b h^2 (+ c h^4 if >=3 pts)
    H=np.array(hs); Y=np.array([Sh[h] for h in hs])
    fits={}
    X2=np.vstack([np.ones_like(H),H**2]).T; fits['lin(last2)']=np.linalg.lstsq(X2[:2],Y[:2],rcond=None)[0][0]
    X3=np.vstack([np.ones_like(H),H**2,H**4]).T; fits['quad(last3)']=np.linalg.lstsq(X3[:3],Y[:3],rcond=None)[0][0]
    fits['quad(all4)']=np.linalg.lstsq(X3,Y,rcond=None)[0][0]
    best=fits.get('quad(last3)',fits.get('lin(last2)'))
    err=abs(fits.get('quad(last3)',best)-fits.get('lin(last2)',best))
    # known bads on the extrapolated spectrum: shift lambda1 by +0.05 -> change in spectral side
    l1=sorted(specs[hs[0]])[1]
    dl1=hfun(l1+0.05-0.25,s)-hfun(l1-0.25,s)
    Gdrop=geom(s,drop=min(x[1] for x in loops))
    out[s]=dict(ident=I,geom=G,ellip=El,rhs=rhs,spec_by_h={str(h):Sh[h] for h in hs},fits=fits,spec=best,resid=best-rhs,fit_spread=err,shift_l1=dl1,drop_loop=Gdrop-G,lam_max=max(specs[hs[-1]]))
    print(f"σ={s}: identity {I:.5f}  elliptic {El:.5f}  loops {G:.5f}  RHS {rhs:.5f} | spectral by h { {h:round(Sh[h],5) for h in hs} } -> extrap {best:.5f} (fit spread {err:.5f})  RESIDUAL {best-rhs:+.5f} | known-bad: shift λ1 +0.05 → {dl1:+.5f}; drop shortest loop → {Gdrop-G:+.5f}")
json.dump(out,open('tf.json','w'),indent=1)
