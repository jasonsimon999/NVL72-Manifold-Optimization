"""Streamlit interface isolated from the fixed-orifice dashboard."""
from copy import deepcopy
import json
import hashlib
import numpy as np
import pandas as pd
import yaml
import streamlit as st
import matplotlib.pyplot as plt
from ..config import load_config,portable_config,merge
from ..solver import solve
from .baseline import optimized_reference as build_reference
from ..reporting import native
from ..dashboard_support import model_fingerprint
from .settings import DEFAULTS,COSTS,SCENARIOS,FAILURES,settings
from .simulation import run_comparison
from .sources import registry,REFERENCES
from . import studies,plotting
from .export import dumps

@st.cache_data(show_spinner=False)
def optimized_reference(root,revision):
    return build_reference(root)

@st.cache_data(show_spinner=False,max_entries=12)
def calculate(c,s,revision):return run_comparison(c,s)

def show_figure(fig):
    st.pyplot(fig,width='stretch');plt.close(fig)

def render(root):
    st.markdown('<style>.block-container{max-width:1450px;padding-top:2rem;}[data-testid="stMetric"]{background:var(--secondary-background-color);padding:14px;border-radius:12px;}</style>',unsafe_allow_html=True)
    st.title('Dynamic flow control')
    if st.button('🎛️ Return to Fixed-Orifice Manifold', help='Return to the passive fixed-orifice page in this same Streamlit tab.'):
        st.session_state['show_dynamic_flow'] = False
        st.rerun()
    st.caption('Test changing heat loads and tray removal. See whether adjustable orifices help.')
    st.caption('1. Choose a workload → 2. Run comparison → 3. Read the result below.')
    st.caption('Engineering estimates. Tray temperatures and valve behavior need hardware validation.')
    st.caption('Default rack: C01 at the top, C18 at the bottom; supply inlet and return outlet at the bottom. Heatmaps list C18 at the top and C01 at the bottom (physical bottom-to-top); the rack diagram uses physical elevations. Imported fixed-page designs retain their supplied geometry.')
    revision=model_fingerprint(root)
    options=['Fixed reference — approximately 1.789 mm switch orifices']
    if 'dynamic_baseline_config' in st.session_state:options.append('Current fixed-page design — unchanged')
    with st.sidebar:
        st.markdown('## Dynamic controls')
        st.caption('Choose a workload and run. Defaults are ready to use.')
        selection=st.selectbox('Passive reference design',options,key='dynamic_reference',help='Default: approximately 1.789 mm fixed switch orifices and no added compute orifices, at a 120 L/min reference design flow. Physical bores stay fixed for all events. Select Current to use an explicitly modified fixed-page design.')
        scenario=st.selectbox('Workload / service event',['rack_step','localized','steady','remove_several','reinstall'],key='dynamic_scenario',format_func=lambda x:{'steady':'Sustained load — no spike','rack_step':'Heat spike — all compute trays to full load','localized':'Heat spike — selected compute group','remove_several':'Service — remove three compute trays','reinstall':'Service — remove and reconnect one tray'}[x],help='Identical heat and service schedules for both designs. Full load means the configured reference power, not a verified worst-case chip specification.')
        duration=st.number_input('Simulation duration · s',60.,3600.,300.,60.,key='dynamic_duration',help='Longer runs expose actuator travel and recovery behavior.')
        with st.expander('Control strategy & pump — advanced'):
            controller=st.selectbox('Active control strategy',['optimized','combined','feedforward','reactive'],index=0,key='dynamic_controller',format_func=lambda x:{'optimized':'Network-balanced diameter control','combined':'Power + temperature feedback','feedforward':'Power target + flow tracking','reactive':'Temperature PI'}[x],help='Evaluate every full-open path at target flows, then add the resistance needed to balance all paths. Real actuator response and pump limits remain. Fixed hardware is retained if no qualifying improvement is found.')
            pump=st.selectbox('Pump control — same for both designs',['demand','constant_speed','constant_dp'],key='dynamic_pump',format_func=lambda x:{'demand':'Demand-following variable speed','constant_speed':'Constant speed','constant_dp':'Constant differential pressure'}[x],help='Both designs use the same pump policy. This is a coupled network solve, not an assumed pump-power ratio.')
        with st.expander('Energy prices & hardware costs'):
            price=st.number_input('Electricity · $/kWh',0.,5.,.12,.01,key='dynamic_price')
            cost_case=st.selectbox('Hardware cost case',['low','nominal','high'],index=1,key='dynamic_cost_case')
        run_requested=False
        if st.button('← Fixed-orifice manifold',key='dynamic_sidebar_back',use_container_width=True):
            st.session_state['show_dynamic_flow']=False;st.rerun()
        st.divider()
        st.caption('Fixed hardware is retained when no qualifying improvement is found.')
    try:
        c=deepcopy(st.session_state['dynamic_baseline_config']) if selection.startswith('Current') else optimized_reference(root,revision)
    except (ValueError,RuntimeError) as exc:st.error(str(exc));return
    with st.expander('How the comparison works'):
        st.caption('Workload pulses vary compute utilization; switch heat remains at its configured reference except during service. All spike times and service ramps are synthetic test inputs. Use a timestep smaller than the shortest event.')
    with st.sidebar.expander('Baseline, coolant and CDU details'):
        st.write(f"{c['name']} · {c['coolant']['type']} · {c['rack']['supply_C']} °C supply · {c['rack']['flow_LPM']} L/min design flow")
        st.caption('Export a fixed-orifice YAML from the original page to compare a saved design. This page freezes its bores for the full transient.')
        st.caption('The default reference uses approximately 1.789 mm switch orifices. Bore dimensions stay fixed; their pressure drop changes with flow.')
        upload=st.file_uploader('Import fixed design YAML',type=['yaml','yml'])
        if upload:
            try:
                incoming=yaml.safe_load(upload.getvalue());c=merge(c,incoming)
                c['coolant']['property_file']=str(root/'data/coolant_properties.csv')
            except (ValueError,TypeError,yaml.YAMLError) as exc:st.error(f'Invalid design: {exc}');return
        st.json(portable_config(c),expanded=False)
    with st.sidebar.expander('Service trays — optional'):
        service_trays=st.multiselect('Trays to service',range(len(c['rack']['layout'])),format_func=lambda i:c['rack']['layout'][i],key='service_trays',help='Choose trays, then edit individual timing below.')
    with st.sidebar, st.form('dynamic_configuration'):
        submitted=st.form_submit_button('Run fixed vs active comparison',type='primary',use_container_width=True)
        s=dict(deepcopy(DEFAULTS),scenario=scenario,controller=controller,pump_mode=pump,duration_s=duration,electricity_per_kWh=price,cost_case=cost_case)
        with st.expander('Fixed-design comparison sizes',expanded=True):
            st.caption('Edit both fixed comparisons, then run. Defaults are 2 mm and 3 mm switch bores, with no compute orifices. 0 mm means no added orifice; other component losses remain.')
            comparisons=[]
            for index,default in enumerate((2.,3.),1):
                st.markdown(f'**Fixed comparison {index}**')
                switch=st.number_input(f'Switch bore {index} · mm (0 = none)',min_value=0.,value=default,step=.01,format='%.2f',key=f'comparison_switch_{index}')
                comp=st.number_input(f'Compute bore {index} · mm (0 = none)',min_value=0.,value=0.,step=.01,format='%.2f',key=f'comparison_compute_{index}')
                comparisons.append([comp,switch])
            s['comparison_bores_mm']=comparisons
        with st.expander('Heat spike / service timing',expanded=True):
            s['event_s']=st.number_input('Event starts · s',min_value=0.,value=min(100.,duration/3),key='dynamic_event_s')
            s['spike_s']=st.number_input('Heat spike lasts · s',min_value=1.,value=40.,key='dynamic_spike_s')
            s['reconnect_s']=st.number_input('Preset tray returns · s',min_value=0.,value=min(200.,duration*2/3),key='dynamic_reconnect_s')
            st.caption('Default engineering test: 70% → 100% compute load, with a 40 s pulse. This is a higher-utilization sensitivity case, not a measured workload. Switch heat stays at reference. Set low_load / high_load below, or choose Sustained load to remove the pulse.')
        with st.expander('Advanced simulation settings'):
            st.caption('All settings are available here. Fractions run from 0 to 1. Use smaller timesteps to check transient accuracy. The motorized actuator default takes 90 s for a full stroke; faster valves must be justified separately.')
            groups={
                'Workload & maintenance':['low_load','high_load','localized_count','seed','reconnect_ramp_s'],
                'Thermal assumptions':['compute_power_scale','switch_power_scale','compute_liquid_fraction','switch_liquid_fraction','compute_C_J_K','switch_C_J_K','compute_R_K_W','switch_R_K_W','coolant_C_J_K','chip_limit_C','outlet_limit_C','target_rise_K','minimum_flow_fraction','supply_offset_K'],
                'Valves & controls':['valve_min_area_fraction','valve_max_bore_fraction','valve_Cd','valve_body_K','valve_tau_s','valve_stroke_s','valve_deadband','valve_running_W','valve_holding_W','electronics_W','fail_position','controlled_branches','temperature_target_C','kp_per_K','ki_per_K_s','flow_gain','control_s','sensor_s','sensor_noise_K','sensor_bias_K'],
                'Hydraulics & numerical settings':['coldplate_scale','qd_scale','header_scale','design_flow_scale','pump_tau_s','pump_min_speed','pump_max_speed','pump_efficiency','dt_s'],
                'Optimization objective':['optimization_temperature_weight','optimization_flow_weight','optimization_worst_flow_weight','optimization_pump_weight','optimization_pressure_weight','optimization_actuation_weight','optimization_fallback_tolerance'],
            }
            tabs=[st.expander(label) for label in groups]
            metadata={r['parameter']:r for r in registry(s)}
            for tab,keys in zip(tabs,groups.values()):
                with tab:
                    cs=st.columns(1)
                    for i,key in enumerate(keys):
                        row=metadata.get(key,{'notes':'Weight used by the active-vs-fixed selection score. Set to zero to remove this term.','range':'0 or greater'})
                        s[key]=cs[0].number_input(key.replace('_',' '),value=float(s[key]),format='%.4f',help=row['notes']+' Suggested range: '+row['range'],key='dynamic_'+key)
            s['pump_enabled']=st.checkbox('Pump enabled',True)
        with st.expander('Individual tray servicing'):
            st.caption('Overlay servicing on any workload. A disconnected tray has zero heat input and flow. Reconnection ramps both power and QD opening; this is an assumed service procedure, not a validated hot-swap protocol.')
            selected=service_trays
            for i in selected:
                st.markdown('**'+c['rack']['layout'][i]+'**')
                start=st.number_input('Disconnect · s',min_value=0.,value=min(100.,duration/3),key=f'service_start_{i}')
                reconnect=st.checkbox('Reconnect during run',value=True,key=f'service_return_{i}')
                end=st.number_input('Reconnect · s',min_value=0.,value=min(200.,duration*2/3),key=f'service_end_{i}') if reconnect else None
                ramp=st.number_input('Reconnect ramp · s',min_value=.1,value=20.,key=f'service_ramp_{i}')
                s['service_events'].append(dict(tray=i,disconnect_s=start,reconnect_s=end,ramp_s=ramp))
            st.caption('Timing is resolved on the simulation timestep. Events between samples take effect at the next sample. Preset removal scenarios also remain active.')
        with st.expander('Fault testing — advanced'):
            # Radio/number inputs keep the compact sidebar selectbox order
            # stable for Streamlit Cloud and make the fault controls easier to
            # scan than two additional drop-downs.
            s['failure']=st.radio('Failure',FAILURES,horizontal=True)
            s['failure_tray']=st.number_input('Affected tray index',0,len(c['rack']['layout'])-1,0,1,help='Zero-based tray index; the rack map and exported IDs show the corresponding tray name.')
            s['sensor_failure_bias_K']=st.number_input('Fault sensor bias magnitude · K',0.,40.,8.)
            st.caption('Faults begin at event time. Communications fallback assumes actuator power remains. A mechanical stuck valve ignores fallback commands.')
        with st.expander('Detailed cost assumptions'):
            s['operating_hours']=st.number_input('Annual operating hours represented by this workload',0.,8760.,8760.)
            s['payback_horizon_years']=st.number_input('Break-even horizon · years',1.,30.,5.)
            st.caption('Annualization assumes this short scenario repeats for these hours. Cost ranges are budgets, not quotes. Flow sensors are included because feed-forward control tracks measured branch flow.')
            edited=st.data_editor(pd.DataFrame(COSTS).rename_axis('item').reset_index(),hide_index=True,disabled=['item'],key='dynamic_cost_table')
            s['costs']=dict(zip(edited['item'],edited[cost_case]))
    submitted = submitted or run_requested
    try:s=settings(**s)
    except ValueError as exc:st.error(str(exc));return
    signature=hashlib.sha256((json.dumps(native(c),sort_keys=True)+json.dumps(s,sort_keys=True)+revision).encode()).hexdigest()
    # Require an explicit run so changing a sidebar control never launches a
    # long solve implicitly and never mixes stale outputs with new inputs.
    if submitted:
        try:
            with st.spinner('Solving the coupled network at every timestep…'):r=calculate(c,s,revision)
            st.session_state['dynamic_result']=(signature,r)
        except (ValueError,RuntimeError,KeyError,TypeError) as exc:
            st.error(f'Run could not be evaluated: {exc}')
            return
    if 'dynamic_result' not in st.session_state:
        st.info('Choose the workload and control strategy in the sidebar, then select **Run comparison** to generate outputs.')
        return
    old,r=st.session_state['dynamic_result']
    if old!=signature:st.warning('Inputs changed. Run the comparison to update results. Results below are hidden to prevent mixing old outputs with new settings.');return
    f,a=r['fixed']['summary'],r['active']['summary'];b=r['benefit'];e=r['economics']
    opt=r.get('optimization',{})
    if opt.get('fallback_to_fixed'):
        st.info(opt['reason'])
    else:
        st.info(opt.get('reason','Active trial shown.'))
    if opt.get('worsened_metrics'):
        st.caption('Adaptive trial worsens: '+', '.join(k.replace('_',' ') for k in opt['worsened_metrics'])+'. See the trial comparison below.')
    if a['thermal_pass'] and f['thermal_pass']:st.success('Both simulations remain within the entered thermal screening limits.')
    else:st.error('At least one design exceeds a thermal screening limit. Energy savings alone do not make it an acceptable design.')
    with st.expander('Facility, flow and velocity screens'):
        st.dataframe(pd.DataFrame(r['facility_screen']).astype(str),width='stretch')
        st.caption('A maintained inlet temperature requires the facility/CDU to reject actual heat; a failed rating screen invalidates that boundary assumption.')
    st.subheader('Pump power over time · W/kW IT load')
    show_figure(plotting.normalized_pump_history(r))
    st.caption('Instantaneous pump power divided by instantaneous total IT electrical load. Units: W/kW IT. Valve/control power is excluded; zero-load intervals are left blank. A step in this ratio can reflect a change in IT load as well as pump power.')
    left,right=st.columns([1,1.8])
    with left:
        st.subheader('The shared network')
        st.caption('This map shows the hydraulic state at one time. Branch color identifies tray type; circle color shows actuator opening; arrows show flow direction.')
        instant=st.slider('Inspect time · s',0.,float(r['active']['time_s'][-1]),0.,float(s['dt_s']))
        index=int(round(instant/s['dt_s']));show_figure(plotting.system_snapshot(r,index))
        st.caption('Teal = compute · purple = switch · gray = disconnected. Green circles show actuator opening. Every branch shares both headers and the pump.')
    with right:
        st.subheader('Fixed baseline → selected design')
        st.caption('Positive difference means the selected result is larger. Lower temperature, pump power, pressure, and flow error are generally better; higher thermal margin is better.')
        metrics=[('Peak solid temp · °C','peak_chip_C'),('Average rack flow · L/min','average_flow_LPM'),('Pump electricity · W','average_pump_W'),('Pump energy · kWh/run','pump_energy_kWh'),('Thermal margin · K','thermal_margin_K'),('Flow mismatch RMS · %','rms_flow_error')]
        rows=[dict(Measure=label,Fixed=f[key],Active=a[key],Difference=a[key]-f[key]) for label,key in metrics]
        for row in rows:
            if row['Measure']=='Flow mismatch RMS · %':
                for key in ('Fixed','Active','Difference'):row[key]*=100
        rows.extend([dict(Measure='Hardware CAPEX · $',Fixed=e['fixed_capex'],Active=e['active_capex'],Difference=e['incremental_capex']),dict(Measure='Annual operating cost · $',Fixed=e['annual_fixed_cost'],Active=e['annual_active_cost'],Difference=-e['annual_savings'])])
        st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch',column_config={**{key:st.column_config.NumberColumn(format='%.3f') for key in ('Fixed','Difference')},'Active':st.column_config.NumberColumn('Selected',format='%.3f')})
        cards=st.columns(2)
        cards[0].metric('Selected design: pump reduction',f"{b['pump_reduction_percent']:.1f}%" if b['pump_reduction_percent'] is not None else 'N/A')
        cards[1].metric('Net savings / rack IT power',f"{b['savings_percent_IT']:.3f}%" if b['savings_percent_IT'] is not None else 'N/A')
        st.caption('Net savings subtract valve and electronics electricity. Flow mismatch penalizes both excess and insufficient flow: a large RMS does not by itself mean overheating. Check temperature limits and signed flow differences too.')
        st.caption(f"Comparison score: fixed {opt.get('fixed_score',float('nan')):.3f} · active trial {opt.get('active_trial_score',float('nan')):.3f}. The score is a transparent weighted screen, not a global optimum.")
        st.write(conclusion(r))
        with st.expander('What each output means'):
            st.dataframe(pd.DataFrame([
                {'Output':'Peak solid temperature','Meaning':'Highest representative tray thermal-node temperature; must stay below the entered chip limit.','Prefer':'Lower'},
                {'Output':'Average rack flow','Meaning':'Time-average sum of connected branch flow through the rack.','Prefer':'Enough to meet thermal targets'},
                {'Output':'Pump electricity / energy','Meaning':'Hydraulic pump work divided by efficiency, averaged or integrated over the run.','Prefer':'Lower'},
                {'Output':'Thermal margin','Meaning':'Chip limit minus peak representative temperature.','Prefer':'Positive / larger'},
                {'Output':'Flow mismatch RMS','Meaning':'RMS relative error between actual branch flow and power-derived target; disconnected trays are excluded.','Prefer':'Lower'},
                {'Output':'Peak head / branch Δp','Meaning':'Pressure the pump or each branch must overcome at the network operating point.','Prefer':'Within component limits'},
                {'Output':'Effective orifice diameter','Meaning':'Diameter implied by the variable-area surrogate at the selected time; it is not a measured valve bore.','Prefer':'Meets flow with margin'},
                {'Output':'Optimization score','Meaning':'Weighted, dimensionless comparison used to decide whether active control is accepted.','Prefer':'Lower'},
            ]),hide_index=True,width='stretch')
    raw=r['active_candidate']['summary'];base=r['fixed']['summary']
    st.subheader('Active versus three fixed designs')
    st.caption('One actual active trial is compared with current fixed hardware and your two adjustable fixed comparisons. Bore dimensions are shown in the table; QDs and cold-plate losses remain. All use the same workload, pump policy, pressure/speed reference, limits and fluid properties. Each fixed design starts at its own equilibrium. Active starts from the current fixed baseline.')
    comparison_rows=[]
    for name,run in {**r['fixed_designs'],'Active trial':r['active_candidate']}.items():
        summary=run['summary'];is_active=name=='Active trial'
        comparison_rows.append({'Design':name,'Pump · W':summary['average_pump_W'],
            'Pump + controls · W':summary['average_aux_W'],
            'Flow · L/min':summary['average_flow_LPM'],
            'Peak solid · °C':summary['peak_chip_C'],'Peak outlet · °C':summary['peak_outlet_C'],
            'Thermal screen':'Pass' if summary['thermal_pass'] else 'FAIL',
            'Active pump saving · %':None if is_active else 100*(summary['average_pump_W']-raw['average_pump_W'])/summary['average_pump_W'] if summary['average_pump_W']>0 else None,
            'Active net saving · W':None if is_active else summary['average_aux_W']-raw['average_aux_W']})
    comparison_frame=pd.DataFrame(comparison_rows)
    st.dataframe(comparison_frame,hide_index=True,width='stretch',column_config={key:st.column_config.NumberColumn(format='%.2f') for key in comparison_frame.columns if key not in ('Design','Thermal screen')})
    st.caption('Savings are relative to each fixed row: positive favors active; negative favors fixed. Compare thermal screens before interpreting savings. These results do not apply the automatic fallback filter or separately retune each pump.')
    show_figure(plotting.fixed_design_comparison(r))
    st.download_button('Download design comparison · CSV',comparison_frame.to_csv(index=False),'fixed_active_design_comparison.csv','text/csv')
    st.subheader('Put the savings in context')
    t=r['fixed']['time_s'];heat=r['fixed']['liquid_W'].sum(axis=1)
    mean_heat=float(np.sum(heat[1:])*s['dt_s']/t[-1])/1000
    st.caption(f'Average applied liquid heat: {mean_heat:.1f} kW; peak: {heat.max()/1000:.1f} kW. Savings apply to this event history, not automatically to annual operation. Fixed hardware also uses the selected pump policy; fixed orifices do not imply fixed pump speed.')
    st.caption('The default approximately 1.789 mm switch bore is a specified reference, not a proven optimal fixed design for this workload. For a fair claim, commission fixed bores and pump controls against representative operating conditions, then freeze them for independent tests. Use Advanced studies → Fairness check to compare sustained 30%, 70%, and 100% loads plus short and long pulses.')

    st.subheader('Did active cooling help?')
    raw_saving_pct=100*(base['average_pump_W']-raw['average_pump_W'])/base['average_pump_W'] if base['average_pump_W']>0 else 0.
    st.metric('Actual active trial: pump reduction',f'{raw_saving_pct:.1f}%')
    st.caption('This is the simulated active hardware before the recommendation filter. A positive saving does not imply every performance metric improved; the selected design may still be fixed.')

    peak_gain=base['peak_chip_C']-raw['peak_chip_C'];mean_gain=base['mean_chip_C']-raw['mean_chip_C']
    st.write(f"Raw active trial: peak tray temperature is {peak_gain:+.2f} °C cooler; mean tray temperature is {mean_gain:+.2f} °C cooler. Positive values are reductions; negative values mean hotter.")
    net_gain=base['average_aux_W']-raw['average_aux_W']
    st.write(f"Actual active hardware saves {net_gain:+.1f} W including pump, valves and controls. Thermal screen: {'pass' if raw['thermal_pass'] else 'FAIL'}. A warmer average can accompany energy savings; it is not an improvement in every temperature.")
    st.caption(f"Time above the solid limit: fixed {base['time_above_limit_s']:.0f} s; active {raw['time_above_limit_s']:.0f} s. Mean temperature covers connected trays and sampled times; it is not a chip-throughput prediction.")
    if raw.get('thermal_target_unreachable'):
        st.warning('Some loads cannot meet the controller setpoint at any finite flow under the entered thermal resistance and inlet temperature. Change those assumptions or reduce heat; a larger bore alone cannot meet that target.')
    with st.expander('Fixed vs actual active vs held valves',expanded=True):
        st.subheader('What the active hardware actually did')
        trial=r.get('active_candidate',r['active']);held=r.get('held_active')
        comparison={'Fixed':r['fixed'],'Adaptive trial':trial,'Selected design':r['active']}
        if held is not None:comparison['Held valves']=held
        labels={'peak_chip_C':'Peak tray temperature · °C','peak_outlet_C':'Peak coolant outlet · °C','average_aux_W':'Pump + controls · W','peak_head_kPa':'Peak pump pressure · kPa','rms_flow_error':'Flow mismatch RMS · fraction','max_abs_flow_error':'Worst flow mismatch · fraction','time_above_limit_s':'Time over solid limit · s'}
        st.dataframe(pd.DataFrame([dict(Output=label,**{name:run['summary'][key] for name,run in comparison.items()}) for key,label in labels.items()]),hide_index=True,width='stretch',column_config={name:st.column_config.NumberColumn(format='%.3f') for name in comparison})
        st.caption('Held valves stay at their initial resistance-matching positions, within actuator bounds. Adaptive trial and held valves include active hardware losses and electricity. Selected design is an offline recommendation for this simulated workload; choosing fixed hardware is not an automatic physical bypass or a guarantee for future workloads.')
    st.subheader('What happened during the run?')
    st.caption('Compute = teal · switch = purple. Heat and flow are group totals; temperatures show the hottest connected tray. Active plots show the actual trial, even when the recommendation falls back to fixed.')
    heat_tab, thermal_tab, hydraulic_tab, bore_tab, sweep_tab = st.tabs(['Applied heat', 'Temperatures', 'Flow & pump power', 'Orifice sizes', 'Design-variable sweeps'])
    with heat_tab:
        st.caption('Two lines show the exact compute and switch loads supplied to both simulations. Disconnected trays contribute zero. These are totals for each tray group, not heat per tray.')
        show_figure(plotting.grouped_loads(r))
    with thermal_tab:
        st.caption('The hottest connected tray in each group is shown so averages cannot hide overheating. Red dotted lines are screening limits; solid-node temperature is not a validated GPU junction temperature.')
        show_figure(plotting.grouped_response(r,'temperature'))
    with hydraulic_tab:
        st.caption('Group flow is summed across all trays, including zero flow during service. Compare pressure and flow with power to understand the saving: pump power = pressure × flow / efficiency.')
        show_figure(plotting.grouped_response(r,'flow'))
        show_figure(plotting.hydraulic_history(r))
    with bore_tab:
        if s['controller']=='optimized':st.warning('Network-balanced control sizes valves at requested target flows without first checking pump feasibility. During pump-limited events, it can over-restrict switch branches. Review actual flow, temperature and pump speed; a thermal pass is not proof of optimal control.')
        st.caption('Each line is the mean effective bore of connected trays in that group. Individual openings can differ. A jump during service may reflect a change in which trays are connected, not valve motion. Unrestricted branches use pipe ID.')
        show_figure(plotting.grouped_response(r,'bores'))
    with sweep_tab:
        st.caption('Run a separate design study to see cause and effect. Grouped bore sweeps scale every compute or switch baseline bore together; other inputs and the event schedule stay fixed. Active valves can subsequently move, so the bore axis describes starting hardware, not a held active opening.')
        st.caption('The pressure sweep explicitly uses constant differential pressure for both designs. Flow is a resulting output, not an independently imposed input. Pressure targets may be unattainable at pump-speed limits; achieved mean pressure is included in the CSV. Bore sweeps keep your chosen pump policy. Each candidate starts at its own initial equilibrium; fluid properties remain frozen at the reference values.')
        if st.button('Run design-variable sweeps',key='dynamic_grouped_sweeps'):
            progress=st.progress(0.)
            try:
                with st.spinner('Running 24 matched designs over the same workload…'):
                    sweep_rows=studies.grouped_design_study(c,s,progress.progress)
                st.session_state['dynamic_grouped_sweep_result']=(signature,sweep_rows)
            except (ValueError,RuntimeError) as exc:st.error(f'Design study failed: {exc}')
            finally:progress.empty()
        saved=st.session_state.get('dynamic_grouped_sweep_result')
        if saved and saved[0]==signature:
            sweep_rows=saved[1]
            st.caption('Lower W/kW is better. Circles pass both thermal limits; crosses fail. Lines are sampled trends, not a proven optimum. Failed solves remain missing. Active results include no fallback to fixed.')
            for figure in plotting.design_sweep_figures(sweep_rows):show_figure(figure)
            st.caption('Map: change compute and switch baseline bores together. Colors share the same scale; × marks a thermal failure. This is a grouped sensitivity study, not an independent optimization of all 27 openings.')
            frame=pd.DataFrame(sweep_rows)
            st.download_button('Download design sweep results · CSV',frame.to_csv(index=False),'dynamic_design_sweeps.csv','text/csv')
            with st.expander('Sweep values, temperatures & numerical checks'):st.dataframe(frame,hide_index=True,width='stretch')
        else:st.info('Select Run design-variable sweeps to calculate the sensitivity curves and combined design map.')
    with st.expander('Individual tray diagnostics — optional'):
        st.caption('Use this only when a group summary needs further investigation.')
        tray_detail=st.selectbox('Inspect tray',plotting.top_to_bottom(r['fixed']).tolist(),key='dynamic_detail_tray',format_func=lambda i:r['fixed']['ids'][i])
        show_figure(plotting.tray_audit(r,tray_detail))
    timeline,energy,reliability,explore,equations=st.tabs(['Flow & temperature','Costs','Checks','Advanced studies','Equations & help'])
    with timeline:
        show_trial=st.toggle('Show raw adaptive trial (including rejected designs)',value=True)
        view=dict(r,active=trial) if show_trial else r
        st.caption('Teal traces show '+('the raw adaptive trial.' if show_trial else 'the selected design, which may be fixed.'))
        tray=st.selectbox('Tray to inspect',plotting.top_to_bottom(r['fixed']).tolist(),key='dynamic_tray',format_func=lambda i:r['fixed']['ids'][i])
        st.caption('Gray dashed = passive fixed hardware · teal solid = active hardware. Electrical power traces overlap because the workload is identical. Valve position is the actual lagged, rate-limited opening, not the command. Effective orifice diameter is calculated from this opening.')
        st.caption('Use the grouped charts above for the main comparison; detailed traces below are optional.')
        with st.expander('Detailed time traces',expanded=False):
            show_figure(plotting.time_series(view,tray))
        with st.expander('All tray values & heat maps'):
            variable=st.selectbox('Rack heat map',['chip_C','flow_LPM','flow_error','electrical_W','opening'],key='dynamic_heatmap',format_func=lambda x:{'chip_C':'Representative temperature · °C','flow_LPM':'Flow · L/min','flow_error':'Thermal-target error · %','electrical_W':'Electrical demand · W','opening':'Actuator position · fraction'}[x])
            show_figure(plotting.heatmap(view,variable))
            st.dataframe(pd.DataFrame(view['active']['per_tray']).sort_values('elevation_m',ascending=False),hide_index=True,width='stretch')
            if 'orifice_diameter_mm' in r['active']:
                candidate=r.get('active_candidate',r['active'])
                bore_frame=pd.DataFrame({'Tray':r['active']['ids'],'Fixed bore · mm':r['fixed']['orifice_diameter_mm'][-1],
                                         'Trial active bore · mm':candidate['orifice_diameter_mm'][-1],
                                         'Selected design bore · mm':r['active']['orifice_diameter_mm'][-1]})
                st.dataframe(bore_frame.iloc[plotting.top_to_bottom(r['active'])],hide_index=True,width='stretch')
            st.caption('Bore table shows the final timestep. Peak solid temperature is the representative thermal-node ceiling check. Flow mismatch compares actual branch mass flow with the power-derived target. Effective bore is the diameter implied by the variable area surrogate. “Trial active” is retained for audit; “selected design” is the accepted design after the fallback rule.')
    with energy:
        st.subheader('Does the pump saving survive the added hardware?')
        with st.expander('All cost calculations'):
            st.dataframe(pd.DataFrame([{'Output':key.replace('_',' ').capitalize(),'Value':str(value),'Meaning':output_help(key)} for key,value in e.items() if key!='cost_inputs']),hide_index=True,width='stretch')
        st.write(f"Net auxiliary energy saved: **{e['annual_kWh_saved']:.1f} kWh/year**. Annual savings after maintenance: **${e['annual_savings']:,.0f}**. Simple payback: **{format_payback(e['payback_years'])}**.")
        with st.expander('Payback & cost scenarios'):
            st.subheader('When does active flow control become worthwhile?')
            st.write(f"At the chosen {s['payback_horizon_years']:g}-year horizon, the affordable incremental installed cost is **${e['affordable_incremental_capex']:,.0f} total**, or **${e['affordable_installed_increment_per_branch']:,.0f} per controlled branch**.")
            st.write(f"Break-even electricity price: **${e['break_even_price']:.2f}/kWh**." if e['break_even_price'] is not None else 'No positive electricity price produces energy-only payback here because net auxiliary energy is not reduced.')
            cases=[]
            from .economics import compare
            for case in COSTS:
                case_s=dict(s,cost_case=case);case_s.pop('costs',None)
                cases.append(dict(case=case,**{k:v for k,v in compare(f,a,case_s,(0 if opt.get('fallback_to_fixed') else min(27,int(s['controlled_branches'])))).items() if k!='cost_inputs'}))
            st.dataframe(pd.DataFrame(cases),hide_index=True,width='stretch')
            st.caption('Undiscounted cash flow; excludes cooling-plant energy, IT throughput value, financing, downtime and speculative reliability probabilities. Thermal failures invalidate an energy-only recommendation.')
    with reliability:
        st.write(f"The active hardware trial uses {min(27,int(s['controlled_branches']))} controlled valves plus sensors and electronics. A selected fixed design uses no active components. Faults are shown as simulated; selection does not erase their consequences.")
        with st.expander('All reliability & numerical checks'):
            st.dataframe(pd.DataFrame({'Fixed':{k:str(v) for k,v in f.items()},'Selected':{k:str(v) for k,v in a.items()},'Meaning':{key:output_help(key) for key in f}}).rename_axis('Output').reset_index(),hide_index=True,width='stretch')
            st.caption('Actuations count command changes above deadband; equivalent full cycles = accumulated normalized travel / 2. Saturation is time with any valve near an end stop. Recovery means all thermal limits remain satisfied thereafter, not return to the original hydraulic state.')
            st.caption('Dripless-QD closure sets disconnected flow exactly to zero and disables its heat input. Detached stored temperatures are tracked but excluded from operating thermal screens. Reinstallation ramps connection area and tray power; its warm trapped coolant is included again. Air purge, water hammer and residual spill volumes are not modeled.')
    with explore:
        st.caption('These studies run explicitly so normal controls remain responsive. They can take several minutes. Each study preserves the selected passive hardware; no controller is assumed superior.')
        choices={'Fairness check — sustained loads & pulses':studies.fairness_study,'Workload scenarios':studies.scenario_study,'Controllers × pump modes':studies.strategy_study,
                 'Failure / failsafe comparison':studies.failure_study,'Sensitivity tornado':studies.sensitivity_study,
                 'Break-even operating conditions':studies.break_even_study,'Sustained thermal capacity':studies.capacity_study}
        choice=st.selectbox('Study',list(choices))
        if st.button('Run selected study'):
            try:
                with st.spinner('Running study…'):rows=choices[choice](c,s)
                st.session_state['dynamic_study']=(signature,choice,rows)
            except (ValueError,RuntimeError) as exc:st.error(str(exc))
        saved=st.session_state.get('dynamic_study')
        if saved and saved[0]==signature:
            st.subheader(saved[1]);frame=pd.DataFrame(saved[2]);st.dataframe(frame,hide_index=True,width='stretch')
            if saved[1]=='Sensitivity tornado':show_figure(plotting.tornado(saved[2]))
            st.download_button('Download study CSV',frame.to_csv(index=False),'dynamic_study.csv','text/csv')
        st.caption('Capacity study searches a 0–3× power envelope on unchanged hardware. It reports thermal-only capacity, settling, and a separate CDU rating cap. It cannot establish actual allowable NVL72 power without device limits and an HX performance map.')
    with equations:
        render_equations()
        with st.expander('Why can active flow help — or fail to help?'):
            st.write('Lower-load trays can tolerate less flow, allowing a variable-speed pump to slow. Opening a valve changes the entire pump/network operating point; it does not create cooling capacity. At uniform maximum load, there may be little flow to redistribute. Slow valves can miss short bursts; thermal storage can make those bursts harmless even with fixed hardware. Actuator electricity and maintenance can outweigh pump savings.')
        with st.expander('Sources & Modeling Assumptions'):
            frame=pd.DataFrame(registry(s,c));st.dataframe(frame,hide_index=True,width='stretch')
            st.download_button('Download assumptions CSV',frame.to_csv(index=False),'dynamic_assumptions.csv','text/csv')
            for label,url in REFERENCES.items():st.markdown(f'- [{label}]({url})')
            st.caption('HIGH = published statement; MEDIUM = derived; LOW = engineering assumption. ASHRAE resiliency research motivates testing loss of flow; it does not supply NVL72 thermal capacitance. HVAC actuator data do not prove rack compatibility. Original baseline provenance is retained in data/sources.yaml.')
        st.json({'fixed':{k:f[k] for k in ('pressure_residual_Pa','node_mass_residual_kg_s','energy_residual_W')},'active':{k:a[k] for k in ('pressure_residual_Pa','node_mass_residual_kg_s','energy_residual_W')}})
    st.download_button('Download complete simulation JSON',dumps(r),'dynamic_comparison.json','application/json')

