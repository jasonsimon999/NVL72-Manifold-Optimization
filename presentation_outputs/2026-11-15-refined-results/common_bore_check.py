from range_study import *
def common(d):
 c=deepcopy(BASE)
 for tid in IDS:
  if tid.startswith('S'):c['branches']['overrides'][tid]['orifice_diameter_m']=d/1000
 q=brentq(lambda q:run(c,q)['thermal'],90,180,xtol=1e-6)
 return run(c,q)
if __name__=='__main__':
 lo=brentq(lambda d:common(d)['J']-TARGET,1.4,1.445,xtol=1e-7)
 hi=brentq(lambda d:common(d)['J']-TARGET,1.445,3,xtol=1e-7)
 out={'common_switch_bore_interval_mm':[lo,hi],'lower':common(lo),'upper':common(hi),'condition':'All nine switch bores changed together; compute bores held at individually optimized values; flow re-minimized.'}
 (D/'common_bore_range.json').write_text(json.dumps(out,indent=2));print(out)
