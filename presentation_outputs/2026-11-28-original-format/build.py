import json,re,pathlib,copy,sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
ROOT=pathlib.Path('/tmp/nvl72-restyle');O=json.load(open('/tmp/nvl72-edit/before.json'))
def find(x):
 if isinstance(x,dict):
  if 'slides'in x:return x
  for v in x.values():
   y=find(v)
   if y:return y
 elif isinstance(x,list):
  for v in x:
   y=find(v)
   if y:return y
 elif isinstance(x,str):
  try:return find(json.loads(x))
  except:pass
C=find(json.load(open(ROOT/'current-raw.json')));json.dump(C,open(ROOT/'current.json','w'))
# Read only the normalization helper, without running its former edit generator.
src=open('/tmp/nvl72-edit/repair.py').read().split('allreq=[]')[0];ns={};exec(src,ns);normalize=ns['normalize']
def txt(e):return ''.join(t.get('textRun',{}).get('content','') for t in e.get('shape',{}).get('text',{}).get('textElements',[]))
def style(e):
 return next((copy.deepcopy(t['textRun'].get('style',{})) for t in e.get('shape',{}).get('text',{}).get('textElements',[]) if 'textRun'in t and t['textRun']['content'].strip()),{})
def color(h):return {k:int(h[i:i+2],16)/255 for k,i in [('red',1),('green',3),('blue',5)]}
DATA={
13:dict(title='A.1 Orifice Resistance',process='A.1  Orifice resistance',inp='uᵢ(t), Dᵢ, γ, f_min, ρᵢ, C_d',out='aᵢ(t), k_{o,i}(t)',
 eq=[r'a_i(t)=\frac{\pi(\gamma D_i)^2}{4}\,[f_{\min}+(1-f_{\min})u_i(t)]',r'k_{o,i}(t)=\frac{\left[\sqrt{1-\beta_i^4(1-C_d^2)}-C_d\beta_i^2\right]^2}{2\rho_i C_d^2 a_i(t)^2}'],
 purpose='Converts the actual, rate-limited valve opening into the orifice resistance used by the hydraulic network.',
 defs=[('uᵢ(t), aᵢ(t)','Actual opening [–] and effective area [m²]; u is bounded between 0 and 1.'),('Dᵢ, γ, f_min','Branch ID [m]; maximum bore/ID ratio and minimum area fraction [–].'),('βᵢ','Bore/pipe ratio: βᵢ = √(4aᵢ/π)/Dᵢ [–].'),('ρᵢ, C_d','Frozen branch density [kg/m³]; discharge coefficient [–].'),('k_{o,i}','Permanent orifice-loss coefficient [Pa/(kg/s)²]; Δpₒ = kₒṁ|ṁ|.'),('i, t','Tray index and time [s]. Actuator lag, rate limits and body loss are retained; see notes.')],
 source='Model: orifices.py; dynamic/hydraulic.py; dynamic/control.py. Device coefficients are modeling assumptions.'),
14:dict(title='A.2 Pipe Friction',process='A.2  Pipe friction',inp='ṁₑ, Dₑ, εₑ, μₑ',out='fₑ(ṁₑ)',
 eq=[r'f_e=(1-\lambda_e)\frac{64}{Re_e}+\lambda_e\left[-1.8\log_{10}\left(\left(\frac{\epsilon_e}{3.7D_e}\right)^{1.11}+\frac{6.9}{\max(Re_e,2300)}\right)\right]^{-2}'],
 purpose='Evaluates pipe friction at each trial flow while keeping the reference fluid properties fixed during the run.',
 defs=[('ṁₑ','Trial mass flow through hydraulic segment e [kg/s].'),('Dₑ, εₑ','Segment internal diameter and roughness [m].'),('Reₑ','Reynolds number: Reₑ = 4|ṁₑ|/(πμₑDₑ) [–]; numerical floor 10⁻²⁰.'),('μₑ','Dynamic viscosity at the frozen reference condition [Pa·s].'),('λₑ','Transition weight: clip((Reₑ − 2300)/1700, 0, 1) [–].'),('fₑ, e','Darcy friction factor [–] and hydraulic segment index.')],
 source='Model: components.py::friction_factor. Turbulent correlation: Haaland (1983), doi:10.1115/1.3240948.'),
15:dict(title='A.3 Path Loss Laws',process='A.3  Path loss laws',inp='ṁ, a, ρ, fₑ, geometry G',out='Lᵢ(ṁ, a)',
 eq=[r'L_i(\dot{\mathbf{m}},\mathbf{a})=S_i(\dot{\mathbf{m}})+B_i(\dot m_i,a_i)+R_i^{h}(\dot{\mathbf{m}})',r'\Delta p_e=\left(f_e\frac{\ell_e}{D_e}+K_e\right)\frac{\dot m_e|\dot m_e|}{2\rho_e A_e^2}'],
 purpose='Adds supply, tray and return losses along each rack path; parallel branch losses are not added in series.',
 defs=[('Lᵢ; Sᵢ, Rᵢʰ','Complete rack-path pressure; cumulative supply and return contributions [Pa].'),('Bᵢ','Tray loss [Pa]: tubing, fittings, cold plate, QDs, valve body and orifice.'),('ṁ, ṁₑ; aᵢ','Branch-flow vector and segment flow [kg/s]; actual orifice area [m²].'),('fₑ, ℓₑ, Dₑ','Darcy factor [–], segment length [m] and internal diameter [m].'),('Kₑ, Aₑ, ρₑ','Minor-loss coefficient [–], pipe area [m²] and frozen density [kg/m³].'),('Δpₑ; i, e','Segment friction + minor loss [Pa]; tray and segment indices. Signed gravity is included in Sᵢ and Rᵢʰ.')],
 source='Model: hydraulics.py::network_evaluator; components.py. Common external losses enter the pump boundary in A.4.'),
16:dict(title='A.4 Network Solution',process='A.4  Network + pump control',inp='a(t), n(t), Lᵢ, connection χᵢ',out='ṁᵢ(t), qᵣ(t), Δpₚ(t)',
 eq=[r'q_r=\frac{\sum_i\dot m_i}{\rho_s},\qquad p_0n^2-b(N_rq_r)^2=\Delta p_{\rm ext}+L_i\quad(i\ \mathrm{connected})',r'n^{+}=n+(n^c-n)\left(1-e^{-\Delta t/\tau_p}\right)'],
 purpose='Solves the pump–network operating point at each timestep, then updates the pump speed for the next step.',
 defs=[('qᵣ, ṁᵢ, ρₛ','Solved rack flow [m³/s], branch mass flow [kg/s] and frozen supply density [kg/m³].'),('n, nᶜ, n⁺','Actual, commanded and next-step normalized pump speeds [–]. Commands are bounded.'),('p₀, b, Nᵣ','Shutoff pressure [Pa], quadratic pump-curve coefficient [Pa/(m³/s)²], and racks served.'),('Δpₚ, Δp_ext, Lᵢ','Pump pressure, common external loss and complete rack-path loss [Pa].'),('Δt, τₚ','Simulation timestep and pump response time [s]. The same pump mode is used in both designs.'),('a, χᵢ, i','Actual orifice areas [m²], connection fraction [–], tray index. Disconnected branches have zero flow.')],
 source='Model: dynamic/hydraulic.py::operating_point; dynamic/pump.py::update; cdu.py::pump_head.'),
17:dict(title='A.5 Tray Temperatures',process='A.5  Transient temperatures',inp='ṁᵢʲ, Qᵢʲ, previous temperatures, Θ',out='T_{s,i}ʲ, T_{f,i}ʲ',
 eq=[r'C_{s,i}\frac{T_{s,i}^{j}-T_{s,i}^{j-1}}{\Delta t}=Q_i^j-\frac{T_{s,i}^j-T_{f,i}^j}{R_i}',r'C_f\frac{T_{f,i}^{j}-T_{f,i}^{j-1}}{\Delta t}=\frac{T_{s,i}^j-T_{f,i}^j}{R_i}-\dot m_i^jc_p(T_{f,i}^j-T_{\rm in})'],
 purpose='Updates the solid and coolant temperatures by balancing generated heat, stored heat and heat carried away.',
 defs=[('T_{s,i}, T_{f,i}','Equivalent tray-solid and mixed coolant-outlet temperatures [°C]; not resolved chip junctions.'),('C_{s,i}, C_f','Solid and coolant thermal capacitances [J/K].'),('Qᵢ, Rᵢ','Heat entering the modeled tray [W]; solid-to-coolant resistance [K/W].'),('ṁᵢ, cₚ','Actual branch mass flow [kg/s]; coolant heat capacity fixed at inlet [J/(kg·K)].'),('T_in, Θ','Maintained inlet temperature [°C]; thermal input bundle, including shared initial temperatures.'),('i, j, Δt','Tray, timestep and step size [s]. Implicit Euler; screen connected Tₛ ≤ 80°C and T_f ≤ 65°C.')],
 source='Model: dynamic/thermal.py::advance. Initial temperatures use fixed-baseline equilibrium; limits are entered assumptions.'),
18:dict(title='A.6 Pump Electricity',process='A.6  Pump and auxiliary energy',inp='Δpₚ, qᵣ, η, valve power Pᵥ',out='Pₚ(t), Eₚ, E_aux',
 eq=[r'P_p=\frac{\max(0,\Delta p_p)q_r}{\eta},\qquad P_{\rm aux}=P_p+P_v',r'E_z=\frac{\Delta t}{3.6\times10^6}\sum_{j=1}^{N}P_z^j,\qquad z\in\{p,\mathrm{aux}\}'],
 purpose='Calculates pump electricity and total auxiliary energy over the same transient workload for both designs.',
 defs=[('Pₚ, P_aux','Electrical pump power and pump-plus-controls power [W].'),('Δpₚ, qᵣ, η','Actual pump pressure [Pa], rack flow [m³/s] and constant pump/motor efficiency [–].'),('Pᵥ','Valve movement/holding plus electronics power [W]; zero for the fixed design.'),('E_z; z','Energy [kWh]; z selects pump-only (p) or total auxiliary (aux).'),('Δt, j, N','Step size [s], sample index and final timestep; right-endpoint sum excludes j = 0.'),('Sₚ, ΔP_net','Reported goals: Sₚ = 100(1 − Eₚ,active/Eₚ,fixed) [%]; ΔP_net = P̄_aux,fixed − P̄_aux,active [W].')],
 source='Model: dynamic/simulation.py::simulate / summarize. Auxiliary power includes actuator and controller overhead.'),
19:dict(title='A.7 Sizing & Design Choice',process='A.7  Dynamic sizing / selection',inp='Thermal demand, temperatures, run metrics',out='aᶜ(t), selected x_sel, J(x_sel)',
 eq=[r'H^*=\max_i L_i^{\rm open}(\dot{\mathbf{m}}^{*}),\qquad k_{o,i}^{*}=k_{o,i}^{\rm open}+\frac{H^*-L_i^{\rm open}}{(\dot m_i^{*})^2}',r'\mathrm{Select\ trial\ only\ if}\quad F(x_{\rm trial})\ \mathrm{and}\ J(x_{\rm trial})<J(x_{\rm fixed})-\epsilon'],
 purpose='Sizes branch openings to balance target flows, then retains the fixed design unless an active candidate passes.',
 defs=[('ṁᵢ*, Lᵢᵒᵖᵉⁿ','Temperature-trimmed target flow [kg/s]; rack-path loss at these flows with valves fully open [Pa].'),('H*, kₒᵒᵖᵉⁿ, kₒ*','Balancing head [Pa]; fully-open and commanded orifice coefficients [Pa/(kg/s)²].'),('aᶜ(t), i','Commanded areas from the inverse loss law [m²]; live, controlled tray index.'),('x_trial, x_fixed','Evaluated dynamic/held-active candidate and frozen fixed-orifice baseline.'),('F(x), ε','Thermal, closure and no-regression checks; score improvement tolerance ε = 10⁻⁶ [–].'),('J(x), x_sel','Weighted engineering score [–] and selected candidate. Lower J is preferred; full score and checks are in notes.')],
 source='Model: dynamic/hydraulic.py::network_positions; simulation.py::objective_score / run_comparison. Not a global optimum.')}

