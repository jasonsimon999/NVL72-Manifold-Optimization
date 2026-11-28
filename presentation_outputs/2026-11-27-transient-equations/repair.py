import json,re,unicodedata
from pathlib import Path
root=Path('/tmp/nvl72-edit')
sub={c:unicodedata.normalize('NFKD',c) for c in '₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ'}
sup={c:unicodedata.normalize('NFKD',c) for c in '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖʳˢᵗᵘᵛʷˣʸᶻᴺ'}
def normalize(text):
 text=text.replace('¹·¹¹','^{1.11}').replace('¹ᐟ⁴','^{1/4}')
 # Native text offsets replace unsupported Unicode subscript glyphs.
 text=''.join('_{'+sub[c]+'}' if c in sub else '^{'+sup[c]+'}' if c in sup else c for c in text)
 text=re.sub(r'_([A-Za-z]+(?:,[A-Za-z]+)?)',r'_{\1}',text)
 for _ in range(8):
  text=re.sub(r'_\{([^{}]*)\}_\{([^{}]*)\}',r'_{\1\2}',text)
  text=re.sub(r'\^\{([^{}]*)\}\^\{([^{}]*)\}',r'^{\1\2}',text)
  text=re.sub(r'_\{([^{}]*)\},_\{([^{}]*)\}',r'_{\1,\2}',text)
 text=re.sub(r'_\{([^{}]*)\},(peak|lim|ref|active|fixed)',r'_{\1,\2}',text)
 result=''; spans=[];pos=0
 for m in re.finditer(r'([_^])\{([^{}]*)\}',text):
  result+=text[pos:m.start()];a=len(result);result+=m[2];spans.append((a,len(result),'SUBSCRIPT' if m[1]=='_' else 'SUPERSCRIPT'));pos=m.end()
 result+=text[pos:]
 return result,spans

allreq=[]
def transform(oid,x,y,w,h):
 # All old objects retain 3,000,000 EMU intrinsic dimensions.
 allreq.append({'updatePageElementTransform':{'objectId':oid,'applyMode':'ABSOLUTE','transform':{'scaleX':w/(3000000/12700),'scaleY':h/(3000000/12700),'translateX':x,'translateY':y,'unit':'PT'}}})
def rgb(h):return {k:int(h[i:i+2],16)/255 for k,i in [('red',1),('green',3),('blue',5)]}
def textupdate(oid,t,style,para=None):
 val,spans=normalize(t)
 allreq.extend([{'deleteText':{'objectId':oid,'textRange':{'type':'ALL'}}},{'insertText':{'objectId':oid,'text':val,'insertionIndex':0}},{'updateTextStyle':{'objectId':oid,'textRange':{'type':'ALL'},'style':style,'fields':','.join(style)}}])
 for a,b,off in spans:allreq.append({'updateTextStyle':{'objectId':oid,'textRange':{'type':'FIXED_RANGE','startIndex':a,'endIndex':b},'style':{'baselineOffset':off},'fields':'baselineOffset'}})
 if para:allreq.append({'updateParagraphStyle':{'objectId':oid,'textRange':{'type':'ALL'},'style':para,'fields':','.join(para)}})