def format_payback(value):return 'no positive savings' if value is None else f'{value:.1f} years'

def conclusion(r):
    if r.get('optimization',{}).get('fallback_to_fixed'):return 'Retain the fixed design for this workload. No accepted active improvement was found; selected-design energy and costs equal the fixed baseline. Inspect the adaptive trial below to see why.'
    b=r['benefit'];e=r['economics'];a=r['active']['summary'];f=r['fixed']['summary']
    pump_phrase=f"saves {b['pump_savings_W']:.1f}" if b['pump_savings_W']>=0 else f"uses an additional {-b['pump_savings_W']:.1f}"
    net_phrase=f"saves {b['net_savings_W']:.1f}" if b['net_savings_W']>=0 else f"uses an additional {-b['net_savings_W']:.1f}"
    text=f"Active control {pump_phrase} W of pump electricity and {net_phrase} W including valve/electronics power. Peak representative temperature changes by {-b['peak_temperature_reduction_K']:+.2f} °C. Incremental CAPEX is ${e['incremental_capex']:,.0f}; simple payback is {format_payback(e['payback_years'])}. "
    if not all(x['rating_screen_pass'] for x in r['facility_screen'].values()):return text+'A reference HX capacity screen fails; the maintained-inlet assumption needs a stronger facility/CDU before drawing a design conclusion.'
    if not a['thermal_pass']:return text+'Active operation fails the entered thermal screen; do not select it based on energy savings.'
    if not f['thermal_pass']:return text+'Only active operation passes this thermal screen; investigate the thermal benefit before valuing energy savings.'
    return text+('Under these assumptions, energy savings do not justify the added hardware.' if e['annual_savings']<=0 or e['payback_years']>r['settings']['payback_horizon_years'] else 'Energy-only payback meets the entered horizon; hardware compatibility and reliability still require validation.')

