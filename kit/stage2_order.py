from fractions import Fraction as Fr
from itertools import product
from sympy import Matrix, ilcm
from sympy.matrices.normalforms import hermite_normal_form
import json
cfg=json.load(open('cfg.json')); st=json.load(open('stage1.json'))
from hm_core import hilbert
from sympy import factorint as _f
target=st['ramified_finite']
best=None
for a in range(1,120):
    for b in [x for x in range(-120,121) if x]:
        ps=sorted(set(_f(abs(2*a*b)))|{2})
        ram=[p for p in ps if hilbert(a,b,p)==-1]
        if ram==target and (best is None or abs(a*b)<abs(best[0]*best[1])): best=(a,b)
a,b=best
def mul(x,y):
    x0,x1,x2,x3=x;y0,y1,y2,y3=y
    return (x0*y0+a*x1*y1+b*x2*y2-a*b*x3*y3, x0*y1+x1*y0-b*x2*y3+b*x3*y2,
            x0*y2+x2*y0+a*x1*y3-a*x3*y1, x0*y3+x3*y0+x1*y2-x2*y1)
trd=lambda x:2*x[0]
nrd=lambda x:x[0]**2-a*x[1]**2-b*x[2]**2+a*b*x[3]**2
def span(vecs):
    den=ilcm(*[Fr(c).denominator for v in vecs for c in v]) if vecs else 1
    M=Matrix([[int(Fr(c)*den) for c in v] for v in vecs]).T   # columns
    H=hermite_normal_form(M)
    cols=[tuple(Fr(int(H[r,c]),den) for r in range(4)) for c in range(H.shape[1]) if any(H[r,c] for r in range(4))]
    return cols
def closure(B,cap=50):
    for _ in range(20):
        new=span(B+[mul(x,y) for x in B for y in B])
        if max(Fr(c).denominator for v in new for c in v)>cap: return None
        if len(new)==4 and set(new)==set(span(B)): return new
        B=new
    return None
def disc(B):
    M=Matrix(4,4,lambda i,j:trd(mul(B[i],B[j]))); return abs(M.det())
O=[(1,0,0,0),(0,1,0,0),(0,0,1,0),(0,0,0,1)]; O=[tuple(Fr(c) for c in v) for v in O]
print("start disc^(1/2)",disc(O)**Fr(1,2) if False else disc(O))
changed=True
while changed:
    changed=False
    for p in sorted(set(_f(abs(2*a*b)))|{2}):
        for c in product(range(p),repeat=4):
            if not any(c): continue
            x=tuple(sum(Fr(c[i],p)*O[i][r] for i in range(4)) for r in range(4))
            if any(v.denominator>1 for v in x) and trd(x).denominator==1 and nrd(x).denominator==1:
                N=closure(O+[x])
                if N and disc(N)<disc(O):
                    O=N;changed=True;print("p",p,"disc",disc(O));break
        if changed:break
import math
d=disc(O);print("final det trd-form",d,"reduced disc",math.isqrt(int(d)), math.isqrt(int(d))**2==d)
cfg.update(a=a,b=b,E=[[str(c) for c in v] for v in O],disc_check=math.isqrt(int(d))); json.dump(cfg,open('cfg.json','w'),indent=1)
print('(a,b)=',(a,b),'max order basis',[[str(c) for c in v] for v in O])
