"""One-at-a-time target intervals, using unchanged static solver."""
from pathlib import Path
import sys,json
from copy import deepcopy
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.optimize import brentq
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from nvl72.config import load_config
from nvl72.solver import solve
D=Path(__file__).parent/'fixed_sizing'
S=json.loads((D/'summary.json').read_text());BASE=load_config(D/'optimized_fixed.yaml')
IDS=BASE['rack']['layout'];Q=np.array(S['Q']);R=np.array(S['R']);TARGET=S['target']
def run(c,q):
 c=deepcopy(c);c['rack']['flow_LPM']=float(q);r=solve(c);t=np.array([x['T_out_C'] for x in r['trays']]);m=r['metrics']
 return {'q':float(q),'J':m['pump_electrical_W']/115.56,'pump':m['pump_electrical_W'],'head':m['system_dp_Pa'],'thermal':float(max(max(t+R*Q)-80,max(t)-65))}
def trial(i,scale):
 c=deepcopy(BASE);tid=IDS[i];pipe=.008 if tid.startswith('C') else .006;d=S['bores_mm'][i];d=pipe if d is None else d/1000
 bore=min(pipe,d*np.sqrt(scale));c['branches']['overrides'][tid]['orifice_diameter_m']=None if bore>=pipe-1e-12 else float(bore)
 hi=run(c,130.)
 if hi['thermal']>0:
  return dict(hi,scale=float(scale),bore_mm=bore*1000,score=hi['thermal']+1,feasible=False)
 q=brentq(lambda q:run(c,q)['thermal'],90,130,xtol=2e-6);v=run(c,q)
 score=max(v['J']/TARGET-1,v['head']/(160000-45000*(q/120)**2)-1,q/130-1)
 return dict(v,scale=float(scale),bore_mm=bore*1000,score=score,feasible=score<=1e-6)
def branch(i):
 pipe=8 if IDS[i].startswith('C') else 6;d=S['bores_mm'][i] or pipe;upper=(pipe/d)**2
 scales=np.unique(np.r_[np.linspace(.7,min(1.3,upper),13),1,upper])
 vals=[trial(i,x) for x in scales]
 low=brentq(lambda a:trial(i,a)['score'],.5,1,xtol=2e-6)
 top=trial(i,upper)
 high=upper if top['feasible'] else brentq(lambda a:trial(i,a)['score'],1,upper,xtol=2e-6)
 return {'tray':IDS[i],'lo_scale':low,'hi_scale':high,'lo_mm':d*np.sqrt(low),'hi_mm':d*np.sqrt(high),'upper_is_open':top['feasible'],'samples':vals,'lower':trial(i,low),'upper':trial(i,high)}
if __name__=='__main__':
 with ProcessPoolExecutor(max_workers=4) as pool:
  rows=[]
  for row in pool.map(branch,range(27)):
   rows.append(row);print(row['tray'],row['lo_mm'],row['hi_mm'],flush=True)
 qhi=brentq(lambda q:run(BASE,q)['J']-TARGET,S['optimized']['q'],120)
 result={'target':TARGET,'flow_interval':[S['optimized']['q'],qhi],'branches':rows,'definition':'One branch area varied; others fixed at optimum; rack flow re-minimized; solid<=80, outlet<=65, flow<=130, assumed pump envelope, J<=target. Optional HX/chip screens excluded.'}
 (D/'ranges.json').write_text(json.dumps(result,indent=2))
 print('FLOW',result['flow_interval'],flush=True)
