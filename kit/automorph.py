import json,re
exec(open('clifford.py').read().split("basis=[")[0])   # Q, B, mul, mul_blade
basis=[(),(0,1),(0,2),(1,2)]
def rev(x):
    r={}
    for w,c in x.items():
        if len(w)<2: r[w]=r.get(w,0)+c
        else:
            for k,v in mul({(w[1],):1},{(w[0],):1}).items(): r[k]=r.get(k,0)+c*v
    return {k:v for k,v in r.items() if v}
def norm(x):
    p=mul(x,rev(x)); assert set(p)<={()}; return p.get((),0)
def conj_matrix(x):
    # columns: x e_i rev(x) in basis e_0,e_1,e_2 (odd part, grade-1 only for x in C0)
    M=[[0]*3 for _ in range(3)]
    for i in range(3):
        y=mul(mul(x,{(i,):1}),rev(x))
        for w,c in y.items():
            assert len(w)==1, ("non-vector part",w)
            M[w[0]][i]=c
    return M
def isaut(M,scale=1):
    MT=[[M[j][i] for j in range(3)] for i in range(3)]
    P=[[sum(MT[i][k]*Q[k][l]*M[l][j] for k in range(3) for l in range(3)) for j in range(3)] for i in range(3)]
    return all(P[i][j]==scale*Q[i][j] for i in range(3) for j in range(3))
