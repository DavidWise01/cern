import numpy as np, json, math, sys
from scipy.linalg import eigh
a=float(sys.argv[1]); K=12; N=3000
u=np.linspace(-a,a,2*N+1); x=u/a; du=u[1]-u[0]
psi=np.array([(1-x*x)**3*x**(2*k) for k in range(K)])
vals=sorted(json.load(open('spec_klein_p2_'+str(json.load(open('cfg.json'))['hfem'])+'.json'))['vals'])[1:]
rj=np.sqrt(np.array(vals)-0.25)
W8=np.gradient(u)
def V(rs): return np.cos(np.outer(rs,u))@(psi.T*W8[:,None])
F=V(rj); QB=F.T@F
rs=np.linspace(rj[-1],80,8000); Ft=V(rs); from fractions import Fraction as _F
A4=float(_F(json.load(open('stage1.json'))['area_over_pi'])/4)
Q2=(Ft*(np.gradient(rs)*rs*2*A4)[:,None]).T@Ft; QB+=Q2   # Weyl density 2r (A/4π=1)
QB=(QB+QB.T)/2; QB+=1e-12*np.trace(QB)*np.eye(len(QB)); print("QB eig min/max",np.linalg.eigvalsh(QB)[[0,-1]])
def vt(t): return (np.cosh(t*u)*W8)@psi.T
for rstar in [float(s) for s in sys.argv[2:]]:
    rr=np.linspace(0,rstar,80) if rstar>0 else np.array([0.0])
    W=V(rr).T@V(rr)/len(rr)+0.02*np.mean([np.outer(vt(t),vt(t)) for t in np.linspace(0,0.5,20)],axis=0)
    w,Vv=eigh(W,QB); c=Vv[:,-1]; c=c/math.sqrt(c@QB@c)
    hr=(V(np.linspace(0,max(rstar,1e-6),500))@c)**2; ht=np.array([(vt(t)@c)**2 for t in np.linspace(0,0.5,60)])
    m=min(hr.min(),ht.min()); print(f"r*={rstar} (λ*={0.25+rstar**2:.4f}): min h / B = {m:.4f}",flush=True)
    np.save(f'c_{rstar}.npy',c)
