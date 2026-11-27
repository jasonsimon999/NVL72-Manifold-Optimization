from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path(__file__).parent/'fixed_sizing';s=json.loads((D/'summary.json').read_text());r=json.loads((D/'ranges.json').read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':14,'axes.spines.top':False,'axes.spines.right':False})
fig,(a,b)=plt.subplots(1,2,figsize=(14.4,4.7),layout='constrained')
for name,col,key in [('No orifice','#3b60a6','no_orifices'),('Fixed orifices','#008575','optimized')]:
 v=[x for x in s['flow_sweep'] if x['design']==('No orifices' if key=='no_orifices' else 'Optimized fixed') and x['q']<=120];q=np.array([x['q'] for x in v]);j=np.array([x['J'] for x in v]);pt=s[key]
 a.plot(q,j,color=col,ls=':',alpha=.6)
 a.plot(np.r_[pt['q'],q[q>pt['q']]],np.r_[pt['J'],j[q>pt['q']]],color=col,lw=2.5,label=name)
 a.scatter(pt['q'],pt['J'],s=65,color=col,zorder=5)
 a.annotate(f"{pt['q']:.1f} L/min\n{pt['J']:.3f}",(pt['q'],pt['J']),xytext=(-8,18),textcoords='offset points',color=col,weight='bold',fontsize=13)
a.axvspan(*r['flow_interval'],color='#008575',alpha=.08)
a.set(xlabel='Rack flow [L/min]',ylabel='Pumping power / IT load [W/kW]',title='A. Change total rack flow',xlim=(89,121),ylim=(.9,3.6));a.legend(loc='upper left',fontsize=12)
first=True
for row in r['branches']:
 if not row['tray'].startswith('S'):continue
 v=[x for x in row['samples'] if x['scale']<=1.30001 and x['thermal']<=1e-4]
 xs=np.array([x['bore_mm'] for x in v]);ys=np.array([x['J'] for x in v])
 b.plot(xs,ys,color='#008575',alpha=.55,lw=2,label='Fixed orifices' if first else None);first=False
b.axhline(s['no_orifices']['J'],color='#3b60a6',lw=2,label='No orifice (reference)')
diameters=[np.sqrt(4*s['areas_mm2'][i]/np.pi) for i,t in enumerate(s['ids']) if t.startswith('S')]
b.scatter(diameters,[s['optimized']['J']]*len(diameters),color='#008575',s=55,zorder=5)
b.annotate('Optimized ≈1.44 mm\nJ = 1.622 W/kW',(np.mean(diameters),s['optimized']['J']),xytext=(1.49,2.33),arrowprops={'arrowstyle':'->','color':'#008575'},color='#008575',fontsize=13,weight='bold')
b.set(xlabel='Switch-orifice bore diameter [mm]',ylabel='Pumping power / IT load [W/kW]',title='B. Change one switch opening',xlim=(1.33,1.66),ylim=(1.5,2.65));b.legend(loc='upper left',fontsize=11)
for ax in [a,b]:ax.axhline(s['target'],color='#a50021',ls='--',lw=1.4);ax.grid(alpha=.15)
b.text(1.65,1.81,'Target 1.783',ha='right',color='#a50021',fontsize=12)
fig.savefig(D/'readable_switch_graphs.png',dpi=220)
