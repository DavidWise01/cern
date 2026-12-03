import json,math,sys,numpy as np,triangle,time
import scipy.sparse as sp, scipy.sparse.linalg as sla
from scipy.spatial import cKDTree
t0=time.time()
h=float(sys.argv[1]); P2=sys.argv[2]=='p2'; KK=int(sys.argv[3]); mode='glued'; GEO=sys.argv[4] if len(sys.argv)>4 else 'poin'
d=json.load(open('form.json')); a,b=d['a'],d['b']; sa=math.sqrt(a)
A=np.array(d['A']); Ai=np.linalg.inv(A)
Bs=[Ai@M@A for M in (np.eye(2),np.array([[sa,0],[0,-sa]]),np.array([[0,b],[1,0]]),np.array([[sa,0],[0,-sa]])@np.array([[0,b],[1,0]]))]
E=np.array(d['E'])
# units by label: rebuild U as in dom.py
U=[];seen=set()
for line in open('units.txt'):
    z=list(map(int,line.split()[:4])); x=np.array(z)@E; M=sum(x[m]*Bs[m] for m in range(4))
    key=tuple(np.round(M*(1 if (M[0,0],M[0,1])>(0,0) else -1),6).ravel())
    if key in seen: continue
    seen.add(key)
    if abs(M[0,0]-1)<1e-9 and abs(M[1,1]-1)<1e-9 and abs(M[0,1])<1e-9: continue
    U.append(M)
D=json.load(open('dom.json')); K=np.array(D['K']); n=len(K); lab=D['labels']; pair={int(k):v for k,v in D['pair'].items()}
def lift(k): X0=1/math.sqrt(1-k@k); return np.array([X0,k[0]*X0,k[1]*X0])
def mink(X,Y): return -X[0]*Y[0]+X[1]*Y[1]+X[2]*Y[2]
def h2poin(X): return X[1:]/(1+X[0])
def poin2X(w):
    r2=w@w; return np.array([(1+r2)/(1-r2),2*w[0]/(1-r2),2*w[1]/(1-r2)])
def k2up(k):
    X=lift(k); y=1/(X[0]-X[1]); return complex(X[2]*y,y)
def up2X(zc):
    x,y=zc.real,zc.imag; return np.array([(1+x*x+y*y)/(2*y),(x*x+y*y-1)/(2*y),x/y])
def actX(M,X):
    y=1/(X[0]-X[1]); zc=complex(X[2]*y,y); w=(M[0,0]*zc+M[0,1])/(M[1,0]*zc+M[1,1]); return up2X(w)
def inv(M): return np.array([[M[1,1],-M[0,1]],[-M[1,0],M[0,0]]])
VX=[lift(k) for k in K]
def geod(X,Y,s):
    L=math.acosh(max(1,-mink(X,Y)))
    if L<1e-14: return X
    return (math.sinh((1-s)*L)*X+math.sinh(s*L)*Y)/math.sinh(L)
# boundary nodes
nodes=[]; side_nodes={}
def addnode(X): nodes.append(X); return len(nodes)-1
corner=[addnode(VX[i]) for i in range(n)]
ident=[]   # pairs of node ids to identify
done=set(); maxmaperr=0
for e in range(n):
    f=pair[e]
    if e in done: continue
    done.add(e);done.add(f)
    X,Y=VX[e],VX[(e+1)%n]; L=math.acosh(-mink(X,Y)); N=max(1,math.ceil(L/h))
    ids_e=[corner[e]]+[addnode(geod(X,Y,k/N)) for k in range(1,N)]+[corner[(e+1)%n]]
    gi=inv(U[lab[e]])
    imgs=[actX(gi,nodes[i]) for i in ids_e]
    # images run along side f from V_{f+1} to V_f
    err=max(np.linalg.norm(h2poin(imgs[0])-h2poin(VX[(f+1)%n])),np.linalg.norm(h2poin(imgs[-1])-h2poin(VX[f])))
    maxmaperr=max(maxmaperr,err)
    if f==e:   # side glued to itself (order-2 cone point at its midpoint): the image of node k is node N-k
        err2=max(np.linalg.norm(h2poin(imgs[k])-h2poin(nodes[ids_e[N-k]])) for k in range(N+1)); maxmaperr=max(maxmaperr,err2)
        ids_f=ids_e[::-1]; side_nodes[e]=ids_e
    else:
        ids_f=[corner[(f+1)%n]]+[addnode(I) for I in imgs[1:-1]]+[corner[f]]
        side_nodes[e]=ids_e; side_nodes[f]=ids_f[::-1]
    for u,v in zip(ids_e,ids_f): ident.append((u,v))