# Serif equations match the original equation-image style; narrative and definitions remain native text.
plt.rcParams.update({'mathtext.fontset':'stix','font.family':'STIXGeneral'})
for n,d in DATA.items():
 fig=plt.figure(figsize=(9.1,1.05),dpi=240,facecolor='white')
 for k,line in enumerate(d['eq']):fig.text(.5,.72-k*.48 if len(d['eq'])>1 else .48,'$'+line+'$',ha='center',va='center',fontsize=18 if n!=14 else 17,color='#303030')
 fig.savefig(ROOT/f'equation-{n}.png',dpi=240,bbox_inches='tight',pad_inches=.035,facecolor='white');plt.close(fig)

class Restore:
 def __init__(self,n):
  self.n=n;self.old=O['slides'][n-1];self.cur=C['slides'][n-1];self.req=[];self.ids={e['objectId']:e for e in self.cur['pageElements']};self.keep=set();self.new=0
 def base(self,e):
  oid=e['objectId'];self.keep.add(oid)
  if oid not in self.ids:
   self.req.append({'createShape':{'objectId':oid,'shapeType':e['shape']['shapeType'],'elementProperties':{'pageObjectId':self.old['objectId'],'size':e['size'],'transform':e['transform']}}})
  else:self.req.append({'updatePageElementTransform':{'objectId':oid,'applyMode':'ABSOLUTE','transform':e['transform']}})
  p=e['shape'].get('shapeProperties',{});props={k:copy.deepcopy(v) for k,v in p.items() if k in ('shapeBackgroundFill','outline','contentAlignment')}
  props['autofit']={'autofitType':'NONE'}
  self.req.append({'updateShapeProperties':{'objectId':oid,'shapeProperties':props,'fields':'shapeBackgroundFill,outline,contentAlignment,autofit.autofitType'}})
  return oid
 def text(self,e,t=None,fs=None,xy=None):
  oid=self.base(e);t=txt(e).rstrip('\n') if t is None else t
  if oid in self.ids and txt(self.ids[oid]).strip():self.req.append({'deleteText':{'objectId':oid,'textRange':{'type':'ALL'}}})
  if not t:return oid
  value,spans=normalize(t)
  self.req.append({'insertText':{'objectId':oid,'text':value,'insertionIndex':0}})
  st=style(e)
  st.pop('weightedFontFamily',None);st.pop('smallCaps',None);st.pop('link',None)
  st['baselineOffset']='NONE'
  if fs:st['fontSize']={'magnitude':fs,'unit':'PT'}
  self.req.append({'updateTextStyle':{'objectId':oid,'textRange':{'type':'ALL'},'style':st,'fields':','.join(set(st)|{'fontFamily','fontSize','bold','italic','foregroundColor','underline','strikethrough','link'})}})
  for a,b,off in spans:self.req.append({'updateTextStyle':{'objectId':oid,'textRange':{'type':'FIXED_RANGE','startIndex':a,'endIndex':b},'style':{'baselineOffset':off},'fields':'baselineOffset'}})
  par=next((copy.deepcopy(x['paragraphMarker'].get('style',{})) for x in e['shape'].get('text',{}).get('textElements',[])if 'paragraphMarker'in x),{})
  self.req.append({'updateParagraphStyle':{'objectId':oid,'textRange':{'type':'ALL'},'style':par,'fields':'alignment,lineSpacing,indentStart,indentEnd,indentFirstLine,spaceAbove,spaceBelow,direction,spacingMode'}})
  if xy:self.move(oid,*xy)
  return oid
 def move(self,oid,x,y,w,h):
  self.req.append({'updatePageElementTransform':{'objectId':oid,'applyMode':'ABSOLUTE','transform':{'scaleX':w*12700/3000000,'scaleY':h*12700/3000000,'translateX':x,'translateY':y,'unit':'PT'}}})
 def extra(self,template,t,x,y,w,h,fs=None):
  self.new+=1;e=copy.deepcopy(template);e['objectId']=f'original_style_{self.n}_{self.new}';return self.text(e,t,fs,(x,y,w,h))
 def finish(self,notes=None):
  for e in self.cur['pageElements']:
   if e['objectId'] not in self.keep:self.req.append({'deleteObject':{'objectId':e['objectId']}})
  if notes:
   oid=self.old['slideProperties']['notesPage']['notesProperties']['speakerNotesObjectId'];self.req.extend([{'deleteText':{'objectId':oid,'textRange':{'type':'ALL'}}},{'insertText':{'objectId':oid,'text':notes}}])
  json.dump(self.req,open(ROOT/f'restore-{self.n}.json','w'),ensure_ascii=False)

