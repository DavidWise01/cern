# Exact/high-precision evaluation of the trace-formula exclusion for a chosen phi
import json, sys, math
from fractions import Fraction as Fr
from mpmath import mp, mpf, iv, acosh, sinh, quad, cosh
import numpy as np
mp.dps=50
_cfg=json.load(open('cfg.json')); LMAX=Fr(_cfg['L']); a=LMAX/2
A4=Fr(json.load(open('stage1.json'))['area_over_pi'])/4
loops=json.load(open('loops.json'))
def poly_mul(p,q):
    r=[Fr(0)]*(len(p)+len(q)-1)
    for i,x in enumerate(p):
        if x==0: continue
        for j,y in enumerate(q): r[i+j]+=x*y
    return r
def poly_from_c(c):
    # P(u)=sum c_k (1-(u/a)^2)^3 (u/a)^(2k)
    P=[Fr(0)]*(6+2*len(c)+1)
    base=[Fr(1),Fr(0),Fr(-3)/a**2,Fr(0),Fr(3)/a**4,Fr(0),Fr(-1)/a**6]  # (1-u^2/a^2)^3
    for k,ck in enumerate(c):
        term=[Fr(0)]*(2*k)+[ck/a**(2*k)]
        pm=poly_mul(base,term)
        for i,x in enumerate(pm): P[i]+=x
    while P and P[-1]==0: P.pop()
    return P
def g_poly(P):
    # g(u)=int_{u-a}^{a} P(v)P(u-v) dv for u in [0,2a], as polynomial in u. Build bivariate.
    n=len(P)
    # P(u-v)=sum_j P_j (u-v)^j = sum_j P_j sum_m C(j,m) u^m (-v)^(j-m)
    from math import comb
    # integrand as dict (m: power of u, e: power of v) coefficient
    D={}
    for i,pi in enumerate(P):
        if pi==0: continue
        for j,pj in enumerate(P):
            if pj==0: continue
            for m in range(j+1):
                coef=pi*pj*comb(j,m)*(-1)**(j-m)
                key=(m,i+j-m); D[key]=D.get(key,Fr(0))+coef
    # integrate v^e from (u-a) to a: (a^{e+1} - (u-a)^{e+1})/(e+1)
    G={}
    for (m,e),coef in D.items():
        f=coef/(e+1)
        G[m]=G.get(m,Fr(0))+f*a**(e+1)
        # -(u-a)^{e+1} expansion
        for q in range(e+2):
            G[m+q]=G.get(m+q,Fr(0))-f*comb(e+1,q)*(-a)**(e+1-q)
    deg=max(G); return [G.get(i,Fr(0)) for i in range(deg+1)]
def peval(p,x):
    r=0
    for co in reversed(p): r=r*x+co
    return r
def moments(P,nmax):
    # M_n = int_{-a}^{a} P(u) u^n du (exact)
    M=[]
    for n in range(nmax+1):
        s=Fr(0)
        for i,pi in enumerate(P):
            e=i+n
            if e%2==0: s+=pi*2*a**(e+1)/(e+1)
        M.append(s)
    return M
def phihat_i(M,t,K=80):
    # sum_k t^{2k} M_{2k}/(2k)!  + tail bound
    s=Fr(0); t=Fr(t)
    for k in range(K+1): s+=t**(2*k)*M[2*k]/math.factorial(2*k)
    return s
def run(c,t0,verbose=True):
    P=poly_from_c(c)
    g=g_poly(P)
    # sanity: g(0) = int P^2
    gp=[i*g[i] for i in range(1,len(g))]
    # g'(0) should be 0
    assert gp[0]==0, gp[0]
    M=moments(P,170)
    L1=sum(abs(float(x)) for x in P)  # crude
    # ||P||_1 bound: integrate |P| numerically upper bound via max|P|*2a
    us=np.linspace(-float(a),float(a),20001); Pm=max(abs(float(peval(P,Fr(0)))),max(abs(sum(float(co)*u**i for i,co in enumerate(P))) for u in us))
    # phihat(i t) exact-ish
    tail=lambda t: 2*float(a)*Pm*1.01*sum(math.exp(2*k*math.log(t*float(a))-math.lgamma(2*k+1)) for k in range(81,120))
    ph0=phihat_i(M,Fr(t0)); phh=phihat_i(M,Fr(1,2))
    h_t0=ph0**2; h_half=phh**2
    # geometric side (mp high precision)
    gm=[mpf(x.numerator)/x.denominator for x in g]
    Gs=mpf(0)
    for t,l,m in loops:
        ell=2*acosh(mpf(t)/2); kk=1
        while kk*ell<LMAX:
            Gs+=m*ell*peval(gm,kk*ell)/(2*sinh(kk*ell/2)); kk+=1
    # identity: -188 int_0^{15} g'(u)/sinh(u/2) du
    gpm=[mpf(x.numerator)/x.denominator for x in gp]
    f=lambda u: peval(gpm,u)/sinh(u/2) if u!=0 else 2*gpm[1]
    I1=quad(f,[float(LMAX)*j/6 for j in range(7)]); mp.dps=70; I2=quad(f,[float(LMAX)*j/12 for j in range(13)]); mp.dps=50
    Iden=-2*mpf(A4.numerator)/A4.denominator*I1
    B=Iden+Gs-(mpf(h_half.numerator)/h_half.denominator)
    ht0=mpf(h_t0.numerator)/h_t0.denominator
    if verbose:
        print(f"I={Iden}  G={Gs}  h(i/2)={float(h_half)}  B={B}  h(i t0)={ht0}  ratio={ht0/B}  quad check |I1-I2|={abs(I1-I2)}  tail<{tail(0.5)}")
    return dict(P=P,g=g,M=M,B=B,ht0=ht0,I=Iden,G=Gs,hh=h_half,quaderr=abs(I1-I2))
if __name__=="__main__" and False:
    c=np.load(sys.argv[1]); t0=Fr(sys.argv[2])
    cr=[Fr(float(x)).limit_denominator(10**9) for x in c]
    run(cr,t0)