print(f"boundary nodes {len(nodes)}  max corner map error (Poincaré) {maxmaperr:.2e}")
seg=[];bnd_ids=[]
for e in range(n):
    s=side_nodes[e]
    for i in range(len(s)-1): seg.append((s[i],s[i+1]))
# side geodesic normals for distance test
normals=[]
for e in range(n):
    X,Y=VX[e],VX[(e+1)%n]
    nv=np.array([-(X[1]*Y[2]-X[2]*Y[1]), X[2]*Y[0]-X[0]*Y[2], X[0]*Y[1]-X[1]*Y[0]])  # Minkowski cross (up to sign conv)
    # normalize spacelike: ensure orthogonal to X,Y in Minkowski
    G=np.diag([-1,1,1]); M3=np.array([X@G,Y@G]); _,_,vh=np.linalg.svd(M3); nv=vh[-1]
    nv=nv/math.sqrt(mink(nv,nv)); normals.append(nv)
normals=np.array(normals)
# interior points: hyperbolic polar grid
Rmax=max(math.acosh(X[0]) for X in VX)
pts=[]
rng=np.random.default_rng(436)
r=h
while r<Rmax:
    m=max(6,math.ceil(2*math.pi*math.sinh(r)/h)); ph=rng.random()*2*math.pi
    for k in range(m):
        th=ph+2*math.pi*k/m
        pts.append(np.array([math.cosh(r),math.sinh(r)*math.cos(th),math.sinh(r)*math.sin(th)]))
    r+=h*math.sqrt(3)/2
pts.append(np.array([1.0,0,0]))
P=np.array(pts)
Gm=np.array([-1,1,1])
c0=np.array([1.0,0,0])@ (normals*Gm).T; sg=np.sign(c0)
keep=np.zeros(len(P),bool)
for i0 in range(0,len(P),20000):
    sd=(P[i0:i0+20000]*Gm)@normals.T
    ins=np.all(sd*sg>0,axis=1); dist=np.min(np.abs(np.arcsinh(sd)),axis=1)
    keep[i0:i0+20000]=ins&(dist>0.5*h)
P=P[keep]
print(f"interior points {len(P)} (Rmax {Rmax:.3f})")
nb=len(nodes); allX=np.vstack([np.array(nodes),P])
W=np.array([h2poin(X) for X in allX])
tri=triangle.triangulate(dict(vertices=W,segments=np.array(seg)),'pY')
assert len(tri['vertices'])==len(W), "Steiner points added"
T=tri['triangles']; print(f"triangles {len(T)}")

# ---------- DOFs ----------
par={}
def find(x):
    par.setdefault(x,x)
    while par[x]!=x: par[x]=par[par[x]]; x=par[x]
    return x
def union(a,b): par[find(a)]=find(b)
nv=len(W)
for i in range(nv): find(('v',i))
for u,v in ident: union(('v',u),('v',v))
T=np.array(T)
if P2:
    # edges
    for tr in T:
        for a_,b_ in ((tr[0],tr[1]),(tr[1],tr[2]),(tr[2],tr[0])): find(('e',min(a_,b_),max(a_,b_)))
    # pair boundary edges along identified sides
    done=set()
    for e in range(n):
        f=pair[e]
        if e in done: continue
        done.add(e);done.add(f)
        se,sf=side_nodes[e],side_nodes[f][::-1]   # sf now aligned with se (ids_f order)
        for i in range(len(se)-1):
            union(('e',min(se[i],se[i+1]),max(se[i],se[i+1])),('e',min(sf[i],sf[i+1]),max(sf[i],sf[i+1])))
roots={};
def did(key):
    r=find(key)
    if r not in roots: roots[r]=len(roots)
    return roots[r]
# quadrature: collapsed Gauss 5x5 on reference triangle (0,0),(1,0),(0,1)
gx,gw=np.polynomial.legendre.leggauss(5); gx=(gx+1)/2; gw=gw/2
QP=[];QW=[]
for i in range(5):
    for j in range(5):
        u=gx[i]; v=gx[j]*(1-u); QP.append((u,v)); QW.append(gw[i]*gw[j]*(1-u))
