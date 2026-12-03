import numpy as np, math, json, sys
cfg=json.load(open('cfg.json')); a,b=cfg['a'],cfg['b']; sa=math.sqrt(a)
from fractions import Fraction as Fr
Ef=[[Fr(c) for c in r] for r in cfg['E']]
E=np.array([[float(c) for c in r] for r in Ef])
assert a>0, 'need a>0 for this embedding'
I2=np.eye(2); Ii=np.array([[sa,0],[0,-sa]]); Ij=np.array([[0,b],[1,0]]); Ik=Ii@Ij
px,py=0.3137,1.2718; s=math.sqrt(py); A=np.array([[s,px/s],[0,1/s]]); Ai=np.linalg.inv(A)
Bs=[Ai@M@A for M in (I2,Ii,Ij,Ik)]
G=np.array([[np.sum(Bs[m]*Bs[n]) for n in range(4)] for m in range(4)]); Gz=E@G@E.T
json.dump(dict(A=A.tolist(),px=px,py=py,a=a,b=b,E=E.tolist()),open('form.json','w'))
T=float(sys.argv[1]); X=2*math.cosh(T)
# Fincke-Pohst on Gz
L=np.linalg.cholesky(Gz)   # Gz = L L^T ; q(z)=|L^T z|^2
Q=np.zeros((4,4)); Arr=Gz.copy()
for i in range(4):
    Q[i,i]=Arr[i,i]
    for j in range(i+1,4): Q[i,j]=Arr[i,j]/Arr[i,i]
    for k in range(i+1,4):
        for l in range(i+1,4): Arr[k,l]-=Arr[i,k]*Arr[i,l]/Arr[i,i]
from fractions import Fraction as Fr

def nrd_z(z):
    x=[sum(z[m]*Ef[m][r] for m in range(4)) for r in range(4)]
    return x[0]**2-a*x[1]**2-b*x[2]**2+a*b*x[3]**2
import os, subprocess
USE_PY=('--python' in sys.argv)
from math import lcm as _lcm
KS=1
for r in Ef:
    for x in r: KS=_lcm(KS,x.denominator)
E2=[[KS*c for c in r] for r in Ef]
if not USE_PY and all(x.denominator==1 for r in E2 for x in r):
    src=os.path.join(os.path.dirname(os.path.realpath(__file__)),'units.c'); exe=os.path.abspath('units_bin')
    if not os.path.exists(exe) or os.path.getmtime(exe)<os.path.getmtime(src):
        subprocess.run(['gcc','-O2','-o',exe,src,'-lm'],check=True)
    inp=f"{a} {b} {X!r} {KS}\n"+"\n".join(" ".join(repr(float(v)) for v in row) for row in Q)+"\n"+"\n".join(" ".join(repr(float(v)) for v in row) for row in Gz)+"\n"+"\n".join(" ".join(str(int(v)) for v in row) for row in E2)+"\n"
    p=subprocess.run([exe],input=inp,capture_output=True,text=True,check=True)
    open('units.txt','w').write(p.stdout); n=p.stdout.count("\n")
    print("units (with ±):",n,"X",X,"[compiled;",p.stderr.strip()+"]"); sys.exit(0)
out=[]
def rec(i,z,rem):
    if i<0:
        if nrd_z(z)==1:
            zz=np.array(z,float); F=zz@Gz@zz; out.append((list(z),F))
        return
    c=-sum(Q[i,j]*z[j] for j in range(i+1,4)); r=math.sqrt(max(rem,0)/Q[i,i])
    for zi in range(math.ceil(c-r),math.floor(c+r)+1):
        t=zi-c; nrem=rem-Q[i,i]*t*t
        if nrem<-1e-9: continue
        z[i]=zi; rec(i-1,z,nrem)
    z[i]=0
rec(3,[0,0,0,0],X)
with open('units.txt','w') as f:
    for z,F in out: f.write(" ".join(map(str,z))+f" {F:.10f}\n")
print("units (with ±):",len(out),"X",X)
