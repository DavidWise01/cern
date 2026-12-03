import json, sys, math, time
from fractions import Fraction as Fr
import numpy as np
from mpmath import iv, mp
import exact as EX
iv.dps=40; mp.dps=40
t0=Fr(sys.argv[2]); c=np.load(sys.argv[1])
cr=[Fr(float(x)).limit_denominator(10**9) for x in c]
P=EX.poly_from_c(cr); g=EX.g_poly(P); a=EX.a
gp=[i*g[i] for i in range(1,len(g))]; assert gp[0]==0
q=[gp[i+1] for i in range(len(gp)-1)]       # g'(u)=u*q(u)
def ivF(x): return iv.mpf(x.numerator)/iv.mpf(x.denominator)
def ivpoly(p,x):
    r=iv.mpf(0)
    for co in reversed(p): r=r*x+ivF(co)
    return r
def deriv(p): return [i*p[i] for i in range(1,len(p))]
q1=deriv(q); q2=deriv(q1)
# ---- exact h(i t) via moments, with tail bound ----
M=EX.moments(P,200)
supP=sum(abs(x)*a**i for i,x in enumerate(P))       # rigorous sup|P| on [-a,a]
def phihat(t,K=90):
    s=sum(Fr(t)**(2*k)*M[2*k]/math.factorial(2*k) for k in range(K+1))
    tail=2*a*supP*sum(Fr(t*a)**(2*k)/math.factorial(2*k) for k in range(K+1,K+40))*2
    return s,tail
def hint(t):
    s,tl=phihat(t); lo=(abs(s)-tl)**2; hi=(abs(s)+tl)**2; return iv.mpf([ivF(lo).a,ivF(hi).b])
h_half=hint(Fr(1,2)); h_t0=hint(t0)
# ---- geometric side in interval arithmetic ----
loops=json.load(open('loops.json'))
Gs=iv.mpf(0)
for t,l,m in loops:
    T=iv.mpf(t)/2; ell=2*iv.log(T+iv.sqrt(T*T-1)); kk=1
    while True:
        L=kk*ell
        if L.b>=float(EX.LMAX):
            if L.a<float(EX.LMAX): raise SystemExit("length straddles support edge")
            break
        Gs+=m*ell*ivpoly(g,L)/(iv.exp(L/2)-iv.exp(-L/2)); kk+=1     # ell*g/(2 sinh)
# ---- identity: -188 * int_0^15 q(u)*s(u) du, s(u)=u/sinh(u/2); midpoint rule, f'' bounded via exact-ish Taylor shift of q ----
from mpmath import mpf, fabs, factorial as mfact
mp.dps=60
qm=[mpf(x.numerator)/x.denominator for x in q]; nq=len(qm)
def taylor(m):
    T=qm[:]                       # synthetic division repeatedly
    out=[]
    for k in range(nq):
        acc=mpf(0); newT=[]
        for co in reversed(T): acc=acc*m+co; newT.append(acc)
        out.append(newT[-1]); newT=newT[:-1][::-1]; T=newT
    return out                     # out[k]=q^{(k)}(m)/k!
def s_iv(u):
    sh=(iv.exp(u/2)-iv.exp(-u/2))/2; ch=(iv.exp(u/2)+iv.exp(-u/2))/2
    s=u/sh; s1=1/sh-u*ch/(2*sh*sh); s2=-ch/(sh*sh)+u*(1/(4*sh)+ch*ch/(2*sh*sh*sh))
    return s,s1,s2