for n,d in DATA.items():
 s=Restore(n);texts=[e for e in s.old['pageElements'] if txt(e).strip()]
 title,process,inp,out,purpose,nom=texts[:6]
 s.text(title,d['title']);s.text(process,d['process']);s.text(inp,d['inp']);s.text(out,d['out']);s.text(purpose,d['purpose'],xy=(31.5,184,657,27));s.text(nom,'Nomenclature',xy=(31.5,213,657,18))
 # Restore original tiny native connector rectangles and arrowheads.
 for e in s.old['pageElements']:
  if 'shape'in e and not txt(e).strip():s.base(e)
 # Reuse original variable/definition object pairs. Preserve 10 pt original font sizes.
 definitions=[e for e in texts[6:] if e['objectId'].startswith('hd789') and not txt(e).startswith('i = tray')]
 label_template=definitions[0];def_template=definitions[1]
 for k,(label,definition) in enumerate(d['defs']):
  col=0 if k<3 else 1;row=k%3;y=234+row*37
  le=definitions[2*k] if 2*k<len(definitions) else None;de=definitions[2*k+1] if 2*k+1<len(definitions) else None
  lx=31.5 if col==0 else 373.5;dx=123.75 if col==0 else 465.75
  if le:s.text(le,label,xy=(lx,y,88,34))
  else:s.extra(label_template,label,lx,y,88,34)
  if de:s.text(de,definition,xy=(dx,y,228,34))
  else:s.extra(def_template,definition,dx,y,228,34)
 # Keep the original source and small index footer slots.
 source=texts[-1];foot=next(e for e in texts if txt(e).startswith('i = tray'))
 s.text(source,d['source'],8,xy=(34,349,650,22))
 s.text(foot,'i = tray; j = timestep; e = hydraulic segment. [–] means dimensionless.',7,xy=(236,376,452,13))
 # Equation image is replaced, not stretched. One centered group in the original equation band.
 path=ROOT/f'equation-{n}.png';w,h=Image.open(path).size;scale=min(650/w,64/h);ww=w*scale;hh=h*scale
 oid=f'original_equation_{n}'
 imgreq={'createImage':{'objectId':oid,'url':str(path),'elementProperties':{'pageObjectId':s.old['objectId'],'size':{'width':{'magnitude':ww,'unit':'PT'},'height':{'magnitude':hh,'unit':'PT'}},'transform':{'scaleX':1,'scaleY':1,'translateX':(720-ww)/2,'translateY':117+(64-hh)/2,'unit':'PT'}}}}
 json.dump([imgreq],open(ROOT/f'image-{n}.json','w'))
 # Retain implementation details from prior audited slides, reordered to match original A numbering.
 oldnotes=s.cur['slideProperties']['notesPage']['pageElements']
 detail='\n'.join(txt(e)for e in oldnotes if txt(e).strip())
 if n in (14,15):
  detail='A.2 now contains only friction; A.3 restores the original complete-path-loss role. '+detail
 if n==19:
  detail='Simplified visible sizing equations use live controlled positive-target branches. The complete thermal-demand, temperature-trim, inverse-bore, actuator and selection algorithms remain below.\n'+json.load(open('/tmp/nvl72-edit/audit.json'))['equations']['15']['notes']+'\n'+detail
 s.finish(detail)

