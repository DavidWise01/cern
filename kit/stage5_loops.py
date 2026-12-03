import math, json, sys
import cls as cls26
L=float(sys.argv[1]); TMAX=int(2*math.cosh(L/2))+1
spec=[]
for t in range(3,TMAX+1):
    tot,_=cls26.predict(t)
    if tot: spec.append((t,2*math.acosh(t/2),tot))
json.dump(spec,open('loops.json','w'))
print("L",L,"traces to",TMAX,"lengths",len(spec),"oriented classes",sum(s[2] for s in spec),"first",[(t,round(l,4),m) for t,l,m in spec[:6]])
# geometric check vs units: traces present among enumerated units
import numpy as np
seen=set()
for line in open('units.txt'):
    z=list(map(int,line.split()[:4])); x0=z[0]+z[2]/2; seen.add(abs(round(2*x0)))
obs=sorted(t for t in seen if 3<=t<=12); pred=[t for t in range(3,13) if cls26.predict(t)[0]]
print("unit traces 3..12 observed",obs,"criterion",pred)
