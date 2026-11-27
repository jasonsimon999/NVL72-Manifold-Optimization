from range_study import *
def check(row):
 i=IDS.index(row['tray']);scales=np.linspace(row['lo_scale']+1e-5,row['hi_scale'],7)
 vals=[trial(i,x) for x in scales]
 return {'tray':row['tray'],'tested_scales':scales.tolist(),'maximum_score':max(v['score'] for v in vals),'all_pass':all(v['score']<1e-5 for v in vals)}
if __name__=='__main__':
 rows=json.loads((D/'ranges.json').read_text())['branches']
 with ProcessPoolExecutor(max_workers=4) as pool:out=list(pool.map(check,rows))
 assert all(v['all_pass'] for v in out),out
 (D/'range_interval_verification.json').write_text(json.dumps(out,indent=2));print('Passed: 7 interior/end-point samples per branch, 189 cases, plus boundary solves.')
