from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter
D=Path(__file__).parent/'fixed_sizing';r=json.loads((D/'summary.json').read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12,'axes.spines.top':False,'axes.spines.right':False})
fig,(a,b)=plt.subplots(1,2,figsize=(11.8,4.2),layout='constrained')
for name,col in [('No orifices','#3b60a6'),('Optimized fixed','#008575')]:
 v=[x for x in r['flow_sweep'] if x['design']==name];q=np.array([x['q'] for x in v]);j=np.array([x['J'] for x in v]);ok=np.array([x['Tmax']<=80.00001 and x['Toutmax']<=65.00001 and x['head']<=160000-45000*(x['q']/120)**2 for x in v])
 a.plot(q,np.where(ok,j,np.nan),color=col,lw=2,label=name);a.plot(q,np.where(~ok,j,np.nan),color=col,ls=':')
 point=r['no_orifices' if name=='No orifices' else 'optimized'];a.scatter(point['q'],point['J'],color=col,s=45)
for i,tid in enumerate(r['ids']):
 v=[x for x in r['sensitivity'] if x['tray']==tid];b.plot([x['scale'] for x in v],[x['J'] for x in v],color='#008575' if tid[0]=='S' else '#3b60a6',alpha=.6,lw=1)
for ax in [a,b]:
 ax.axhline(r['target'],color='#a50021',ls='--',label=f'10% target {r["target"]:.3f}');ax.axhline(13.58,color='#777',ls='-.',label='Literature 13.6 [5]')
 ax.set_yscale('log');ax.set_ylim(1,16);ax.set_yticks([1,1.5,2,4,8,13.6]);ax.set_yticklabels(['1','1.5','2','4','8','13.6']);ax.yaxis.set_minor_formatter(NullFormatter());ax.grid(alpha=.2)
a.set(xlabel='Rack flow [L/min]',ylabel='Pump / IT load J [W/kW]',title='Flow sweep: bores held fixed');a.legend(fontsize=9,loc='upper left')
b.set(xlabel='One branch area / its optimized area',ylabel='Minimum thermally feasible J [W/kW]',title='All 27 branch areas: one at a time');b.set_xticks([.75,1,1.25]);b.text(.76,6.5,'Blue: compute\nTeal: switch\nFlow re-minimized each time',fontsize=11)
fig.savefig(D/'design_sweeps.png',dpi=200);plt.close(fig)
fig,ax=plt.subplots(figsize=(10,3.2),layout='constrained');vals=[8 if d is None else d for d in r['bores_mm']];ax.bar(range(27),vals,color=['#3b60a6' if t[0]=='C' else '#008575' for t in r['ids']]);ax.set(xticks=range(27),xticklabels=r['ids'],ylabel='Bore diameter [mm]',title='Individually sized fixed bores; C18 has no plate');ax.tick_params(axis='x',rotation=90);fig.savefig(D/'bores.png',dpi=200);plt.close(fig)
# Replace A.5 equation image with the exact temperature-dependent energy relationship.
fig=plt.figure(figsize=(9,1.05));fig.text(.5,.5,r'$T_i=h^{-1}\!\left[h(T_{\mathrm{in}})+Q_i/\dot{m}_i\right]+R_iQ_i$',ha='center',va='center',fontsize=24);fig.savefig(D/'enthalpy_equation.png',dpi=220,bbox_inches='tight',transparent=False);plt.close(fig)
