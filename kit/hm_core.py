# Hilbert symbols and local isotropy for ternary forms (from H419, functions only)
from sympy import legendre_symbol
def vp(x,p):
    v=0
    while x%p==0: x//=p; v+=1
    return v,x
def hilbert(a,b,p):
    al,u=vp(a,p); be,v=vp(b,p)
    if p!=2:
        e=(p-1)//2; s=(-1)**(al*be*e)
        if be%2: s*=legendre_symbol(u%p,p)
        if al%2: s*=legendre_symbol(v%p,p)
        return int(s)
    eps=lambda x:((x-1)//2)%2; om=lambda x:((x*x-1)//8)%2
    u%=8; v%=8
    return int((-1)**((eps(u)*eps(v)+al*om(v)+be*om(u))%2))
def reorder(Q):
    # permute basis so leading minors are nonzero (needed by diag)
    import itertools
    for P in itertools.permutations(range(3)):
        R=[[Q[P[i]][P[j]] for j in range(3)] for i in range(3)]
        if R[0][0]!=0 and R[0][0]*R[1][1]-R[0][1]**2!=0: return R
    return None
def diag(Q):
    D1=Q[0][0]; D2=Q[0][0]*Q[1][1]-Q[0][1]**2
    D3=(Q[0][0]*(Q[1][1]*Q[2][2]-Q[1][2]**2)-Q[0][1]*(Q[0][1]*Q[2][2]-Q[1][2]*Q[0][2])+Q[0][2]*(Q[0][1]*Q[1][2]-Q[1][1]*Q[0][2]))
    return D1, D1*D2, D2*D3
def iso_p(Q,p):
    R=reorder(Q)
    if R is None: return True   # degenerate leading structure: has an isotropic basis-ish vector; treat as isotropic
    a,b,c=diag(R); return hilbert(-a*c,-b*c,p)==1
