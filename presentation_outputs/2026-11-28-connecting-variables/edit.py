import json,pathlib
P=pathlib.Path('/tmp/nvl72-connect')
def unwrap(x):
 if isinstance(x,dict):
  if 'slides'in x:return x
  for v in x.values():
   z=unwrap(v)
   if z:return z
 if isinstance(x,list):
  for v in x:
   z=unwrap(v)
   if z:return z
 if isinstance(x,str):
  try:return unwrap(json.loads(x))
  except:pass
p=unwrap(json.load(open(P/'before.json')));s=next(z for z in p['slides'] if z['objectId']=='h3c59b9b4c1c1bd44_1_0');es={e['objectId']:e for e in s['pageElements']};r=[]
ns={};exec(open('/tmp/nvl72-edit/repair.py').read().split('allreq=[]')[0],ns);norm=ns['normalize']
pre='h2337afcef47020ef_3_'
def oid(k):return pre+str(k)if isinstance(k,int)else k
def move(k,x,y,w,h):
 id=oid(k);e=es[id];sz=e['size'];f=1 if sz['width']['unit']=='PT'else 1/12700
 r.append({'updatePageElementTransform':{'objectId':id,'applyMode':'ABSOLUTE','transform':{'scaleX':w/(sz['width']['magnitude']*f),'scaleY':h/(sz['height']['magnitude']*f),'translateX':x,'translateY':y,'unit':'PT'}}})
def text(k,t,fs=None,box=None):
 id=oid(k);t,spans=norm(t)
 r.extend([{'deleteText':{'objectId':id,'textRange':{'type':'ALL'}}},{'insertText':{'objectId':id,'text':t}},{'updateTextStyle':{'objectId':id,'textRange':{'type':'ALL'},'style':{'baselineOffset':'NONE'},'fields':'baselineOffset'}}])
 if fs:r.append({'updateTextStyle':{'objectId':id,'textRange':{'type':'ALL'},'style':{'fontSize':{'magnitude':fs,'unit':'PT'}},'fields':'fontSize'}})
 for a,b,o in spans:r.append({'updateTextStyle':{'objectId':id,'textRange':{'type':'FIXED_RANGE','startIndex':a,'endIndex':b},'style':{'baselineOffset':o},'fields':'baselineOffset'}})
 r.append({'updateShapeProperties':{'objectId':id,'shapeProperties':{'autofit':{'autofitType':'NONE'}},'fields':'autofit.autofitType'}})
 if box:move(k,*box)
text(47,'27-tray rack: 18 compute + 9 switch branches in parallel',11,(16.5,68,435,19))
for j,(head,body,valve,flow,bg,name,power)in enumerate([(56,57,58,59,55,'C01–C09','5.80'),(64,65,66,67,63,'S01–S09','1.24'),(72,73,74,75,71,'C10–C18','5.80')]):
 y=103+j*60.4
 move(bg,205,y,180,45)
 text(head,f'{name} | {power} kW/tray ref.',10,(211,y+2,171,16))
 text(body,'Qᵢ(t); T_s,i(t), T_f,i(t)\nRᵢ, C_s,i, C_f; fixed cold-plate loss',9,(211,y+18,171,26))
 text(valve,'uᵢ(t) → aᵢ(t) → k_o,i(t)',9,(91,y-8,111,15))
 text(flow,'ṁᵢ(t)',9,(170,y+24,34,16))