EQUATIONS=r'''
### Coupled hydraulic network
$\Delta p_{pump}(Q,N)=p_0N^2-aQ^2$; $Q=\sum_i\dot m_i/\rho_{in}$.
Every open loop satisfies $\Delta p_{pump}=\Delta p_{external}+\Delta p_{supply,i}+\Delta p_{branch,i}+\Delta p_{return,i}$.
Header segment mass flow is the sum of all downstream branches; closed branches have exactly zero flow.
The original pipe, QD, cold-plate, gravity and permanent-orifice-loss equations are reused.

Valve area: $A(u)=A_{max}[f_{min}+(1-f_{min})u]$, with added body loss $K_b\rho v^2/2$.
Actuator: $du/dt=(u_{command}-u)/\tau$, bounded by stroke rate and deadband.
The effective-area model is a surrogate for a measured Cv-versus-position curve; Cd=0.62 is not a universal valve constant.

### Thermal storage and control
$P_{liquid,i}=f_{liquid,i}P_{electrical,i}$.
$C_s\,dT_s/dt=P_{liquid}-(T_s-T_f)/R$.
$C_f\,dT_f/dt=(T_s-T_f)/R-\dot m c_p(T_f-T_{in})$.
Both equations use conservative implicit Euler. $T_f$ is the well-mixed tray coolant outlet.
Representative $T_s$ is an equivalent solid/cold-plate node, not a resolved GPU junction.

$\Delta T_{allow}=\min(\Delta T_{target},T_{out,limit}-T_{in},T_{set}-T_{in}-RP)$.
$\dot m_{target}=\max(P_{liquid}/(c_p\Delta T_{allow}),\dot m_{minimum})$.
Flow error is $(\dot m_i-\dot m_{target,i})/\dot m_{target,i}$; disconnected branches are excluded.
Temperature PI opens on positive $T_{measured}-T_{target}$ with anti-windup.
Feed-forward uses power-derived demand plus flow tracking; combined control adds temperature correction.
Optimized control evaluates full-open path losses at demand, sets common head to the maximum path loss,
and inverts the added resistance needed on each easier path. Finite valve motion and the same pump feedback apply to both designs.

### Pumping and economics
$P_{hyd}=\Delta p\,Q$; $P_{electric}=P_{hyd}/\eta$; $E=\sum P\Delta t$.
Affinity laws set the pump curve; electricity is calculated from its actual operating point, not assumed cubic savings.
$E_{annual}=\bar P\,h_{annual}/1000$ in kWh for power in W.
Annual savings = energy cost difference − incremental maintenance.
Payback = incremental CAPEX / positive annual savings; no positive savings means no finite payback.

**Model boundary:** hydraulic density/viscosity are frozen at the full-load reference thermal state;
thermal cp is fixed at inlet temperature. This keeps the two transient designs on identical property assumptions,
but is an approximation for large temperature excursions. The original steady solver still uses temperature-dependent properties.
Inlet temperature is prescribed: no CDU/HX thermal inventory, pump heat, air cooling, transport delay, cavitation or water hammer.
No plant-wide energy savings or performance/throttling gain is inferred. A small balance residual proves numerical closure, not physical calibration.
'''


