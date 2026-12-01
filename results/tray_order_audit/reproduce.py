from pathlib import Path
import json,numpy as np,pandas as pd
import matplotlib.pyplot as plt
from nvl72.dynamic.baseline import optimized_reference
from nvl72.dynamic.settings import settings
from nvl72.dynamic.simulation import run_comparison,prepare
from nvl72.dynamic import plotting
from nvl72.dynamic.export import dumps
root=Path.cwd();s=settings(comparison_bores_mm=[[0,2],[0,1.5]])
c=optimized_reference(root);p=prepare(c,s);r=run_comparison(c,s);out=root/'results/tray_order_audit'
rows=[];checks={}
for name,a in {**r['fixed_designs'],'active_candidate':r['active_candidate']}.items():
 cp=float(p['props'][0].cp);caps=np.array([s[k+'_C_J_K']for k in a['kinds']]);dt=s['dt_s']
 removed=a['mass'][1:]*cp*(a['outlet_C'][1:]-p['inlet'])
 storage=(caps*np.diff(a['chip_C'],axis=0)+s['coolant_C_J_K']*np.diff(a['outlet_C'],axis=0))/dt
 err=a['liquid_W'][1:]-removed-storage
 for i,id in enumerate(a['ids']):
  rows.append(dict(design=name,tray=id,elevation_m=float(a['elevations_m'][i]),min_flow_LPM=float(a['flow_LPM'][:,i].min()),max_flow_LPM=float(a['flow_LPM'][:,i].max()),peak_solid_C=float(a['chip_C'][:,i].max()),peak_outlet_C=float(a['outlet_C'][:,i].max()),max_energy_residual_W=float(abs(err[:,i]).max())))
 checks[name]={'summary':a['summary'],'independent_heat_balance_W':float(abs(err).max()),'finite_outputs':all(np.isfinite(a[k]).all()for k in ['mass','chip_C','outlet_C','pump_W','head_Pa']), 'minimum_flow':float(a['mass'].min())}
view=dict(r,active=r['active_candidate'])
for name,fig in [('openings',plotting.heatmap(view,'opening')),('flows',plotting.heatmap(view,'flow_LPM')),('temperatures',plotting.heatmap(view,'chip_C')),('rack',plotting.system_snapshot(view,50))]:
 fig.savefig(out/(name+'.png'),dpi=130);plt.close(fig)
pd.DataFrame(rows).sort_values(['design','elevation_m'],ascending=[True,False]).to_csv(out/'all_trays.csv',index=False)
(out/'checks.json').write_text(dumps({'settings':s,'checks':checks,'selection':r['optimization']}))
print(dumps({'checks':checks,'selection':r['optimization']}))
