from pathlib import Path
import json,numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path(__file__).parent/'fixed_sizing';r=json.loads((D/'summary.json').read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12,'axes.spines.top':False,'axes.spines.right':False})
fig,(a,b)=plt.subplots(1,2,figsize=(13.4,4.1),layout='constrained')
for name,col,key in [('No plates','#3b60a6','no_orifices'),('Sized fixed plates','#008575','optimized')]:
 v=[x for x in r['flow_sweep'] if x['design']==('No orifices' if key=='no_orifices' else 'Optimized fixed') and x['q']<=120];q=np.array([x['q'] for x in v]);p=np.array([x['J'] for x in v]);pt=r[key]
 a.plot(q,p,color=col,lw=1.5,ls=':',alpha=.6)
 a.plot(np.r_[pt['q'],q[q>pt['q']]],np.r_[pt['J'],p[q>pt['q']]],color=col,lw=2.8,label=name)
 a.scatter(pt['q'],pt['J'],s=80,color=col,zorder=5)
 a.annotate(f"{pt['q']:.1f} L/min\n{pt['J']:.3f} W/kW",(pt['q'],pt['J']),xytext=(-15,18),textcoords='offset points',color=col,weight='bold',fontsize=12)
a.set(xlabel='Total rack flow [L/min]',ylabel='Pumping power per IT load J [W/kW]',title='Compare the dots: minimum cooling flow',xlim=(89,121),ylim=(.9,3.65));a.grid(alpha=.15);a.legend(loc='upper left',fontsize=11)
a.text(90,1.0,'Dotted = insufficient cooling',fontsize=10,color='#555')
for file,col,label in [('no_orifices','#3b60a6','No plates'),('optimized_fixed','#008575','Sized fixed plates')]:
 df=pd.read_csv(D/f'{file}_trays.csv');b.plot(range(27),df.actual_flow_LPM,color=col,lw=2,marker='o',ms=3,label=label)
b.set(xlabel='Tray in rack order',ylabel='Branch flow [L/min]',title='Why it saves: less excess switch flow',xticks=[0,8,9,17,18,26],xticklabels=['C01','C09','S01','S09','C10','C18'],ylim=(0,6));b.grid(alpha=.15);b.axvspan(8.5,17.5,color='#008575',alpha=.07);b.text(13,5.5,'Switch trays',ha='center',color='#008575');b.legend(loc='lower right',fontsize=11)
b.tick_params(axis='x',labelrotation=50)
fig.savefig(D/'consolidated_results.png',dpi=220)