changed={
'hd789d79ddaba76a_1_136':'PRESCRIBED INPUTS\nQᵢ(t), electrical load, connection χᵢ(t)\nWorkload / service schedule; Δt, t_f',
'hd789d79ddaba76a_1_142':'FIXED MODEL INPUTS\nGeometry/losses; frozen ρ, μ, cₚ\nRᵢ, Cₛ,ᵢ, C_f; maintained Tᵢₙ',
'hd789d79ddaba76a_1_147':'FIXED CONTROL / INITIAL DATA\nValve/pump limits, lag, gains, η\nReference bores/flows; initial T, u, n',
'hd789d79ddaba76a_1_153':'Blue: controlled opening u (area a) and pump speed n. Rack flow qᵣ is a solved output.',
'hd789d79ddaba76a_1_139':'A.1  Actuator + bore\nActual u → d, a, kₒ\nLag + travel bounds',
'hd789d79ddaba76a_1_146':'CONSTRAINTS: Tₛ ≤ 80°C; T_f ≤ 65°C\nActuator bounds; closure; no-regression checks',
'hd789d79ddaba76a_1_149':'DESIGN: fixed / dynamic / held; score J [–]\nGOAL: pump saving [%]; net auxiliary saving [W]',
'hd789d79ddaba76a_1_185':'Sampled temperature → next control update',
}
replacement_ids={}
for n in [9,13,14,15,16,17,18,19]:
 req=json.load(open(root/f'requests-{n}.json'))
 styles={r['updateTextStyle']['objectId']:r['updateTextStyle']['style'] for r in req if 'updateTextStyle'in r}
 for r in req:
  if 'insertText' not in r:continue
  v=r['insertText'];oid=v['objectId'];t=v['text']
  if oid not in styles:continue # retain detailed notes unchanged
  if t.startswith('Implementation:') or t.startswith('i = tray;'):continue
  style=styles[oid].copy();style.pop('link',None)
  if n==9 and oid in ['hd789d79ddaba76a_1_136','hd789d79ddaba76a_1_142','hd789d79ddaba76a_1_147','hd789d79ddaba76a_1_146']:
   # Original ellipses force large internal margins. Replace their shape, not content role.
   new=oid+'_rect';replacement_ids[oid]=new
   coords={'hd789d79ddaba76a_1_136':(28,65,218,55),'hd789d79ddaba76a_1_142':(253,65,218,55),'hd789d79ddaba76a_1_147':(478,65,214,55),'hd789d79ddaba76a_1_146':(28,344,324,29)}[oid]
   x,y,w,h=coords
   allreq.append({'deleteObject':{'objectId':oid}})
   allreq.append({'createShape':{'objectId':new,'shapeType':'RECTANGLE','elementProperties':{'pageObjectId':'hd789d79ddaba76a_1_128','size':{'width':{'magnitude':w,'unit':'PT'},'height':{'magnitude':h,'unit':'PT'}},'transform':{'scaleX':1,'scaleY':1,'translateX':x,'translateY':y,'unit':'PT'}}}})
   val,spans=normalize(changed[oid]);style['fontSize']['magnitude']=10 if oid.endswith('146') else 11
   allreq.append({'insertText':{'objectId':new,'text':val}})
   allreq.append({'updateTextStyle':{'objectId':new,'textRange':{'type':'ALL'},'style':style,'fields':','.join(style)}})
   for a,b,off in spans:allreq.append({'updateTextStyle':{'objectId':new,'textRange':{'type':'FIXED_RANGE','startIndex':a,'endIndex':b},'style':{'baselineOffset':off},'fields':'baselineOffset'}})
   allreq.extend([{'updateParagraphStyle':{'objectId':new,'textRange':{'type':'ALL'},'style':{'lineSpacing':100,'spaceAbove':{'magnitude':0,'unit':'PT'},'spaceBelow':{'magnitude':0,'unit':'PT'}},'fields':'lineSpacing,spaceAbove,spaceBelow'}},{'updateShapeProperties':{'objectId':new,'shapeProperties':{'shapeBackgroundFill':{'solidFill':{'color':{'rgbColor':rgb('#fbe4e5' if oid.endswith('146') else '#f3f6f8')}}},'outline':{'propertyState':'NOT_RENDERED'},'contentAlignment':'MIDDLE'},'fields':'shapeBackgroundFill.solidFill,outline.propertyState,contentAlignment'}}])
   continue
  if oid.endswith('_149') and n==9:style['fontSize']['magnitude']=10
  textupdate(oid,changed.get(oid,t),style)

# Space the feedback label away from its line; keep bottom cards clear of the logo.
transform('hd789d79ddaba76a_1_185',260,137,330,16)
transform('hd789d79ddaba76a_1_149',368,344,324,29)
transform('hd789d79ddaba76a_1_173',170,330,475,14)

# Visible definitions for the score, with full tolerances/weights preserved in notes.
oid='transient_score_definitions';slide='hd789d79ddaba76a_1_741'
allreq.append({'createShape':{'objectId':oid,'shapeType':'TEXT_BOX','elementProperties':{'pageObjectId':slide,'size':{'width':{'magnitude':656,'unit':'PT'},'height':{'magnitude':16,'unit':'PT'}},'transform':{'scaleX':1,'scaleY':1,'translateX':32,'translateY':220,'unit':'PT'}}}})
allreq.extend([{'insertText':{'objectId':oid,'text':'P_ref = max(fixed pump W, 1); H_ref = max(fixed peak kPa, 1). Fixed weights and travel-based cycles: see notes.'}},{'updateTextStyle':{'objectId':oid,'textRange':{'type':'ALL'},'style':{'fontFamily':'Arial','fontSize':{'magnitude':9,'unit':'PT'},'foregroundColor':{'opaqueColor':{'rgbColor':rgb('#536270')}}},'fields':'fontFamily,fontSize,foregroundColor'}}])

json.dump(allreq,open(root/'repair.json','w'),ensure_ascii=False)
print(len(allreq))