def render_equations():
    equations=[
        ('Mass balance',r'Q=\sum_i \dot m_i/\rho', 'Total rack flow is the sum of all connected branch flows.'),
        ('Pump and loop pressure',r'\Delta p_{pump}=p_0N^2-aQ^2=\Delta p_{external}+\Delta p_{supply,i}+\Delta p_{branch,i}+\Delta p_{return,i}', 'The pump curve and every open branch must agree at the same operating point.'),
        ('Effective bore',r'd=D_{max}\sqrt{f_{min}+(1-f_{min})u}', 'Opening u controls area; diameter follows its square root.'),
        ('Permanent orifice loss',r'K(d/D)=\left[\frac{\sqrt{1-\beta^4(1-C_d^2)}-C_d\beta^2}{C_d}\right]^2,\quad \Delta p_o=K\frac{\rho v_o^2}{2},\quad\beta=d/D', 'The dimensionless loss coefficient changes with bore-to-branch diameter ratio. This same pressure-recovery relation and exact inverse are shared with the fixed model. Cd requires calibration.'),
        ('Network-balanced diameter control',r'H^*=\max_i L_i^{open}(\dot{\mathbf m}^{*}),\qquad k_{o,i}^{*}=k_{o,i}^{open}+\frac{H^*-L_i^{open}}{(\dot m_i^{*})^2}', 'Evaluate complete supply–tray–return paths at target flows with active valves fully open, including body losses and service QDs. Balance shorter paths to the largest loss, then invert resistance to bore. This gives minimum head for prescribed targets when all paths are controllable and bounds permit. It is not a global transient energy optimum.'),
        ('Thermal demand',r'\begin{aligned}\Delta T_{allow}&=\min(\Delta T_{target},T_{out,limit}-T_{in},T_{set}-T_{in}-RP)\\\dot m_{target}&=\max\left(\frac{P}{c_p\Delta T_{allow}},\dot m_{minimum}\right)\end{aligned}', 'Shared thermal flow target for both designs; includes coolant and solid temperature goals. Nonpositive available rise is flagged as unreachable and uses the original coolant-rise demand. Disconnected trays have zero demand.'),
        ('Solid heat storage',r'C_s\frac{dT_s}{dt}=P_{liquid}-\frac{T_s-T_f}{R}', 'Tray power heats the solid; the thermal resistance transfers heat to coolant.'),
        ('Coolant heat storage',r'C_f\frac{dT_f}{dt}=\frac{T_s-T_f}{R}-\dot m c_p(T_f-T_{in})', 'Heat entering coolant is either stored locally or carried out by flow.'),
        ('Pump electricity',r'P_{electric}=\Delta p Q/\eta,\qquad E=\sum_{j=1}^{n}P_j\Delta t', 'Power includes actual head and flow. Auxiliary energy also includes controls.'),
        ('Flow mismatch',r'e_i=(\dot m_i-\dot m_{target,i})/\dot m_{target,i},\qquad e_{RMS}=\sqrt{\langle e_i^2\rangle}', 'Compare only connected trays with positive demand; lower is closer to the target.'),
    ]
    for heading,formula,description in equations:
        st.markdown('**'+heading+'**');st.latex(formula);st.caption(description)
    st.caption('Two-node temperatures are tray estimates, not validated chip junction temperatures. Hydraulic properties are frozen at the reference condition; inlet temperature is prescribed. Balances verify numerical closure, not measured hardware accuracy.')


