"""Presentation-only design study using the unmodified static website solver."""
from pathlib import Path
import sys,json
from copy import deepcopy
import numpy as np,pandas as pd,yaml
from scipy.optimize import brentq,minimize
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from nvl72.config import load_config,portable_config
from nvl72.rack import tray_data
from nvl72.coolant import Coolant
from nvl72.thermal import temperatures
from nvl72.hydraulics import network_evaluator
from nvl72.orifices import bore_from_coefficient
from nvl72.solver import solve
from nvl72.plotting import comparison_figures,result_figures
OUT=Path(__file__).parent/'fixed_sizing';OUT.mkdir(exist_ok=True)
c=load_config(ROOT/'config/optimized_example.yaml');c['name']='No balancing orifices';c['balancing_mode']='resistance';c['branches']['overrides']={}
for kind in ['compute','switch']:c['branches'][kind].update(restriction_K=0.,orifice_diameter_m=None)
ids,kinds,Q,b=tray_data(c);R=np.array([.004 if k=='compute' else .012 for k in kinds]);Tin=c['rack']['supply_C'];ts=Tin+273.15
f=Coolant(c['coolant']['type'],c['coolant']['property_file']);ps=f.properties(ts)
# Same enthalpy/property equations as static solver; solid-node R screen is explicit.
Tout_limit=np.minimum(80-R*Q,65.)+273.15
mmin=Q/(f.enthalpy(Tout_limit)-f.enthalpy(ts))
def paths(m):
 tout,tr,_=temperatures(m,Q,ts,f);pb=f.properties((ts+tout)/2);pr=f.properties(tr)
 ev,_=network_evaluator(c,b,ps,pb,pr);sc,rc,loss,_,_=ev(m)
 return sc+rc+sum(loss.values()),pb
L,pb=paths(mmin)
# Epigraph formulation: choose 27 branch flows and common head; add only positive balancing loss.
def obj(x):return x[-1]*sum(x[:-1]*mmin)/float(ps.rho)/.6
def cons(x):return x[-1]-paths(x[:-1]*mmin)[0]/1e5
opt=minimize(obj,np.r_[np.ones(27),max(L)/1e5],method='SLSQP',bounds=[(1,3)]*27+[(0,5)],constraints=[{'type':'ineq','fun':cons}],options={'ftol':1e-11,'maxiter':200})
assert opt.success,opt.message
mass=opt.x[:-1]*mmin;L,pb=paths(mass);head=max(L);oc=deepcopy(c);oc['name']='Individually sized fixed orifices';oc['rack']['flow_LPM']=float(sum(mass)/ps.rho*60000)
for i,tid in enumerate(ids):
 kh=max(0.,head-L[i])/mass[i]**2
 oc['branches']['overrides'][tid]={'orifice_diameter_m':None if kh<1e-3 else bore_from_coefficient(kh,b[i]['diameter_m'],float(pb.rho[i]),.62),'restriction_K':0.}
def run(cfg,q):
 cfg=deepcopy(cfg);cfg['rack']['flow_LPM']=float(q);r=solve(cfg);t=np.array([x['T_out_C'] for x in r['trays']]);solid=t+R*Q
 return r,dict(q=float(q),head=r['metrics']['system_dp_Pa'],pump=r['metrics']['pump_electrical_W'],J=r['metrics']['pump_electrical_W']/(sum(Q)/1000),Tmax=float(max(solid)),Toutmax=float(max(t)))
def margin(cfg,q):
 r,d=run(cfg,q);return max(d['Tmax']-80,d['Toutmax']-65)
q0=brentq(lambda q:margin(c,q),90,180,xtol=1e-6)
nr,nd=run(c,q0);orr,od=run(oc,oc['rack']['flow_LPM']);c['rack']['flow_LPM']=float(q0)
assert od['Tmax']<80.0001 and od['Toutmax']<65.0001
assert np.max(abs(np.array(orr['hydraulics']['mass_flow'])-mass))<1e-6
def serial(x):
 if isinstance(x,np.ndarray):return x.tolist()
 if isinstance(x,np.generic):return x.item()
 raise TypeError(type(x).__name__)
for name,cfg,res in [('no_orifices',c,nr),('optimized_fixed',oc,orr)]:
 (OUT/f'{name}.yaml').write_text(yaml.safe_dump(portable_config(cfg),sort_keys=False))
 (OUT/f'{name}.json').write_text(json.dumps(res,default=serial,indent=2));pd.DataFrame(res['trays']).to_csv(OUT/f'{name}_trays.csv',index=False)
 result_figures(res,OUT/'model_graphs',name)
comparison_figures(nr,orr,OUT/'model_graphs')
points=[]
for name,cfg in [('No orifices',c),('Optimized fixed',oc)]:
 for q in np.arange(90,131,2):
  _,d=run(cfg,q);d['design']=name;points.append(d)
# Every physical fixed-orifice area is perturbed independently; no plate is capped at full bore.
sensitivity=[]
for i,tid in enumerate(ids):
 for scale in [.75,1,1.25]:
  cfg=deepcopy(oc);diam=cfg['branches']['overrides'][tid]['orifice_diameter_m'];area=np.pi*(diam or b[i]['diameter_m'])**2/4
  area=min(area*scale,np.pi*b[i]['diameter_m']**2/4)
  cfg['branches']['overrides'][tid]['orifice_diameter_m']=None if area>=np.pi*b[i]['diameter_m']**2/4-1e-14 else np.sqrt(4*area/np.pi)
  q=brentq(lambda q:margin(cfg,q),90,180,xtol=1e-5);_,d=run(cfg,q);d.update(tray=tid,scale=scale,area_mm2=area*1e6);sensitivity.append(d)
summary=dict(no_orifices=nd,optimized=od,saving_percent=100*(1-od['J']/nd['J']),target=.9*nd['J'],ids=ids,Q=Q,R=R,mmin=mmin,areas_mm2=[np.pi*(oc['branches']['overrides'][tid]['orifice_diameter_m'] or b[i]['diameter_m'])**2/4*1e6 for i,tid in enumerate(ids)],bores_mm=[None if oc['branches']['overrides'][tid]['orifice_diameter_m'] is None else oc['branches']['overrides'][tid]['orifice_diameter_m']*1000 for tid in ids],flow_sweep=points,sensitivity=sensitivity,optimizer_message=opt.message,maximum_pressure_residual_Pa=max(nr['validation']['pressure_residual_Pa'],orr['validation']['pressure_residual_Pa']),maximum_mass_error=max(nr['validation']['mass_relative_error'],orr['validation']['mass_relative_error']),maximum_energy_error=max(nr['validation']['energy_relative_error'],orr['validation']['energy_relative_error']))
(OUT/'summary.json').write_text(json.dumps(summary,default=serial,indent=2));print(json.dumps({k:v for k,v in summary.items() if k not in ['ids','Q','R','mmin','flow_sweep','sensitivity']},default=serial,indent=2),flush=True)
