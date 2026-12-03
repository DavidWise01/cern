import re, json, math
from fractions import Fraction as Fr
Q=json.load(open('cfg.json'))['Q']
B=Q  # bilinear form: B(e_i,e_j)=Q_ij, e_i^2=Q_ii  (form q(x)=x^T Q x)
def mul_blade(a,b):
    # a,b tuples of increasing indices; return dict blade->coef for e_a * e_b
    res={tuple(a):1}
    for j in b:
        new={}
        for word,c in res.items():
            # multiply word * e_j : move e_j leftwards to its slot
            w=list(word); coef=c; pos=len(w)
            out={}
            def ins(w,j,c,pos):
                # w*e_j where e_j at end; bubble left
                if pos==0 or w[pos-1]<j:
                    nw=tuple(w[:pos]+[j]+w[pos:]); out[nw]=out.get(nw,0)+c; return
                k=w[pos-1]
                if k==j:   # e_j e_j = B_jj
                    nw=tuple(w[:pos-1]+w[pos:]); out[nw]=out.get(nw,0)+c*B[j][j]; return
                # e_k e_j = -e_j e_k + 2B_kj
                rest=w[:pos-1]+w[pos:]   # remove e_k, term 2B_kj
                nw=tuple(rest); out[nw]=out.get(nw,0)+c*2*B[k][j]
                ins(w[:pos-1]+[k]+w[pos:],j,-c,pos-1) if False else None
                # swap: e_k e_j -> -e_j e_k : continue inserting e_j before position pos-1, with e_k kept after
                w2=w[:pos-1]+w[pos-1:]   # unchanged list, e_j now left of e_k
                ins2(w2,j,-c,pos-1)
            def ins2(w,j,c,pos):
                if pos==0 or w[pos-1]<j:
                    nw=tuple(w[:pos]+[j]+w[pos:]); out[nw]=out.get(nw,0)+c; return
                k=w[pos-1]
                if k==j:
                    nw=tuple(w[:pos-1]+w[pos:]); out[nw]=out.get(nw,0)+c*B[j][j]; return
                rest=w[:pos-1]+w[pos:]; nw=tuple(rest); out[nw]=out.get(nw,0)+c*2*B[k][j]
                ins2(w,j,-c,pos-1)
            ins2(w,j,c,pos)
            for k2,v in out.items(): new[k2]=new.get(k2,0)+v
        res={k:v for k,v in new.items() if v}
    return res
def mul(x,y):
    r={}
    for a,ca in x.items():
        for b,cb in y.items():
            for k,v in mul_blade(a,b).items(): r[k]=r.get(k,0)+ca*cb*v
    return {k:v for k,v in r.items() if v}
# sanity: e_i e_j + e_j e_i = 2B_ij
for i in range(3):
    for j in range(3):
        s=mul({(i,):1},{(j,):1}); t=mul({(j,):1},{(i,):1})
        tot={k:s.get(k,0)+t.get(k,0) for k in set(s)|set(t)}; tot={k:v for k,v in tot.items() if v}
        assert tot=={():2*B[i][j]} if B[i][j] else tot=={}, (i,j,tot)
basis=[(),(0,1),(0,2),(1,2)]
def rev(x):  # reversion: e_i e_j -> e_j e_i
    r={}
    for w,c in x.items():
        if len(w)<2: r[w]=r.get(w,0)+c
        else:
            for k,v in mul({(w[1],):1},{(w[0],):1}).items(): r[k]=r.get(k,0)+c*v
    return {k:v for k,v in r.items() if v}
# norm form N(x)=x*rev(x) scalar; build Gram via polarization
def vec(c): return {basis[i]:c[i] for i in range(4) if c[i]}
def N(c):
    x=vec(c); p=mul(x,rev(x))
    assert set(p)<= {()}, p
    return p.get((),0)
G=[[0]*4 for _ in range(4)]
for i in range(4):
    ei=[0]*4; ei[i]=1; G[i][i]=N(ei)
for i in range(4):
    for j in range(i+1,4):
        e=[0]*4; e[i]=1;e[j]=1; G[i][j]=G[j][i]=Fr(N(e)-G[i][i]-G[j][j],2)
G=[[int(Fr(x)) if Fr(x).denominator==1 else x for x in r] for r in G]
# structure: is the Z-span of basis closed under multiplication? (it is the even Clifford order)
closed=all(set(mul({a:1},{b:1})) <= set(basis) for a in basis for b in basis)
import sympy
detG=sympy.Matrix(G).det()
print("closed:",closed," N Gram diag digits:",[len(str(abs(G[i][i]))) for i in range(4)])
print("det(N Gram) digits",len(str(abs(detG))),"sign",sympy.sign(detG))
D=Q[0][0]*(Q[1][1]*Q[2][2]-Q[1][2]**2)-Q[0][1]*(Q[0][1]*Q[2][2]-Q[1][2]*Q[0][2])+Q[0][2]*(Q[0][1]*Q[1][2]-Q[1][1]*Q[0][2])
print("det Q digits",len(str(D)),"  detG / detQ^2 =",sympy.nsimplify(detG/D**2))
json.dump(dict(G=[[str(x) for x in r] for r in G],detQ=str(D)),open('normform.json','w'))
