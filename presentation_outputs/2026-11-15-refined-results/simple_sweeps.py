from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path(__file__).parent/'fixed_sizing';r=json.loads((D/'summary.json').read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12,'axes.spines.top':False,'axes.spines.right':False})
fig,(a,b)=plt.subplots(1,2,figsize=(13.4,4.1),gridspec_kw={'width_ratios':[1.12,1]},layout='constrained')
for name,col,key in [('No orifices','#3b60a6','no_orifices'),('Optimized fixed','#008575','optimized')]:
 v=[x for x in r['flow_sweep'] if x['design']==name and x['q']<=120];q=np.array([x['q'] for x in v]);p=np.array([x['pump'] for x in v]);pt=r[key]
 a.plot(q,p,color=col,lw=1.5,ls=':',alpha=.7)
 q2=np.r_[pt['q'],q[q>pt['q']]];p2=np.r_[pt['pump'],p[q>pt['q']]]
 a.plot(q2,p2,color=col,lw=2.8,label=name);a.scatter(pt['q'],pt['pump'],s=65,color=col,zorder=5)
 a.annotate(f"{pt['q']:.1f} L/min\n{pt['pump']:.0f} W",(pt['q'],pt['pump']),xytext=(-10,18),textcoords='offset points',color=col,weight='bold',fontsize=12)
a.set(xlabel='Total rack flow [L/min]',ylabel='Pump electricity [W] — lower is better',title='1. Less required flow saves pump power',xlim=(89,121),ylim=(110,430));a.grid(alpha=.15);a.legend(loc='upper left',fontsize=11)
a.text(90,119,'Dotted = insufficient cooling; dots = minimum flow',fontsize=10,color='#555')
labels=['Compute: area −25%','Compute: area +25%','Switch: area −25%','Switch: area +25%']
for y,(kind,scale) in enumerate([('C',.75),('C',1.25),('S',.75),('S',1.25)]):
 vals=[100*(x['J']/r['optimized']['J']-1) for x in r['sensitivity'] if x['tray'].startswith(kind) and x['scale']==scale];lo,hi=min(vals),max(vals);col='#3b60a6' if kind=='C' else '#008575'
 b.barh(y,hi,color=col,alpha=.8,height=.5);b.scatter([lo],[y],color=col,s=18)
 label=f'+{lo:.1f} to {hi:.1f}%' if scale==.75 else ('0 to +0.06%' if kind=='C' else '+0.19 to 0.20%')
 b.text(hi+3,y,label,va='center',fontsize=11,weight='bold')
b.set(yticks=range(4),yticklabels=labels,xlim=(0,200),xlabel='Extra pump power versus optimized [%]',title='2. Too-small openings can waste power');b.invert_yaxis();b.set_xticks([0,50,100,150]);b.grid(axis='x',alpha=.15)
fig.savefig(D/'simple_sweeps.png',dpi=220);plt.close(fig)
