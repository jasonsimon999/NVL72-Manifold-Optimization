"""Readable paired plots; fixed gray dashed, active teal solid everywhere."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

def top_to_bottom(run):
    """Display actual elevation, independently of hydraulic array ordering."""
    z = np.asarray(run.get('elevations_m', np.arange(len(run['ids']))))
    return np.argsort(-z, kind='stable')

def heatmap_order(run):
    """Heatmap rows follow physical top-to-bottom order (C01 first in the default rack)."""
    return top_to_bottom(run)

def time_series(result, tray=0):
    f,a=result['fixed'],result['active'];t=f['time_s']
    specs=[('Rack electrical demand','kW',lambda r:r['electrical_W'].sum(axis=1)/1000),
           (f"{f['ids'][tray]} electrical demand",'W',lambda r:r['electrical_W'][:,tray]),
           ('Selected tray flow','L/min',lambda r:r['flow_LPM'][:,tray]),
           ('Selected valve position','% open',lambda r:r['opening'][:,tray]*100),
           ('Representative solid temperature','°C',lambda r:r['chip_C'][:,tray]),
           ('Selected coolant outlet','°C',lambda r:r['outlet_C'][:,tray]),
           ('Total rack flow','L/min',lambda r:r['flow_LPM'].sum(axis=1)),
           ('Pump speed / rated speed','ratio',lambda r:r['speed']),
           ('Rack differential pressure','kPa',lambda r:r['rack_head_Pa']/1000),
           ('Pump electricity','W',lambda r:r['pump_W'])]
    fig,axes=plt.subplots(5,2,figsize=(12,15),constrained_layout=True)
    for ax,(title,unit,fn) in zip(axes.flat,specs):
        for r,color,style,label in [(f,'#667085','--','Fixed'),(a,'#008c95','-','Active')]:
            y=fn(r)
            if np.isfinite(y).any():ax.plot(t,y,color=color,linestyle=style,label=label,lw=1.7)
        if title=='Selected tray flow':ax.plot(t,a['target_flow_LPM'][:,tray],':',color='#d77b18',label='Thermal target')
        if title=='Representative solid temperature':ax.axhline(result['settings']['chip_limit_C'],color='#c34835',ls=':',label='Screening ceiling')
        if title=='Selected coolant outlet':ax.axhline(result['settings']['outlet_limit_C'],color='#c34835',ls=':')
        ax.set(title=title,xlabel='Time · s',ylabel=unit);ax.grid(alpha=.15)
        if ax.get_legend_handles_labels()[0]:ax.legend(fontsize=8)
        ax.spines[['top','right']].set_visible(False)
    return fig

def heatmap(result,variable='chip_C'):
    fig,axes=plt.subplots(1,2,figsize=(12,7),constrained_layout=True)
    data=[]
    for side in ('fixed','active'):
        r=result[side]
        if variable=='flow_error':v=np.divide(r['mass']-r['target_mass'],r['target_mass'],out=np.zeros_like(r['mass']),where=r['target_mass']>0)*100
        elif variable=='electrical_W':v=r[variable]
        else:v=r[variable]
        data.append(v)
    finite=np.concatenate([v[np.isfinite(v)] for v in data])
    lo,hi=(finite.min(),finite.max()) if finite.size else (0,1)
    for ax,v,side in zip(axes,data,('fixed','active')):
        r=result[side];order=heatmap_order(r);im=ax.imshow(v[:,order].T,aspect='auto',origin='upper',extent=[0,r['time_s'][-1],len(r['ids'])-.5,-.5],vmin=lo,vmax=hi,cmap='viridis')
        ax.set_yticks(range(len(r['ids'])),np.asarray(r['ids'])[order],fontsize=8);ax.set(title=side.title(),xlabel='Time · s',ylabel='Tray · physical top → bottom')
        if variable=='opening' and not np.isfinite(v).any():
            ax.text(.5,.5,'Fixed plates: no actuator position',transform=ax.transAxes,ha='center',va='center',color='#667085')
    labels={'chip_C':'Representative solid temperature · °C','flow_LPM':'Coolant flow · L/min',
            'flow_error':'Error relative to thermal target · %','electrical_W':'Electrical demand · W',
            'opening':'Valve opening · fraction'}
    fig.colorbar(im,ax=axes,label=labels.get(variable,variable))
    return fig

def system_snapshot(result,index):
    r=result['active'];n=len(r['ids']);fig,ax=plt.subplots(figsize=(6,8))
    ax.set_xlim(0,10);ax.set_ylim(-2,n+3);ax.axis('off')
    ax.plot([1,1],[-.5,n],color='#3189c7',lw=5);ax.plot([9,9],[-.5,n],color='#d06f4b',lw=5)
    ax.text(1,n+1,'SUPPLY',ha='center',fontsize=10);ax.text(9,n+1,'RETURN',ha='center',fontsize=10)
    ax.add_patch(Rectangle((3,-1.8),4,1,facecolor='#243b53'));ax.text(5,-1.3,'CDU / PUMP',ha='center',va='center',color='white')
    ax.annotate('',(1,-.5),(3,-1.3),arrowprops=dict(arrowstyle='->'));ax.annotate('',(7,-1.3),(9,-.5),arrowprops=dict(arrowstyle='->'))
    for rank,i in enumerate(top_to_bottom(r)):
        id=r['ids'][i]
        y=n-1-rank;connected=r['connected'][index,i]>0
        color=('#d8eeee' if id.startswith('C') else '#e5ddf1') if connected else '#ddd'
        ax.plot([1,9],[y,y],color='#b3bec9',lw=1)
        ax.add_patch(Rectangle((3,y-.37),4,.74,facecolor=color,zorder=3))
        ax.text(5,y,f"{id}  {r['flow_LPM'][index,i]:.1f} L/min" if connected else f'{id}  DISCONNECTED',ha='center',va='center',fontsize=8,zorder=4)
        position=r['opening'][index,i];position=.5 if not np.isfinite(position) else position
        fixed_mode=r.get('controller') in ('fixed','fixed_fallback')
        face='#9aa4ad' if fixed_mode and connected else (plt.cm.Greens(.2+.8*position) if connected else '#999')
        ax.add_patch(Circle((2,y),.23,facecolor=face,edgecolor='#456',zorder=4))
    mode_label='fixed plates' if r.get('controller') in ('fixed','fixed_fallback') else 'variable orifices'
    ax.set_title(f"27 parallel branches · {mode_label} · t = {r['time_s'][index]:g} s",fontsize=12)
    fig.tight_layout();return fig

def tornado(rows):
    import pandas as pd
    df=pd.DataFrame(rows)
    fig,ax=plt.subplots(figsize=(9,max(4,len(df.parameter.unique())*.3)))
    if 'net_savings_W' in df:
        df=df.dropna(subset=['net_savings_W']);groups=df.groupby('parameter').net_savings_W.agg(['min','max'])
        groups=groups.loc[(groups['max']-groups['min']).sort_values().index]
        for i,(name,row) in enumerate(groups.iterrows()):ax.plot([row['min'],row['max']],[i,i],color='#008c95',lw=6,solid_capstyle='round')
        ax.set_yticks(range(len(groups)),groups.index)
    ax.axvline(0,color='#777',ls='--');ax.set_xlabel('Net auxiliary power saved · W (negative = active uses more)')
    ax.spines[['top','right']].set_visible(False);fig.tight_layout();return fig


def bore_history(result):
    trial=result.get('active_candidate',result['active']); fixed=result['fixed']
    base=fixed['orifice_diameter_mm']
    values=trial['orifice_diameter_mm']; disconnected=trial['connected']<=0
    return paired_maps(trial,[np.where(disconnected,np.nan,values),np.where(disconnected,np.nan,values-base)],['Adaptive bore · mm','Adaptive minus fixed bore · mm'],['viridis','RdBu_r'])

def service_response(result):
    trial=result.get('active_candidate',result['active']); fixed=result['fixed']
    return paired_maps(trial,[trial['flow_LPM'],trial['flow_LPM']-fixed['flow_LPM']],['Adaptive flow · L/min','Adaptive minus fixed flow · L/min'],['viridis','RdBu_r'])

def paired_maps(run,arrays,titles,maps):
    fig,axes=plt.subplots(1,2,figsize=(13,8),constrained_layout=True)
    for ax,data,title,cmap in zip(axes,arrays,titles,maps):
        cmap=plt.get_cmap(cmap).with_extremes(bad='#d0d5dd')
        finite=data[np.isfinite(data)]; bound=max(np.max(abs(finite)),1e-6) if finite.size else 1.
        options=dict(vmin=-bound,vmax=bound) if 'minus' in title else {}
        order=heatmap_order(run)
        im=ax.imshow(data[:,order].T,aspect='auto',interpolation='nearest',extent=[0,run['time_s'][-1],len(run['ids'])-.5,-.5],cmap=cmap,**options)
        ax.set_yticks(range(len(run['ids'])),np.asarray(run['ids'])[order],fontsize=8)
        ax.set(title=title,xlabel='Time · s');fig.colorbar(im,ax=ax,shrink=.7)
    return fig


def applied_loads(result):
    """Actual forcing arrays, without smoothing or regenerated workloads."""
    runs=[result['fixed'],result.get('active_candidate',result['active'])]
    fig,axes=plt.subplots(2,2,figsize=(12,9),constrained_layout=True)
    maximum=max(float(r['liquid_W'].max()) for r in runs)/1000
    for col,(run,name) in enumerate(zip(runs,['Fixed orifices','Active orifices'])):
        t=run['time_s'];ax=axes[0,col]
        ax.step(t,run['electrical_W'].sum(axis=1)/1000,where='pre',color='#667085',ls='--',label='Electrical demand')
        ax.step(t,run['liquid_W'].sum(axis=1)/1000,where='pre',color='#008c95',label='Heat entering coolant')
        ax.set(title=name+' — rack load',xlabel='Time · s',ylabel='kW');ax.legend(fontsize=8);ax.grid(alpha=.15)
        order=heatmap_order(run)
        im=axes[1,col].imshow(run['liquid_W'][:,order].T/1000,aspect='auto',interpolation='nearest',extent=[t[0],t[-1],len(run['ids'])-.5,-.5],vmin=0,vmax=max(maximum,1e-9),cmap='inferno')
        axes[1,col].set_yticks(range(len(run['ids'])),np.asarray(run['ids'])[order],fontsize=8)
        axes[1,col].set(title=name+' — heat by tray',xlabel='Time · s')
    fig.colorbar(im,ax=axes[1,:],label='Applied liquid heat · kW/tray',shrink=.8)
    return fig


def fixed_active_bores(result):
    runs=[result['fixed'],result.get('active_candidate',result['active'])]
    upper=max(float(r['orifice_diameter_mm'].max()) for r in runs)
    fig,axes=plt.subplots(1,2,figsize=(12,7),constrained_layout=True)
    for ax,run,name in zip(axes,runs,['Fixed bore — held for the entire run','Active bore — actual actuator response']):
        data=np.where(run['connected']>0,run['orifice_diameter_mm'],np.nan)
        order=heatmap_order(run)
        im=ax.imshow(data[:,order].T,aspect='auto',interpolation='nearest',extent=[run['time_s'][0],run['time_s'][-1],len(run['ids'])-.5,-.5],vmin=0,vmax=max(upper,1e-9),cmap=plt.get_cmap('viridis').with_extremes(bad='#d0d5dd'))
        ax.set_yticks(range(len(run['ids'])),np.asarray(run['ids'])[order],fontsize=8);ax.set(title=name,xlabel='Time · s')
    fig.colorbar(im,ax=axes,label='Effective bore · mm',shrink=.8)
    return fig


def tray_audit(result,tray):
    fixed=result['fixed'];active=result.get('active_candidate',result['active'])
    fig,axes=plt.subplots(3,1,figsize=(10,8),sharex=True,constrained_layout=True)
    for run,color,style,label in [(fixed,'#667085','--','Fixed'),(active,'#008c95','-','Active trial')]:
        for ax,key,unit in zip(axes,['liquid_W','orifice_diameter_mm','chip_C'],['Applied heat · W','Bore · mm','Tray temperature · °C']):
            ax.step(run['time_s'],run[key][:,tray],where='pre',color=color,ls=style,label=label)
            ax.set_ylabel(unit);ax.grid(alpha=.15);ax.legend(fontsize=8)
    axes[2].axhline(result['settings']['chip_limit_C'],ls=':',color='#c34835',label='Screening ceiling')
    axes[2].legend(fontsize=8)
    axes[0].set_title(f"{fixed['ids'][tray]} — same heat, fixed versus moving bore")
    axes[-1].set_xlabel('Time · s')
    return fig

# Class summaries keep the main view readable without hiding a hot tray.
CLASS_COLORS = {'compute': '#008575', 'switch': '#7655a3'}

def class_series(run, key, reduction='sum', connected_only=False):
    values = np.asarray(run[key], dtype=float)
    output = {}
    for kind in CLASS_COLORS:
        mask = np.asarray(run['kinds']) == kind
        data = values[:, mask]
        live = run['connected'][:, mask] > 0
        if connected_only:
            data = np.where(live, data, np.nan)
        count = np.sum(np.isfinite(data), axis=1)
        if reduction == 'sum':
            y = np.nansum(data, axis=1)
        elif reduction == 'mean':
            y = np.divide(np.nansum(data, axis=1), count,
                          out=np.full(len(data), np.nan), where=count > 0)
        else:
            y = np.max(np.where(np.isfinite(data), data, -np.inf), axis=1)
            y[count == 0] = np.nan
        output[kind] = y
    return output

def _clean_axis(ax, title, unit):
    ax.set(title=title, xlabel='Time · s', ylabel=unit)
    ax.grid(alpha=.15);ax.spines[['top','right']].set_visible(False)
    ax.legend(fontsize=9)

def grouped_loads(result):
    run=result['fixed'];fig,axes=plt.subplots(1,2,figsize=(12,3.6),constrained_layout=True)
    for ax,key,title in zip(axes,['liquid_W','electrical_W'],['Applied heat entering coolant','Applied electrical load']):
        for kind,y in class_series(run,key).items():
            ax.step(run['time_s'],y/1000,where='pre',color=CLASS_COLORS[kind],label=kind.title(),lw=2)
        _clean_axis(ax,title,'Total for tray group · kW')
    return fig

def grouped_response(result, variable):
    fixed=result['fixed'];active=result.get('active_candidate',result['active'])
    specs={'temperature': [('chip_C','Hottest connected solid node','°C','max',True),('outlet_C','Hottest connected coolant outlet','°C','max',True)],
           'flow': [('flow_LPM','Delivered group flow','L/min','sum',False)],
           'bores': [('orifice_diameter_mm','Mean connected bore diameter','mm','mean',True)]}
    panels=specs[variable]
    fig,axes=plt.subplots(len(panels),2,figsize=(12,3.3*len(panels)),squeeze=False,constrained_layout=True)
    for row,(key,title,unit,reduce,live) in enumerate(panels):
        for col,(run,label) in enumerate([(fixed,'Fixed orifices'),(active,'Actual active trial')]):
            ax=axes[row,col]
            for kind,y in class_series(run,key,reduce,live).items():
                ax.plot(run['time_s'],y,color=CLASS_COLORS[kind],label=kind.title(),lw=2)
            if variable=='temperature':
                limit=result['settings']['chip_limit_C' if key=='chip_C' else 'outlet_limit_C']
                ax.axhline(limit,color='#bc3c42',ls=':',label=f'Limit {limit:g} °C')
            _clean_axis(ax,label+' — '+title,unit)
        limits=[ax.get_ylim() for ax in axes[row]]
        for ax in axes[row]:ax.set_ylim(min(x[0] for x in limits),max(x[1] for x in limits))
    return fig

def hydraulic_history(result):
    fig,axes=plt.subplots(2,2,figsize=(12,7),constrained_layout=True)
    specs=[('Total rack flow','L/min',lambda r:r['flow_LPM'].sum(axis=1)),
           ('Pump differential pressure','kPa',lambda r:r['head_Pa']/1000),
           ('Pump electricity','W',lambda r:r['pump_W']),
           ('Pump + valves + electronics','W',lambda r:r['pump_W']+r['valve_W'])]
    for ax,(title,unit,fn) in zip(axes.flat,specs):
        for run,color,style,label in [(result['fixed'],'#667085','--','Fixed'),(result.get('active_candidate',result['active']),'#008575','-','Actual active trial')]:
            ax.plot(run['time_s'],fn(run),color=color,ls=style,label=label,lw=2)
        _clean_axis(ax,title,unit)
    return fig

def design_sweep_figures(rows):
    """Failed thermal points remain visible; never connect through failed solves."""
    fig,axes=plt.subplots(1,3,figsize=(15,4),constrained_layout=True)
    for ax,kind,title,xlabel in zip(axes,['pressure','compute','switch'],
            ['Pump pressure setting','Compute bore sizing','Switch bore sizing'],
            ['Pressure setpoint · kPa','Mean compute bore · mm','Mean switch bore · mm']):
        for design,color,style in [('fixed','#667085','--'),('active','#008575','-')]:
            data=sorted([r for r in rows if r['sweep']==kind and r['design']==design],key=lambda r:r['x'])
            ax.plot([r['x'] for r in data],[r.get('J',np.nan) for r in data],ls=style,color=color,label='Fixed' if design=='fixed' else 'Actual active trial')
            for r in data:
                if 'J' in r:ax.scatter(r['x'],r['J'],color=color,marker='o' if r['thermal_pass'] else 'x',s=45)
        ax.set(title=title,xlabel=xlabel,ylabel='Pump power / IT load · W/kW');ax.grid(alpha=.15);ax.legend(fontsize=8)
    maps,axs=plt.subplots(1,2,figsize=(12,4.5),constrained_layout=True)
    data=[r for r in rows if r['sweep']=='map'];finite=[r['J'] for r in data if 'J' in r]
    for ax,design in zip(axs,['fixed','active']):
        ds=[r for r in data if r['design']==design];xs=sorted(set(r['compute_mm'] for r in ds));ys=sorted(set(r['switch_mm'] for r in ds))
        z=np.full((len(ys),len(xs)),np.nan)
        for r in ds:
            if 'J' in r:z[ys.index(r['switch_mm']),xs.index(r['compute_mm'])]=r['J']
        im=ax.imshow(z,origin='lower',aspect='auto',cmap='viridis',vmin=min(finite) if finite else 0,vmax=max(finite) if finite else 1)
        ax.set_xticks(range(len(xs)),[f'{x:.2f}' for x in xs]);ax.set_yticks(range(len(ys)),[f'{y:.2f}' for y in ys])
        for r in ds:
            label=f"{r['J']:.2f}"+(' ×' if not r['thermal_pass'] else '') if 'J' in r else 'failed'
            ax.text(xs.index(r['compute_mm']),ys.index(r['switch_mm']),label,ha='center',va='center',color='white',bbox=dict(facecolor='black',alpha=.35,edgecolor='none'),fontsize=10)
        ax.set(title='Fixed orifices' if design=='fixed' else 'Actual active trial',xlabel='Mean compute baseline bore · mm',ylabel='Mean switch baseline bore · mm')
    maps.colorbar(im,ax=axs,label='Pump power / IT load · W/kW')
    flowfig,ax=plt.subplots(figsize=(8,4),constrained_layout=True)
    for design,color,style in [('fixed','#667085','--'),('active','#008575','-')]:
        ds=sorted([r for r in rows if r['sweep']=='pressure' and r['design']==design and 'J' in r],key=lambda r:r['x'])
        ax.plot([r['average_flow_LPM'] for r in ds],[r['J'] for r in ds],color=color,ls=style,label='Fixed' if design=='fixed' else 'Actual active trial')
        for r in ds:ax.scatter(r['average_flow_LPM'],r['J'],color=color,marker='o' if r['thermal_pass'] else 'x')
    ax.set(title='Flow and pumping response to pressure settings',xlabel='Resulting average rack flow · L/min',ylabel='Pump power / IT load · W/kW');ax.legend();ax.grid(alpha=.15)
    return fig,flowfig,maps


def fixed_design_comparison(result):
    designs=dict(result['fixed_designs'])
    designs['Active trial']=result['active_candidate']
    labels=[name.replace(' / ','\n') for name in designs]
    colors=['#667085']+['#4267b2']*(len(designs)-2)+['#008575']
    fig,axes=plt.subplots(1,2,figsize=(12,4),constrained_layout=True)
    for label,color,run in zip(labels,colors,designs.values()):
        axes[0].plot(run['time_s'],run['pump_W'],label=label,color=color,lw=1.8)
    _clean_axis(axes[0],'Pump electricity over time','W')
    pump=np.array([r['summary']['average_pump_W'] for r in designs.values()])
    extra=np.array([r['summary']['average_aux_W']-r['summary']['average_pump_W'] for r in designs.values()])
    axes[1].barh(labels,pump,color=colors)
    axes[1].barh(labels,extra,left=pump,color='#d6b56b',label='Valves + electronics')
    axes[1].set(title='Average electricity — lower is better',xlabel='W');axes[1].legend(fontsize=9)
    axes[1].spines[['top','right']].set_visible(False)
    return fig


def normalized_pump_history(result):
    """Instantaneous electrical pump W per kW of total IT electrical demand."""
    designs={**result['fixed_designs'], 'Active trial':result['active_candidate']}
    colors=['#667085']+['#4267b2']*(len(designs)-2)+['#008575']
    fig,ax=plt.subplots(figsize=(12,4),constrained_layout=True)
    for (name,run),color in zip(designs.items(),colors):
        it_kw=np.asarray(run['electrical_W']).sum(axis=1)/1000.
        normalized=np.divide(run['pump_W'],it_kw,out=np.full(it_kw.shape,np.nan),where=it_kw>0)
        ax.plot(run['time_s'],normalized,label=name,color=color,lw=1.8,
                ls='-' if name=='Active trial' else '--')
    _clean_axis(ax,'Pump power per IT load over time','W/kW IT')
    ax.legend(fontsize=9)
    return fig
