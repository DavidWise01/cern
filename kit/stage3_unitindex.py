import json, itertools, numpy as np, sys, time
from fractions import Fraction as Fr
from sympy import Matrix
from sympy.matrices.normalforms import hermite_normal_form
d=json.load(open('omax.json')); S=d['S']; trv=d['trv']
F=[tuple(Fr(c) for c in v) for v in d['Omax']]          # Omax basis in C0 coords
def m(x,y): return tuple(sum(x[a]*y[b]*S[a][b][c] for a in range(4) for b in range(4)) for c in range(4))
def trd(x): return sum(x[i]*trv[i] for i in range(4))
def nrd(x):
    xb=tuple((trd(x) if i==0 else 0)-x[i] for i in range(4)); return m(x,xb)[0]
def comb(y): return tuple(sum(y[i]*F[i][r] for i in range(4)) for r in range(4))
# integer coefficients of N in Omax coords
a=[nrd(comb([int(i==j) for j in range(4)])) for i in range(4)]
b={}
for i in range(4):
    for j in range(i+1,4):
        e=[0]*4;e[i]=1;e[j]=1; b[(i,j)]=nrd(comb(e))-a[i]-a[j]
assert all(Fr(x).denominator==1 for x in a+list(b.values()))
a=[int(x) for x in a]; b={k:int(v) for k,v in b.items()}
print("N in Omax coords: a",a,"b",b)
# C0 basis in Omax coords: columns of L = Fmat^{-1}
Fm=Matrix([[F[i][r] for i in range(4)] for r in range(4)])   # columns = Omax basis vectors in C0 coords
L=Fm.inv()                                                    # columns = C0 basis vectors in Omax coords
assert all(x.q==1 for x in L), "C0 not inside Omax?"
L=[[int(L[r,c]) for c in range(4)] for r in range(4)]
def Nvec(Y,mod):
    v=sum(a[i]*Y[i]*Y[i] for i in range(4))+sum(b[(i,j)]*Y[i]*Y[j] for (i,j) in b)
    return v%mod
def count_all(p,k):
    q=p**k; r=np.arange(q,dtype=np.int64); tot=0
    for y0 in range(q):
        Y=np.meshgrid(np.array([y0]),r,r,r,indexing='ij'); Y=[t.ravel() for t in Y]
        tot+=int((Nvec(Y,q)==1).sum())
    return tot
def count_sub(p,k):
    q=p**k
    Mx=Matrix(4,8,lambda i,j: L[i][j] if j<4 else (q if i==j-4 else 0))
    H=hermite_normal_form(Mx)          # columns generate the lattice LZ^4 + qZ^4
    cols=[[int(H[i,j]) for i in range(4)] for j in range(H.shape[1]) if any(H[i,j] for i in range(4))]
    # enumerate lattice mod q: lattice index in Z^4 = prod of diagonal; use generic: sample coefficient ranges via Smith-like bound
    # simpler: lattice contains qZ^4, so enumerate coefficient vectors c in [0,q)^r over generators and dedupe mod q (cheap for small q^4)
    G=np.array(cols,dtype=np.int64).T   # 4 x r
    seen=set(); cnt=0
    r=G.shape[1]
    idx=np.array(list(itertools.product(range(q),repeat=min(r,4))),dtype=np.int64)
    Y=(G[:,:idx.shape[1]]@idx.T)%q
    Yu=np.unique(Y.T,axis=0).T
    return int((Nvec([Yu[i] for i in range(4)],q)==1).sum()), Yu.shape[1]
out={}; total=1
from sympy import factorint as _f
mi=Fr(json.load(open('stage3a.json'))['module_index'])
for p in sorted(_f(int(mi))):
    prev=None; k=1; ratio=None
    while True:
        if p**(4*k)>4*10**7: out[str(p)]=dict(ratio=(str(ratio) if ratio is not None else None),stable=False,k=k-1,note="precision cap reached: ratio read at the last k only"); break
        A=count_all(p,k); B,size=count_sub(p,k); ratio=Fr(A,B)
        print(p,k,"Omax:",A,"C0:",B,"ratio",ratio,flush=True)
        if prev is not None and ratio==prev and k>=2: out[str(p)]=dict(ratio=str(ratio),stable=True,k=k); break
        prev=ratio; k+=1
    total*=Fr(out[str(p)]['ratio']) if out[str(p)]['ratio'] is not None else 0
out['index']=str(total)
json.dump(out,open('stage3b.json','w'),indent=1); print("unit index",total)
