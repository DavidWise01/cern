import numpy as np, json, math, sys
d=json.load(open('form.json')); a,b=d['a'],d['b']; sa=math.sqrt(a)
A=np.array(d['A']); Ai=np.linalg.inv(A)
Bs=[Ai@M@A for M in (np.eye(2),np.array([[sa,0],[0,-sa]]),np.array([[0,b],[1,0]]),np.array([[sa,0],[0,-sa]])@np.array([[0,b],[1,0]]))]
E=np.array(d['E'])
fn=sys.argv[1]; Xmax=float(sys.argv[2]); T=math.acosh(Xmax/2)
U=[];seen=set()
for line in open(fn):
    z=list(map(int,line.split()[:4])); x=np.array(z)@E
    M=sum(x[m]*Bs[m] for m in range(4))
    key=tuple(np.round(M*(1 if (M[0,0],M[0,1])>(0,0) else -1),6).ravel())
    if key in seen: continue
    seen.add(key)
    if abs(M[0,0]-1)<1e-9 and abs(M[1,1]-1)<1e-9 and abs(M[0,1])<1e-9: continue
    U.append((M,z))
def hyp(zc):
    x,y=zc.real,zc.imag; return np.array([(1+x*x+y*y)/(2*y),(x*x+y*y-1)/(2*y),x/y])
def mob(M,zc): return (M[0,0]*zc+M[0,1])/(M[1,0]*zc+M[1,1])
def k2h(k):
    X0=1/math.sqrt(1-k@k); X=np.array([X0,k[0]*X0,k[1]*X0]); y=1/(X[0]-X[1]); return complex(X[2]*y,y)
def h2k(zc): X=hyp(zc); return X[1:]/X[0]
def mink(X,Y): return -X[0]*Y[0]+X[1]*Y[1]+X[2]*Y[2]
H=[]
for i,(M,z) in enumerate(U):
    Q=hyp(mob(M,1j)); H.append((Q[0],Q[1:],i))
H.sort(key=lambda h:h[0])
poly=[(np.array([-1.5,-1.5]),-1),(np.array([1.5,-1.5]),-1),(np.array([1.5,1.5]),-1),(np.array([-1.5,1.5]),-1)]  # (vertex, label of edge from this vertex to next)
def clip(poly,n,c,lab):
    out=[];m=len(poly)
    for j in range(m):
        P,lp=poly[j];Qv,_=poly[(j+1)%m]
        fp=P@n-c; fq=Qv@n-c
        if fp<=0: out.append((P,lp))
        if (fp<0<fq) or (fq<0<fp):
            t=fp/(fp-fq); X=P+t*(Qv-P)
            out.append((X,lab if fp<=0 else lp))
    # fix labels: a vertex entering from outside starts the new edge
    return out
for Q0,Qv,i in H:
    n=Qv; c=Q0-1
    if all(P@n-c<=1e-14 for P,_ in poly): continue
    poly=clip(poly,n,c,i)
nv=len(poly); inside=all(P@P<1 for P,_ in poly)
print("units (mod ±1):",len(U),"polygon vertices:",nv,"compact:",inside)
if not inside: sys.exit()
V=[np.array([1/math.sqrt(1-P@P),*(P/math.sqrt(1-P@P))]) for P,_ in poly]
Rmax=max(math.acosh(v[0]) for v in V); print(f"Rmax={Rmax:.4f}  2Rmax={2*Rmax:.4f}  T={T:.4f}  complete={2*Rmax<=T}")
ang=[]
for j in range(nv):
    Vj=V[j]; t=[];
    for W in (V[j-1],V[(j+1)%nv]):
        tv=W+mink(Vj,W)*Vj; t.append(tv)
    ang.append(math.acos(max(-1,min(1,mink(t[0],t[1])/math.sqrt(mink(t[0],t[0])*mink(t[1],t[1]))))))
area=(nv-2)*math.pi-sum(ang)
print(f"area = {area:.8f} = {area/math.pi:.8f} π")
labels=[lab for _,lab in poly]
def inv(M): return np.array([[M[1,1],-M[0,1]],[-M[1,0],M[0,0]]])
def same(M,N): return np.allclose(M,N,atol=1e-6) or np.allclose(M,-N,atol=1e-6)
pair={}
for e in range(nv):
    g=U[labels[e]][0]; gi=inv(g)
    p=[f for f in range(nv) if same(U[labels[f]][0],gi)]
    pair[e]=p[0] if p else None
unp=[e for e in pair if pair[e] is None]; print("sides",nv,"unpaired",len(unp))
def elen(e):
    X,Y=V[e],V[(e+1)%nv]; return math.acosh(-mink(X,Y))
lend=max(abs(elen(e)-elen(pair[e])) for e in pair if pair[e] is not None); print("max paired length mismatch",lend)
# vertex cycles: edge e goes V[e]->V[e+1]; g=label maps its side to side pair[e] via g^{-1}
def act(M,Vx):
    k=Vx[1:]/Vx[0]; zc=mob(M,k2h(k)); kk=h2k(zc); return kk
Kv=[P for P,_ in poly]
def findv(k): 
    dd=[np.linalg.norm(k-Kv[j]) for j in range(nv)]; j=int(np.argmin(dd)); return j,dd[j]
visited=set();cycles=[];maxerr=0
for v0 in range(nv):
    if v0 in visited: continue
    cyc=[];v=v0;e=v0   # vertex v is start of edge e
    for _ in range(nv+1):
        visited.add(v);cyc.append(v)
        g=U[labels[e]][0]; w,err=findv(act(inv(g),V[v])); maxerr=max(maxerr,err)
        f=pair[e]  # w is an endpoint of edge f
        # other edge at w: if w is start of f, other edge is f-1 ; if w is end of f (w=f+1), other edge is w
        e2 = (f-1)%nv if w==f else w
        # continue with vertex w and edge e2 such that w is start of e2
        if e2==w: v,e=w,e2
        else:
            # w is end of e2; move along to keep orientation: treat start
            v,e=w,e2
        if v==v0: break
    cycles.append(cyc)
print("vertex cycles:",len(cycles),"max vertex-match error",maxerr)
sums=[sum(ang[v] for v in c)/(2*math.pi) for c in cycles]; print("angle sums /2π: min",min(sums),"max",max(sums))
Vc=len(cycles);Ed=nv//2; g=(2-(Vc-Ed+1))/2; print(f"Euler: V={Vc} E={Ed} F=1 -> genus {g}")
json.dump(dict(K=[P.tolist() for P,_ in poly],labels=labels,pair=pair,cycles=cycles,ang=ang,area=area,Rmax=Rmax,T=T,units=len(U)),open('dom.json','w'))
