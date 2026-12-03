import json, itertools
from fractions import Fraction as Fr
from sympy import Matrix
from sympy.matrices.normalforms import hermite_normal_form
from math import lcm
exec(open('automorph.py').read())
basis=[(),(0,1),(0,2),(1,2)]
# structure constants: e_a*e_b = sum_c S[a][b][c] e_c  (in C0 basis)
S=[[[0]*4 for _ in range(4)] for _ in range(4)]
for a in range(4):
    for b in range(4):
        p=mul({basis[a]:1},{basis[b]:1})
        for k,v in p.items(): S[a][b][basis.index(k)]=v
conjv=[1,-1,-1,-1]; trv=[2,2*Q[0][1],2*Q[0][2],2*Q[1][2]]   # trd of basis elements
def m(x,y): return tuple(sum(x[a]*y[b]*S[a][b][c] for a in range(4) for b in range(4)) for c in range(4))
def trd(x): return sum(x[i]*trv[i] for i in range(4))
def nrd(x):
    xb=tuple((trd(x) if i==0 else 0)-x[i] for i in range(4))   # conj = trd - x
    p=m(x,xb); assert all(p[i]==0 for i in (1,2,3)),p; return p[0]
def span(vs):
    den=lcm(*[Fr(c).denominator for v in vs for c in v])
    Mx=Matrix([[int(Fr(c)*den) for c in v] for v in vs]).T
    H=hermite_normal_form(Mx)
    return [tuple(Fr(int(H[r,cc]),den) for r in range(4)) for cc in range(H.shape[1]) if any(H[r,cc] for r in range(4))]
def closure(B):
    for _ in range(30):
        new=span(B+[m(x,y) for x in B for y in B])
        if max(Fr(c).denominator for v in new for c in v)>10**6: return None
        if set(new)==set(span(B)): return new
        B=new
    return None
def disc(B):
    M=Matrix(4,4,lambda i,j:trd(m(B[i],tuple((trd(B[j]) if k==0 else 0)-B[j][k] for k in range(4)))))
    return abs(M.det())
O=[tuple(Fr(int(i==j)) for j in range(4)) for i in range(4)]
from sympy import factorint as _f
PR=sorted(set(_f(int(json.load(open('stage1.json'))['law_4det_over_disc']))))   # only primes where C0 is not already maximal
d0=disc(O); print("C0(T): sqrt|det trd(x ybar)| =",d0**Fr(1,2) if False else d0)
cur=O; changed=True
while changed:
    changed=False
    for p in PR:
        for c in itertools.product(range(p),repeat=4):
            if not any(c): continue
            x=tuple(sum(Fr(c[i],p)*cur[i][r] for i in range(4)) for r in range(4))
            if all(Fr(v).denominator==1 for v in x): continue
            if Fr(trd(x)).denominator!=1 or Fr(nrd(x)).denominator!=1: continue
            N=closure(cur+[x])
            if N and disc(N)<disc(cur):
                cur=N; changed=True; print("enlarged at",p,"det trd-form",disc(cur)); break
        if changed: break
import math
dmax=disc(cur); print("final det",dmax,"reduced disc",math.isqrt(int(dmax)))
# index of C0 in Omax as modules
idx=abs(Matrix([[c for c in v] for v in cur]).det())
print("[Omax : C0] =",1/idx); json.dump(dict(module_index=str(1/idx),reduced_disc=math.isqrt(int(dmax))),open("stage3a.json","w"))
json.dump(dict(S=S,trv=trv,Omax=[[str(c) for c in v] for v in cur]),open('omax.json','w'))