QP=np.array(QP);QW=np.array(QW)   # weights sum to 1/2
L1=1-QP[:,0]-QP[:,1]; L2=QP[:,0]; L3=QP[:,1]
if P2:
    Phi=np.stack([L1*(2*L1-1),L2*(2*L2-1),L3*(2*L3-1),4*L1*L2,4*L2*L3,4*L3*L1],1)   # nq x 6
    # gradients in reference coords (d/dxi, d/deta)
    dL=np.array([[-1,-1],[1,0],[0,1]])
    def gradP2(q):
        l=[L1[q],L2[q],L3[q]]
        G=[ (4*l[0]-1)*dL[0],(4*l[1]-1)*dL[1],(4*l[2]-1)*dL[2],4*(l[0]*dL[1]+l[1]*dL[0]),4*(l[1]*dL[2]+l[2]*dL[1]),4*(l[2]*dL[0]+l[0]*dL[2])]
        return np.array(G)
    DG=np.array([gradP2(q) for q in range(len(QW))])  # nq x 6 x 2
else:
    Phi=np.stack([L1,L2,L3],1)
    DG=np.repeat(np.array([[[-1,-1],[1,0],[0,1]]],float),len(QW),0)
nb_=Phi.shape[1]
Wc=W if GEO=='poin' else allX[:,1:]/allX[:,:1]
P0=Wc[T[:,0]];P1_=Wc[T[:,1]];P2_=Wc[T[:,2]]
J=np.stack([P1_-P0,P2_-P0],2)    # nt x 2 x 2 (columns)
detJ=J[:,0,0]*J[:,1,1]-J[:,0,1]*J[:,1,0]
flip=detJ<0
detJ=np.abs(detJ)
Jinv=np.linalg.inv(J)            # nt x 2 x 2
X=P0[:,None,:]+QP[None,:,0,None]*(P1_-P0)[:,None,:]+QP[None,:,1,None]*(P2_-P0)[:,None,:]
r2=np.sum(X*X,2)
if GEO=='poin':
    rho2=(2/(1-r2))**2; sw=np.ones_like(r2)
else:
    rho2=(1-r2)**-1.5; sw=(1-r2)**-0.5
area=np.sum(rho2*QW[None,:]*detJ[:,None])
# physical gradients: grad = DG @ Jinv  (row vector convention)
Gp=np.einsum('qbk,tkl->tqbl',DG,Jinv)   # nt x nq x nb x 2
if GEO=='poin':
    Ke=np.einsum('tqal,tqbl,q,t->tab',Gp,Gp,QW,detJ)
else:
    # metric factor (I - x x^T) / sqrt(1-r^2)
    Gx=np.einsum('tqal,tql->tqa',Gp,X)
    Ke=np.einsum('tqal,tqbl,tq,q,t->tab',Gp,Gp,sw,QW,detJ)-np.einsum('tqa,tqb,tq,q,t->tab',Gx,Gx,sw,QW,detJ)
Me=np.einsum('qa,qb,tq,q,t->tab',Phi,Phi,rho2,QW,detJ)
# local dof ids
loc=[]
for tr in T:
    ids=[did(('v',tr[0])),did(('v',tr[1])),did(('v',tr[2]))]
    if P2:
        for a_,b_ in ((tr[0],tr[1]),(tr[1],tr[2]),(tr[2],tr[0])): ids.append(did(('e',min(a_,b_),max(a_,b_))))
    loc.append(ids)
loc=np.array(loc); nd=len(roots)
R=np.repeat(loc,nb_,1).ravel(); C=np.tile(loc,(1,nb_)).ravel()
Km=sp.csr_matrix((Ke.ravel(),(R,C)),shape=(nd,nd)); Mm=sp.csr_matrix((Me.ravel(),(R,C)),shape=(nd,nd))
print(f"[{GEO}] flipped(orientation-normalised) {int(flip.sum())}  "+f"{'P2' if P2 else 'P1'} exact-quad  dofs {nd}  mesh hyperbolic area {area:.4f} = {area/math.pi:.5f}π",flush=True)
vals=sla.eigsh(Km,k=KK,M=Mm,sigma=-0.05,which='LM',return_eigenvectors=False); vals=np.sort(vals)
print("low",np.round(vals[:5],5),"top",vals[-1])
json.dump(dict(h=h,p2=P2,dofs=nd,area=area,vals=vals.tolist(),secs=time.time()-t0),open(f"spec_{GEO}_{'p2' if P2 else 'p1'}_{h}.json",'w'))
print(f"{time.time()-t0:.1f}s")