s=Restore(9)
updates={129:'Flow Diagram',134:'Fluid Φ\nρ, μ (frozen)',135:'Areas aᵢ(t)\n[m²]',136:'Geometry / fixed data G\nPipes, losses, pump curve, actuator limits',137:'Pump speed n(t)\n[–]',138:'A.2\nPipe friction',139:'A.1\nOrifice resistance',140:'A.3\nPath loss laws',141:'A.4\nNetwork + pump',142:'Thermal inputs Θ\nQᵢ(t), T_in, Rᵢ, C_s, C_f, cₚ, T₀',143:'A.5\nTray temperatures',144:'A.7  Dynamic sizing\n& design choice',145:'A.6\nPump electricity',146:'Temperature limits\nT_s ≤ 80°C; T_f ≤ 65°C',147:'Electrical inputs\nη, valve power',149:'Selected design x_sel\nScore J [–]\nPump saving Sₚ [%]',157:'aᵢ(t)',173:'Dᵢ, C_d',193:'kₒ, a, ρ',205:'Lᵢ(·), a, ρ',209:'n(t)',217:'ṁᵢ(t)',221:'Δpₚ, qᵣ',229:'T_s, T_f',233:'Eₚ, E_aux',237:'η, Pᵥ',245:'T_lim',249:'x_sel, J',250:'Blue: controlled variables     Transparent: fixed inputs     Red: constraints     Yellow: selected design / goal'}
for e in s.old['pageElements']:
 if 'shape'not in e:continue
 k=int(e['objectId'].rsplit('_',1)[1]);s.text(e,updates.get(k))