text(79,'Pump: n(t), Δpₚ(t), Pₚ(t)',9,(253,275,103,19))
text(82,'qᵣ(t): solved; T_in: maintained',9,(110,289,138,18))
text(83,'Δpₚ = external loss + rack-path loss',9,(218,304,221,17))
# Keep original right-column heading/body objects, with clear roles and consistent spacing.
text('h4c8d9ffe6685c3bd_0_12','Controlled states',12,(463,66,240,20))
text('h4c8d9ffe6685c3bd_0_13','uᵢ(t): actual opening; n(t): pump speed\nCommands act through finite response.\naᵢ(t), ṁᵢ(t), qᵣ(t), Δpₚ(t): calculated',10,(470,86,233,40))
text('h4c8d9ffe6685c3bd_0_11','Fixed inputs / calculated outputs',12,(463,128,244,20))
text(84,'Pipe segment e',11,(470,151,230,16))
text(85,'Fixed: Dₑ, ℓₑ, εₑ, Aₑ, Kₑ, Δzₑ\nSolved: ṁₑ(t), Reₑ(t), fₑ(t), Δpₑ(t)',10,(470,168,233,30))
text(86,'Complete tray path',11,(470,204,230,16))
text(87,'Lᵢ(ṁ(t), a(t)): supply + tray + return\nM: fixed topology; χᵢ(t): service state\nPump curve uses total flow Nᵣqᵣ(t).',10,(470,221,233,40))
text(88,'Shared physical inputs',11,(470,267,233,16))
text(89,'Frozen ρ, μ, cₚ; geometry and losses\nRᵢ, C_s,i, C_f; T_in and initial temperatures\nPump η / curve; actuator settings; C_d',10,(470,284,233,42))
text(90,'Configured limits',11,(470,331,233,16))
text(91,'T_s,max = 80°C; T_f,max = 65°C\nValve / pump bounds; separate control target\nModel assumptions; not vendor ratings.',10,(470,348,233,40))
text(92,'Qᵢ(t) = reference power × utilization × power scale × liquid fraction\nCandidates: fixed / dynamic active / held active\nSelected x_sel; score J [–]; pump savings + net auxiliary savings',9,(16.5,326,435,42))
# Shared descriptions and precise definitions remain available in speaker notes.
notes='''PRESENTER GUIDE — CONNECTING VARIABLES TO EQUIPMENT
This slide maps transient variables to equipment; it does not prescribe the transient flow. The 27-tray representation has 18 compute and 9 switch branches. The displayed 5.80/1.24 kW figures are reference powers per tray; Q_i(t) is reference power times workload utilization, configured power scale and liquid heat fraction.
Controlled states are actual dimensionless valve opening u_i(t) and normalized pump speed n(t). The controllers issue commands; valve deadband, lag, stroke-rate limits and bounds, and pump lag/speed bounds determine actual motion. Effective area a_i(t) is derived from opening. Actual branch mass flow m_dot_i(t), rack volumetric flow q_r(t), and pump pressure dp_p(t) are solved outputs. The fixed baseline has frozen orifice bores; active commands apply only to configured controlled branches.
At each tray, Q_i is liquid heat input [W], R_i is solid-to-fluid resistance [K/W], C_s,i and C_f are solid and coolant thermal capacitances [J/K]. T_s,i and T_f,i are equivalent solid and mixed coolant temperatures [C]. The solid is not a spatially resolved chip junction. The cold-plate hydraulic loss follows the configured fixed component model, which may be a coefficient or curve. Cd is the discharge coefficient, not a thermal capacitance. k_o,i is orifice resistance [Pa/(kg/s)^2]. All thermal and hardware coefficients remain fixed within a run; temperatures, openings and flow vary.
Pipe data: D=diameter, ell=length, epsilon=roughness, A=area, K=minor-loss coefficient and delta z=elevation change. Flow, Reynolds number, Darcy friction factor and pressure loss are computed. Complete path loss L_i depends on all branch flows and actual areas; parallel path losses are not added in series. M denotes fixed network topology; chi_i(t) denotes the prescribed connection/service state.
Pump pressure equals common external loss plus complete rack path requirement. The pump curve uses N_r*q_r total flow for N_r served racks. Pump electrical power reported per rack uses q_r*max(dp_p,0)/eta. Inlet T_in is externally maintained. rho, mu and cp are frozen at their prepared reference conditions within a run. Geometry, thermal inputs, pump parameters, actuator settings and simulation settings are shared between the compared designs; they are no longer abbreviated by F, which would conflict with feasibility notation.
Configured defaults are equivalent-solid limit 80 C and coolant limit 65 C; these are modeling assumptions, not universal vendor ratings. The control-temperature target is separate (default 72 C). Hardware bounds and numerical conservation screens also apply.
Candidates are fixed, dynamic active and held active. The selected candidate is x_sel, not an independently optimized {a,q_r} pair. J is a dimensionless weighted engineering score. Optimized-mode selection without injected failures requires thermal/numerical screens, no regression in protected metrics and score improvement; otherwise it retains fixed. Report pump-only savings and net auxiliary savings including valve/control overhead. This is candidate screening rather than a global optimum. The fixed fallback itself can fail thermal checks.
'''
nid=s['slideProperties']['notesPage']['notesProperties']['speakerNotesObjectId'];r.extend([{'deleteText':{'objectId':nid,'textRange':{'type':'ALL'}}},{'insertText':{'objectId':nid,'text':notes}}])
for k in range(0,len(r),70):json.dump(r[k:k+70],open(P/f'batch-{k//70}.json','w'),separators=(',',':'))
(P/'notes.txt').write_text(notes);(P/'plan.txt').write_text('Edit slide 10 in place. Retain original equipment diagram, title and native text objects. Expand tray boxes locally and organize right column by physical role. Replace outdated steady-state labels; detailed definitions in notes. Preserve all other slides.');print((len(r)+69)//70)