def output_help(key):
    notes={
      'thermal_target_unreachable':'At least one positive heat load has no finite steady flow that can meet the chosen thermal setpoint.',
      'peak_compute_C':'Hottest connected compute tray thermal node during the run.',
      'peak_switch_C':'Hottest connected switch tray thermal node during the run.',
      'peak_chip_C':'Hottest connected tray thermal node; not a resolved chip junction.',
      'mean_chip_C':'Mean temperature over connected trays and sampled times.',
      'max_temperature_spread_K':'Largest simultaneous hottest-minus-coldest connected tray difference.',
      'peak_outlet_C':'Highest connected-tray coolant outlet temperature.',
      'time_above_limit_s':'Time with any connected tray above the solid temperature limit.',
      'outlet_time_above_limit_s':'Time with any connected coolant outlet above its limit.',
      'thermal_margin_K':'Solid temperature limit minus peak temperature; positive passes.',
      'peak_deltaT_K':'Highest coolant outlet minus prescribed inlet temperature.',
      'average_flow_LPM':'Time-average total rack flow.', 'peak_flow_LPM':'Largest total rack flow.',
      'peak_head_kPa':'Maximum pump differential pressure including external losses.',
      'min_branch_dp_kPa':'Smallest pressure drop across a connected tray branch.',
      'max_branch_dp_kPa':'Largest branch pressure drop.',
      'average_pump_W':'Mean electrical pump power allocated to this rack.',
      'average_aux_W':'Mean pump, actuator and controller electricity combined.',
      'pump_energy_kWh':'Pump electricity integrated over this run.',
      'valve_energy_kWh':'Actuator and controller electricity integrated over this run.',
      'auxiliary_energy_kWh':'Total pump and control electricity for this run.',
      'rms_flow_error':'RMS relative branch-flow error; 0.1 means 10%.',
      'max_abs_flow_error':'Largest absolute relative branch-flow error; 0.1 means 10%.',
      'flow_error_std':'Spread of relative flow errors across connected trays and time.',
      'worst_tray':'Tray with the largest absolute relative flow error.',
      'average_IT_W':'Mean total modeled electrical tray load.',
      'maximum_flow_overshoot_percent':'Largest signed flow excess relative to thermal demand.',
      'temperature_overshoot_K':'Peak solid temperature above controller setpoint, bounded below by zero.',
      'recovery_s':'Time after the event until all thermal limits stay satisfied; blank means not recovered.',
      'valve_saturation_s':'Time with any actuator near its travel limit.',
      'peak_header_velocity_m_s':'Highest simulated supply or return header velocity.',
      'thermal_pass':'All connected tray solid and outlet temperatures satisfy entered limits.',
      'valve_actuations':'Number of command changes larger than the deadband.',
      'valve_full_cycles':'Total normalized valve travel divided by two, summed over valves.',
      'valve_travel':'Total normalized travel summed over all actuators.',
      'pressure_residual_Pa':'Largest numerical pump-to-branch pressure mismatch.',
      'node_mass_residual_kg_s':'Largest numerical manifold node mass-balance residual.',
      'energy_residual_W':'Largest per-tray discrete thermal energy-balance residual.',
      'fixed_capex':'Budget for passive balancing hardware.', 'active_capex':'Budget for selected hardware; equals fixed when fixed is selected.',
      'incremental_capex':'Selected hardware cost minus fixed hardware cost.',
      'annual_kWh_saved':'Auxiliary energy saved if this scenario repeats for entered annual hours.',
      'annual_savings':'Annual electricity saving minus incremental maintenance.',
      'annual_fixed_cost':'Fixed electricity and maintenance per year.',
      'annual_active_cost':'Selected design electricity and maintenance per year.',
      'payback_years':'Incremental capital divided by positive annual savings; blank means no positive savings.',
      'break_even_price':'Electricity price needed to recover cost within the entered horizon.',
      'affordable_incremental_capex':'Maximum additional capital recoverable within the entered horizon.',
      'affordable_installed_increment_per_branch':'Affordable additional capital per controlled branch.',
    }
    if key.startswith('savings_'):return 'Undiscounted annual savings over the stated years minus incremental capital.'
    return notes.get(key,key.replace('_',' '))
