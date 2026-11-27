import sys,json,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from nvl72.dynamic.baseline import optimized_reference
from nvl72.dynamic.simulation import run_comparison
cases=[('rack_spike',dict(scenario='rack_step')),('localized_4',dict(scenario='localized')),('long_spike',dict(scenario='rack_step',duration_s=600.,event_s=200.,spike_s=200.)),('remove_three',dict(scenario='remove_several')),('reinstall',dict(scenario='reinstall')),('spike_service',dict(scenario='localized',service_events=[dict(tray=0,disconnect_s=80.,reconnect_s=200.,ramp_s=20.)]))]
def run(job):
 name,mode,extra=job
 import numpy as np
 s=dict(controller='optimized',pump_mode=mode,sensor_noise_K=0.);s.update(extra)
 r=run_comparison(optimized_reference(ROOT),s)
 f=r['fixed'];a=r['active_candidate'];h=r['held_active'];sel=r['active']
 for k in ('time_s','liquid_W','connected'):np.testing.assert_array_equal(f[k],a[k])
 for x in (f,a):
  np.testing.assert_allclose(x['liquid_W'][1:],x['removed_W'][1:]+x['storage_W'][1:],atol=1e-5)
  assert x['summary']['pressure_residual_Pa']<1 and x['summary']['node_mass_residual_kg_s']<1e-9
 row=dict(case=name,mode=mode,settings=r['settings'],fixed=f['summary'],raw_active=a['summary'],selected=sel['summary'],held=h['summary'] if h else None,selection=r['optimization'],baseline_head_kPa=r['baseline_reference']['metrics']['system_dp_Pa']/1000)
 row['raw_pump_saving_W']=f['summary']['average_pump_W']-a['summary']['average_pump_W'];row['raw_pump_saving_pct']=100*row['raw_pump_saving_W']/f['summary']['average_pump_W'];row['raw_net_saving_W']=f['summary']['average_aux_W']-a['summary']['average_aux_W']
 (ROOT/'results/active_scenario_audit'/f'{name}_{mode}.json').write_text(json.dumps(row,indent=2))
 return {k:row[k] for k in ('case','mode','raw_pump_saving_W','raw_pump_saving_pct','raw_net_saving_W')}|{'pass':a['summary']['thermal_pass'],'selected':r['optimization']['selected_from']}
if __name__=='__main__':
 jobs=[(n,m,e) for n,e in cases for m in ('demand','constant_dp','constant_speed')]
 jobs += [('rack_spike_dt1','demand',dict(scenario='rack_step',dt_s=1.)),('rack_spike_dt05','demand',dict(scenario='rack_step',dt_s=.5)),('rack_spike_noise','demand',dict(scenario='rack_step',sensor_noise_K=.1))]
    jobs += [(prefix+'_'+controller,'constant_dp',dict(scenario=scenario,controller=controller)) for prefix,scenario in [('rack','rack_step'),('localized','localized')] for controller in ('feedforward','combined','reactive')]
    jobs += [('localized_reactive_dt05','constant_dp',dict(scenario='localized',controller='reactive',dt_s=.5)),('rack_reactive_long','constant_dp',dict(scenario='rack_step',controller='reactive',duration_s=600.,event_s=200.,spike_s=200.))]
    with ProcessPoolExecutor(max_workers=4) as pool:
  for r in pool.map(run,jobs):print(json.dumps(r),flush=True)