def ub(x): return float(max(abs(x.a),abs(x.b)))
Np=int(sys.argv[3]) if len(sys.argv)>3 else 4000
w=mpf(EX.LMAX.numerator)/EX.LMAX.denominator/Np; r=w/2; tot=iv.mpf(0); errsum=mpf(0); t1=time.time(); EPS=mpf(10)**-40
for i in range(Np):
    m=w*i+r
    T=taylor(m)
    Q=[sum(fabs(T[k])*mfact(k)/mfact(k-jj)*r**(k-jj) for k in range(jj,nq))+EPS for jj in (0,1,2)]
    if i==0:
        S=[2.0, float(w)/6*1.01, 0.19]; smid=iv.mpf([float(2*(1-(r)**2/6))*0.9999999,2.0])
    else:
        U=iv.mpf([float(m-r)*(1-1e-15),float(m+r)*(1+1e-15)]); s0,s1,s2=s_iv(U); S=[ub(s0),ub(s1),ub(s2)]
        smid,_,_=s_iv(iv.mpf(str(m)))
    f2=Q[2]*S[0]+2*Q[1]*S[1]+Q[0]*S[2]
    qmid=iv.mpf([str(T[0]-EPS),str(T[0]+EPS)])
    tot+=qmid*smid*iv.mpf(str(w)); errsum+=f2*w**3/24
err=iv.mpf(str(errsum*(1+mpf(10)**-10)))
I_iv=-2*iv.mpf(EX.A4.numerator)/EX.A4.denominator*(tot+iv.mpf([-err.b,err.b]))
B=I_iv+Gs-h_half
print("I in",I_iv); print("G in",Gs); print("h(i/2) in",h_half); print("B in",B)
print("h(i t0) in",h_t0, " t0 =",t0,"  lambda* = 1/4 - t0^2 =",Fr(1,4)-t0*t0,"=",float(Fr(1,4)-t0*t0))
# ---- min of |phihat(it)| over [t0,1/2] ----
D=sum(2*k*Fr(1,2)**(2*k-1)*abs(M[2*k])/math.factorial(2*k) for k in range(1,90))
grid=[t0+(Fr(1,2)-t0)*Fr(j,400) for j in range(401)]
vals=[phihat(t) for t in grid]
mn=min(abs(s)-tl for s,tl in vals)-D*(Fr(1,2)-t0)/800
hmin=mn*mn if mn>0 else Fr(0)
print("rigorous min h(it) on [t0,1/2] >=",float(hmin))
rstar=Fr(sys.argv[4]) if len(sys.argv)>4 else Fr(0)
def phihat_r(r,K=90):
    s=sum((-1)**k*Fr(r)**(2*k)*M[2*k]/math.factorial(2*k) for k in range(K+1))
    tail=2*a*supP*sum(Fr(r*a)**(2*k)/math.factorial(2*k) for k in range(K+1,K+40))*2
    return s,tail
if rstar>0:
    Dr=sum(2*k*rstar**(2*k-1)*abs(M[2*k])/math.factorial(2*k) for k in range(1,90))
    NG=int(sys.argv[5]) if len(sys.argv)>5 else 2000
    gr=[rstar*Fr(j,NG) for j in range(NG+1)]
    vr=[phihat_r(r) for r in gr]
    print("grid min abs phihat_r",float(min(abs(s) for s,tl in vr)),"Lipschitz slack",float(Dr*rstar/(2*NG)))
    mr=min(abs(s)-tl for s,tl in vr)-Dr*rstar/(2*NG)
    hmin_r=mr*mr if mr>0 else Fr(0)
    print("rigorous min h(r) on [0,r*] >=",float(hmin_r),"  r* =",rstar,"lambda* = 1/4 + r*^2 =",float(Fr(1,4)+rstar*rstar))
    hmin=min(hmin,hmin_r)
ok= (hmin>0) and iv.mpf(float(hmin)*0.999999)>B.b if False else (float(hmin)*0.999999>float(B.b))
print("CERTIFIED: no eigenvalue in (0, %.6f]"%(float(Fr(1,4)+rstar*rstar) if rstar>0 else float(Fr(1,4)-t0*t0)) if ok else "NOT certified", f" (margin {float(hmin)/float(B.b)-1:.4%})")
json.dump(dict(t0=str(t0),lam=str(Fr(1,4)-t0*t0),B=[str(B.a),str(B.b)],I=[str(I_iv.a),str(I_iv.b)],G=[str(Gs.a),str(Gs.b)],hhalf=[str(h_half.a),str(h_half.b)],ht0=[str(h_t0.a),str(h_t0.b)],hmin=float(hmin),ok=ok,pieces=Np,quad_err=str(err.b),secs=time.time()-t1,degP=len(P)-1,degg=len(g)-1),open('cert.json','w'),indent=1)
