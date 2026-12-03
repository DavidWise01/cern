# STAGE 1: arithmetic of the form Q (exact). Refuses forms whose determinant can't be factored quickly.
from fractions import Fraction as Fr
import json, sys, itertools, math
from math import gcd
from functools import reduce
from sympy import factorint, Matrix
from hm_core import iso_p
cfg=json.load(open('cfg.json')); Q=cfg['Q']
M=Matrix(Q); D=int(M.det()); rep={}
assert M==M.T and D!=0, "Q must be symmetric and nondegenerate"
d1=reduce(gcd,[abs(x) for x in sum(Q,[])])
mins=[int(M.extract(list(r),list(c)).det()) for r in itertools.combinations(range(3),2) for c in itertools.combinations(range(3),2)]
d12=reduce(gcd,[abs(x) for x in mins]); rep.update(det=str(D),d1=d1,d2=d12//d1,d3=abs(D)//d12)
# signature exactly: char poly is real-rooted, so Descartes' sign count is exact
from sympy import symbols as _s, Poly as _P
_x=_s('x'); _cp=_P(M.charpoly(_x).as_expr(),_x).all_coeffs()
_nz=[c for c in _cp if c!=0]; pos=sum(1 for u,v in zip(_nz,_nz[1:]) if (u>0)!=(v>0)); rep['signature']=[pos,3-pos]
if len(str(abs(D)))<=300:
    import numpy as _np; rep['eigenvalues']=sorted(_np.linalg.eigvalsh(_np.array(Q,dtype=float)).tolist())
if len(str(abs(D)))>60:
    rep['STOP']=f"det has {len(str(abs(D)))} digits: factoring not attempted. Every question that needs the ramification set (the 'deed') is undecidable here."
    json.dump(rep,open('stage1.json','w'),indent=1); print(json.dumps(rep,indent=1)); sys.exit(0)
fD={int(k):v for k,v in factorint(abs(D)).items()}; rep['det_factored']={str(k):v for k,v in fD.items()}
ps=sorted(set(fD)|{2})
ram=[p for p in ps if not iso_p(Q,p)]; rep['ramified_finite']=ram
indef=0<pos<3; rep['indefinite']=indef
rep['anisotropic_over_Q']=bool(ram) or not indef
disc=1
for p in ram: disc*=p
rep['disc_max']=disc
def kron(dd,p):
    if p==2: return 0 if dd%2==0 else (1 if dd%8 in (1,7) else -1)
    r=pow(dd%p,(p-1)//2,p); return 0 if dd%p==0 else (1 if r==1 else -1)
if indef and ram:
    e2=1;e3=1;A=1
    for p in ram: e2*=1-kron(-4,p); e3*=1-kron(-3,p); A*=p-1
    from fractions import Fraction as Fr
    g=1+Fr(A,12)-Fr(e2,4)-Fr(e3,3)
    rep.update(e2=e2,e3=e3,area_over_pi=str(Fr(A,3)),genus_max=str(g),torsion_free=(e2==0 and e3==0))
rep['law_4det_over_disc']=str(Fr(4*abs(D),disc)) if True else None
json.dump(rep,open('stage1.json','w'),indent=1); print(json.dumps(rep,indent=1))
