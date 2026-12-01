from pathlib import Path
import json, numpy as np
from nvl72.dynamic.baseline import optimized_reference
from nvl72.dynamic.settings import settings
from nvl72.dynamic.simulation import prepare,simulate,run_comparison,objective_score
from nvl72.dynamic.thermal import advance
from nvl72.dynamic.hydraulic import valve_branches,operating_point
from nvl72.hydraulics import network_evaluator
root=Path.cwd();c=optimized_reference(root)
s=settings(comparison_bores_mm=[[0.,2.],[0.,1.5]])
r=run_comparison(c,s);p=prepare(c,s)
out={'settings':s,'summary':{k:r[k]['summary']for k in ['fixed','active_candidate','active']},'optimization':r['optimization'],'reference_speed':p['reference_speed'],'reference_head':p['reference_head'],'props':{'rho':float(p['props'][0].rho),'mu':float(p['props'][0].mu),'cp':float(p['props'][0].cp)},'checks':{}}
for key in ['fixed','active_candidate']:
 a=r[key];dt=s['dt_s'];mass=a['mass'];rho=float(p['props'][0].rho);cp=float(p['props'][0].cp)
 caps=np.array([s[k+'_C_J_K']for k in p['kinds']]);R=np.array([s[k+'_R_K_W']for k in p['kinds']])
 storage=(caps*np.diff(a['chip_C'],axis=0)+s['coolant_C_J_K']*np.diff(a['outlet_C'],axis=0))/dt
 removed=mass[1:]*cp*(a['outlet_C'][1:]-p['inlet']);err=a['liquid_W'][1:]-removed-storage
 pump=np.maximum(0,a['head_Pa'])*mass.sum(axis=1)/rho/s['pump_efficiency']
 ep=np.sum(pump[1:])*dt/3.6e6;ea=np.sum((pump+a['valve_W'])[1:])*dt/3.6e6
 j=50
 branches=valve_branches(p['branches'],a['opening'][j] if key!='fixed' else np.zeros(27),a['connected'][j],p['props'][1].rho,np.ones(27,dtype=bool),s,active=key!='fixed')
 ev,_=network_evaluator(c,branches,*p['props']);sc,rc,loss,_,_=ev(a['mass'][j]);path=sc+rc+sum(loss.values());pres=float(np.max(abs(a['head_Pa'][j]-path)))
 out['checks'][key]={'thermal_max_W':float(abs(err).max()),'pump_max_W':float(abs(pump-a['pump_W']).max()),'pump_energy_kWh':ep,'aux_energy_kWh':ea,'energy_diff_kWh':abs(ep-a['summary']['pump_energy_kWh']),'independent_path_residual_Pa_at_100s':pres,'sample100':{'flow_LPM':float(mass[j].sum()/rho*60000),'head_kPa':float(a['head_Pa'][j]/1000),'pump_W':float(pump[j]),'load_W':float(a['liquid_W'][j].sum()),'removed_W':float(removed[j-1].sum()),'storage_W':float(storage[j-1].sum())}}
# Temporal refinement with noise disabled: preserve the 2 s sensor/control sample times.
ref=[]
for dt in [2.,1.,.5]:
 ss=dict(s,dt_s=dt,sensor_noise_K=0.)
 pp=prepare(c,ss);runs={m:simulate(pp,ss,m)for m in ['fixed','optimized']}
 ref.append({'dt':dt,**{m:{k:x['summary'][k]for k in ['peak_chip_C','peak_outlet_C','average_aux_W','pump_energy_kWh','pressure_residual_Pa','energy_residual_W']}for m,x in runs.items()}})
out['refinement']=ref
# Limiting case: locked reproduces passive exactly under identical settings.
f=simulate(p,s,'fixed');locked=simulate(p,s,'locked');out['locked_max_difference']=max(float(np.max(abs(f[k]-locked[k])))for k in ['mass','chip_C','outlet_C','pump_W','head_Pa'])
Path('/tmp/nvl72-complete/audit.json').write_text(json.dumps(out,indent=2));np.savez_compressed('/tmp/nvl72-complete/verification-run.npz',**{f'{k}_{v}':r[k][v]for k in ['fixed','active_candidate']for v in ['time_s','mass','chip_C','outlet_C','pump_W','valve_W','head_Pa','liquid_W','opening']})
print(json.dumps(out,indent=2))
