import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter
from pathlib import Path
D=Path(__file__).resolve().parent;r=json.loads((D/'results.json').read_text());target=.9*r['fixed']['J']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12,'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#16354f','text.color':'#16354f','axes.titleweight':'bold'})
blue='#3b60a6';teal='#008575';red='#a50021'
fig,ax=plt.subplots(figsize=(8.3,4.15),layout='constrained')
for name,color,label in [('fixed',blue,'Frozen reference bores'),('resized',teal,'Resized switch bores')]:
 vals=r['curves'][name];x=np.array([v['q'] for v in vals]);y=np.array([v['J'] for v in vals]);ok=np.array([v['T']<=80 and v['pump_ok'] for v in vals])
 ax.plot(x,np.where(ok,y,np.nan),color=color,lw=2.6,label=label)
 ax.plot(x,np.where(~ok,y,np.nan),color=color,lw=2,ls=':')
 pt=r['fixed' if name=='fixed' else 'best'];ax.scatter(pt['q'],pt['J'],color=color,s=45,zorder=5)
ax.axhline(target,color=red,ls='--',lw=1.5,label=f'10% target: {target:.3f}')
ax.axhline(11/.810,color='#777777',ls='-.',label='Literature context: 13.6 [5]')
ax.set(xlabel='Rack flow qᵣ  [L/min]',ylabel='Pump / IT load J  [W/kW]',yscale='log',ylim=(.5,18),xlim=(70,130))
ax.set_yticks([.5,1,2,4,8,13.6]);ax.set_yticklabels(['0.5','1','2','4','8','13.6'])
ax.grid(alpha=.2);ax.legend(loc='upper left',fontsize=10,ncol=2)
fig.savefig(D/'flow.png',dpi=200);plt.close(fig)
fig,(ax,bx)=plt.subplots(1,2,figsize=(11.8,4.5),layout='constrained',gridspec_kw={'width_ratios':[1.1,1]})
for ac,col in [(20,'#b4becb'),(30,'#7e91ab'),(40,blue),(50.2654824574,teal)]:
 vals=[v for v in r['grid'] if v['ac']==ac];x=[v['asw'] for v in vals];y=[v['J'] for v in vals]
 ax.plot(x,y,label=f'Compute area {ac:.1f} mm²',color=col,lw=2)
for a in [ax,bx]:
 a.axhline(target,color=red,ls='--',lw=1.3,label=f'Target {target:.3f}')
 a.axhline(13.58,color='#888',ls='-.',label='Literature 13.6 [5]')
 a.set_yscale('log');a.set_ylim(1.35,18);a.set_yticks([1.5,2,4,8,13.6]);a.set_yticklabels(['1.5','2','4','8','13.6']);a.yaxis.set_minor_formatter(NullFormatter());a.grid(alpha=.2)
ax.set(xlabel='Each switch orifice area [mm²]',ylabel='Minimum thermal-feasible J [W/kW]',title='Joint class-area sweep')
ax.legend(fontsize=9,loc='upper left');ax.scatter(r['best']['asw'],r['best']['J'],color=teal,s=50,zorder=5)
for n,tid in enumerate(r['ids']):
 vals=[v for v in r['individual'] if v['tray']==tid];yy=[v['J'] for v in vals]
 bx.plot([n,n],[min(yy),max(yy)],color=blue if tid[0]=='C' else teal,lw=3)
 bx.scatter([n]*len(yy),yy,color=blue if tid[0]=='C' else teal,s=8)
bx.set(xlabel='Individual tray orifice varied; all others frozen',title='All 27 independent area checks',xlim=(-1,27))
bx.set_xticks(range(27));bx.set_xticklabels(r['ids'],rotation=90,fontsize=7)
bx.axhline(r['fixed']['J'],color=blue,ls=':',lw=1)
fig.savefig(D/'areas.png',dpi=200);plt.close(fig)