# Only new connection: feedback from sizing to next actual opening; original positions and colors stay.
for k,(x1,y1,x2,y2) in enumerate([(420,256,420,240),(420,240,135,240),(135,240,135,100),(135,100,203,100),(203,100,203,97)]):
 oid=f'original_feedback_{k}';s.req.extend([{'createLine':{'objectId':oid,'lineCategory':'STRAIGHT','elementProperties':{'pageObjectId':s.old['objectId'],'size':{'width':{'magnitude':1,'unit':'PT'},'height':{'magnitude':1,'unit':'PT'}},'transform':{'scaleX':x2-x1,'scaleY':y2-y1,'translateX':x1,'translateY':y1,'unit':'PT'}}}},{'updateLineProperties':{'objectId':oid,'lineProperties':{'lineFill':{'solidFill':{'color':{'rgbColor':color('#536f85')}}},'weight':{'magnitude':.75,'unit':'PT'},'dashStyle':'DASH','endArrow':'FILL_ARROW' if k==4 else 'NONE'},'fields':'lineFill,weight,dashStyle,endArrow'}}])
label=next(e for e in s.old['pageElements']if e['objectId'].endswith('_201'))
s.extra(label,'next opening (with actuator lag)',185,230,170,14,9)
notes='Original flow layout restored with minimal changes: prescribed rack flow is replaced by controlled pump speed; areas and loads vary with time; A.5 is transient; A.7 sizes and selects. The dashed feedback updates the next opening command. A.7 uses the fully-open A.3 path evaluator internally. A.4 computes actual flow/head and uses shared base thermal demand to update pump speed for the next timestep. G includes fixed pump and actuator settings and the prescribed connection/service schedule. Θ includes thermal capacitances, initial temperatures and load history; rho/mu and cp are frozen during each run and inlet is maintained. T_s denotes equivalent solid and T_f mixed coolant outlet. Temperature checks apply at connected sampled times. The blue variables are manipulated states, not independently optimized trajectories. Actual openings follow sampled commands with finite lag/rate limits. The original hydraulic loss/temperature/energy pathways are preserved. A.7 compares fixed, dynamic and held-active runs after the simulated horizon; it also performs within-run network sizing. J is the implemented dimensionless weighted score; pump savings S_p and net auxiliary savings are reported separately. The selected fixed fallback can itself fail thermal checks. See A.1–A.7 notes for detailed implementation, limits and conservation checks.'
s.finish(notes)
json.dump(DATA,open(ROOT/'content.json','w'),ensure_ascii=False,indent=2)
print('Built restore requests and equation images for 8 slides')
