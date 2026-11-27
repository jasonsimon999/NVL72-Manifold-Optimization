from pathlib import Path
import json,numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path(__file__).parent/'fixed_sizing';s=json.loads((D/'summary.json').read_text());r=json.loads((D/'ranges.json').read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12,'axes.spines.top':False,'axes.spines.right':False})
fig,axs=plt.subplots(1,3,figsize=(14.4,4.7),width_ratios=[1.35,1,1],layout='constrained')
a=axs[0]
for name,col,key in [('No plates','#3b60a6','no_orifices'),('Sized fixed','#008575','optimized')]:
 v=[x for x in s['flow_sweep'] if x['design']==('No orifices' if key=='no_orifices' else 'Optimized fixed') and x['q']<=120];q=np.array([x['q'] for x in v]);j=np.array([x['J'] for x in v]);pt=s[key]
 a.plot(q,j,color=col,ls=':',alpha=.6)
 a.plot(np.r_[pt['q'],q[q>pt['q']]],np.r_[pt['J'],j[q>pt['q']]],color=col,lw=2.5,label=name)
 a.scatter(pt['q'],pt['J'],s=55,color=col,zorder=5)
 a.annotate(f"{pt['q']:.1f} L/min\n{pt['J']:.3f}",(pt['q'],pt['J']),xytext=(-8,18),textcoords='offset points',color=col,weight='bold',fontsize=11)
a.axvspan(*r['flow_interval'],color='#008575',alpha=.08)
a.set(xlabel='Rack flow [L/min]',ylabel='Pump / IT load J [W/kW]',title='A. Change total flow',xlim=(89,121),ylim=(.9,3.6));a.legend(loc='upper left',fontsize=10)
for ax,kind,name in zip(axs[1:],['C','S'],['18 compute branches','9 switch branches']):
 for row in r['branches']:
  if not row['tray'].startswith(kind):continue
  v=[x for x in row['samples'] if x['scale']<=1.30001];valid=[x for x in v if x['thermal']<=1e-4]
  col='#3b60a6' if kind=='C' else '#008575'
  ok=np.array([x['head']<=160000-45000*(x['q']/120)**2 for x in valid])
  xs=np.array([x['scale'] for x in valid]);ys=np.array([x['J'] for x in valid])
  ax.plot(xs,ys,color=col,alpha=.4,lw=1.3,ls=':')
  ax.plot(xs,np.where(ok,ys,np.nan),color=col,alpha=.6,lw=1.3)
  ax.scatter(xs[~ok],ys[~ok],marker='x',s=25,color='#a50021')
 ax.axvline(1,color='#555',ls=':',lw=1);ax.set(xlabel='One opening area / optimum',title=name,xlim=(.7,1.3),ylim=(1.5,4.1),xticks=[.75,1,1.25]);ax.text(.99,1.66,'Optimum',ha='right',fontsize=10,color='#555')
for ax in axs:
 ax.axhline(s['target'],color='#a50021',ls='--',lw=1.4);ax.grid(alpha=.15)
axs[2].text(1.295,1.87,'Target 1.783',ha='right',color='#a50021',fontsize=10)
axs[2].text(.82,3.79,'× pump limit failed',color='#a50021',fontsize=10)
fig.savefig(D/'required_graphs.png',dpi=220);plt.close(fig)
# Compact actual-solver outputs at each design's own minimum thermal flow.
fig,axs=plt.subplots(2,1,figsize=(7,3.4),layout='constrained',sharex=True)
for file,col,label in [('no_orifices','#3b60a6','No plates'),('optimized_fixed','#008575','Sized fixed')]:
 df=pd.read_csv(D/f'{file}_trays.csv')
 axs[0].plot(range(27),df.T_out_C,color=col,lw=2,label=label)
 axs[1].plot(range(27),df.branch_dP_kPa,color=col,lw=2,label=label)
axs[0].set(ylabel='Outlet [°C]',ylim=(40,70));axs[0].legend(loc='lower left',fontsize=10,ncol=2)
axs[1].set(ylabel='Branch Δp\n[kPa]',xlabel='Tray in rack order',xticks=[0,8,13,18,26],xticklabels=['C01','C09','S05','C10','C18'])
for ax in axs:ax.axvspan(8.5,17.5,color='#008575',alpha=.07);ax.grid(alpha=.15)
fig.savefig(D/'outputs_compact.png',dpi=220);plt.close(fig)
