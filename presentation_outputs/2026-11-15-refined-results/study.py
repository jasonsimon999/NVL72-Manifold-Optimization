import sys,json
from pathlib import Path
import numpy as np
from copy import deepcopy
from scipy.optimize import brentq
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
from nvl72.dynamic.baseline import optimized_reference
from nvl72.dynamic.simulation import prepare
from nvl72.dynamic.settings import settings
from nvl72.hydraulics import solve_network
from nvl72.cdu import pump_head
p=prepare(optimized_reference(ROOT),settings())
c=p['config']; ps,pb,pr=p['props']; base=p['branches']; heat=p['electrical']; R=np.array([.004 if k=='compute' else .012 for k in p['kinds']]); cp=float(ps.cp)
maxerr=0.;maxmass=0.
def evaluate(branches,q):
 global maxerr,maxmass
 h=solve_network(c,branches,q/60000*float(ps.rho),ps,pb,pr)
 maxerr=max(maxerr,h.residual_Pa);maxmass=max(maxmass,h.mass_error)
 T=p['inlet']+heat/(h.mass_flow*cp)+R*heat
 J=h.head_Pa*q/60000/.6/(sum(heat)/1000)
 return dict(q=q,J=J,T=float(max(T)),head=h.head_Pa,pump=J*sum(heat)/1000,pump_ok=h.head_Pa<=float(pump_head(q/60000,c['cdu'])),mass=h.mass_flow.tolist())
def sized(ac,asw):
 b=deepcopy(base)
 for i,x in enumerate(b):
  a=ac if p['kinds'][i]=='compute' else asw
  x['orifice_diameter_m']=None if a>=np.pi*x['diameter_m']**2/4*1e6-.0001 else np.sqrt(a*1e-6*4/np.pi)
  x['restriction_K']=0.
 return b
def minpoint(b):
 q=brentq(lambda q:evaluate(b,q)['T']-80,10,1000,xtol=1e-7)
 return evaluate(b,q)
fixed=minpoint(base)
grid=[]
for ac in [8,12,20,30,40,50.2654824574]:
 for a in np.arange(.8,4.01,.1):
  r=minpoint(sized(ac,a));r.update(ac=ac,asw=float(a));grid.append(r)
best=min([r for r in grid if r['pump_ok'] and r['q']<=130],key=lambda r:r['J'])
curves={}
for label,b in [('fixed',base),('resized',sized(best['ac'],best['asw']))]:
 curves[label]=[evaluate(b,float(q)) for q in np.arange(70,131,2)]
individual=[]
for i in range(27):
 for scale in [.5,.75,1.,1.25,1.5]:
  b=deepcopy(base);x=b[i];a=np.pi*(x.get('orifice_diameter_m') or x['diameter_m'])**2/4
  a=min(a*scale,np.pi*x['diameter_m']**2/4)
  x['orifice_diameter_m']=None if a>=np.pi*x['diameter_m']**2/4-1e-14 else np.sqrt(4*a/np.pi)
  r=minpoint(b);r.update(tray=p['ids'][i],scale=scale,area=a*1e6);individual.append(r)
out=dict(scope='Steady limit of existing dynamic model; frozen design-point fluid properties; no actuator losses; full load; separate presentation study',fixed=fixed,best=best,grid=grid,curves=curves,individual=individual,pressure_residual=maxerr,mass_residual=maxmass,cp=cp,rho=float(ps.rho),heat=heat.tolist(),ids=p['ids'],kinds=p['kinds'],baseline_areas=[np.pi*(b.get('orifice_diameter_m') or b['diameter_m'])**2/4*1e6 for b in base])
Path(__file__).with_name('results.json').write_text(json.dumps(out,indent=2))
print(json.dumps({k:out[k] for k in ['fixed','best','pressure_residual','mass_residual','cp','rho']},indent=2))
