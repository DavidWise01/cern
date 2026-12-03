import json as _j
RAM=_j.load(open('stage1.json'))['ramified_finite']
import math, json
from math import gcd, isqrt
from sympy import factorint
def kron(d,p):
    if p==2:
        if d%2==0: return 0
        return 1 if d%8 in (1,7) else -1
    r=pow(d%p,(p-1)//2,p); return 0 if d%p==0 else (1 if r==1 else -1)
def hplus(d):
    sd=math.sqrt(d); forms=set()
    for b in range(1,isqrt(d)+1):
        if (b*b-d)%4 or b>=sd: continue
        ac=(b*b-d)//4
        for a in range(1,abs(ac)+1):
            if ac%a: continue
            for A in (a,-a):
                C=ac//A
                if sd-b<2*abs(A)<sd+b and gcd(gcd(abs(A),b),abs(C))==1: forms.add((A,b,C))
    def rho(f):
        a,b,c=f; m=2*abs(c)
        # b' ≡ -b mod 2c, sqrt d - 2|c| < b' < sqrt d
        bb=-b%m
        while bb<sd-m: bb+=m
        while bb>sd: bb-=m
        return (c,bb,(bb*bb-d)//(4*c))
    seen=set();cyc=0
    for f in forms:
        if f in seen: continue
        cyc+=1;g=f
        while g not in seen:
            seen.add(g); g=rho(g)
            if g not in forms: raise Exception(("nonreduced",g))
    return cyc
def pell_t(D):  # smallest t>2 with t^2 - D u^2 = 4
    u=1
    while True:
        t2=D*u*u+4; t=isqrt(t2)
        if t*t==t2: return t
        u+=1
def fund(d):
    f=factorint(d); core=1; cond=1
    for p,e in f.items(): core*=p**(e%2); cond*=p**(e//2)
    if core%4!=1: core*=4; cond//=2
    return core,cond
def predict(t):
    d=t*t-4; dk,f=fund(d); tot=0; parts=[]
    for m in range(1,f+1):
        if f%m: continue
        Dm=d//(m*m); cm=f//m
        if pell_t(Dm)!=t: continue
        loc=1
        for p in RAM:
            e=1 if cm%p==0 else kron(Dm,p)
            loc*=1-e
        if loc==0: continue
        h=hplus(Dm); tot+=h*loc; parts.append((Dm,h,loc))
    return tot,parts
