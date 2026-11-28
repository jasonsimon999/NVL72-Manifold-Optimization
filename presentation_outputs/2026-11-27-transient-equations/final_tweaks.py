import json,sys
sys.path.insert(0,'/tmp/nvl72-edit')
from repair import normalize,rgb
R=[]
def move(oid,x,y,w,h,intrinsic=3000000/12700):
 R.append({'updatePageElementTransform':{'objectId':oid,'applyMode':'ABSOLUTE','transform':{'scaleX':w/intrinsic,'scaleY':h/intrinsic,'translateX':x,'translateY':y,'unit':'PT'}}})
def line(k,x1,y1,x2,y2):
 R.append({'updatePageElementTransform':{'objectId':f'transient_line_9_{k}','applyMode':'ABSOLUTE','transform':{'scaleX':x2-x1,'scaleY':y2-y1,'translateX':x1,'translateY':y1,'unit':'PT'}}})
def find(n,start):
 req=json.load(open(f'/tmp/nvl72-edit/requests-{n}.json'))
 return next(x['insertText']['objectId'] for x in req if 'insertText'in x and x['insertText']['text'].startswith(start))
def update(oid,text,size):
 val,spans=normalize(text)
 R.extend([{'deleteText':{'objectId':oid,'textRange':{'type':'ALL'}}},{'insertText':{'objectId':oid,'text':val}},{'updateTextStyle':{'objectId':oid,'textRange':{'type':'ALL'},'style':{'baselineOffset':'NONE','fontSize':{'magnitude':size,'unit':'PT'}},'fields':'baselineOffset,fontSize'}}])
 for a,b,off in spans:R.append({'updateTextStyle':{'objectId':oid,'textRange':{'type':'FIXED_RANGE','startIndex':a,'endIndex':b},'style':{'baselineOffset':off},'fields':'baselineOffset'}})
for k,x,w in [(144,28,190),(145,247,205),(143,481,211)]:move(f'hd789d79ddaba76a_1_{k}',x,257,w,56)
line(4,618,229,618,254);line(7,350,247,350,254);line(8,247,285,221,285)
line(9,587,313,587,324);line(10,587,324,123,324);line(11,123,324,123,313)
line(12,692,285,705,285);line(13,705,285,705,152)
move('hd789d79ddaba76a_1_173',170,326,475,14)
move('hd789d79ddaba76a_1_153',28,122,664,19)
R.append({'updateShapeProperties':{'objectId':'hd789d79ddaba76a_1_185','shapeProperties':{'shapeBackgroundFill':{'solidFill':{'color':{'rgbColor':rgb('#ffffff')},'alpha':0}}},'fields':'shapeBackgroundFill.solidFill'}})
update('hd789d79ddaba76a_1_141','A.4  Pump / network\nSolve ṁ, qᵣ, Δpₚ\nṁᵈ → next speed n',12)
update(find(16,'b = '),'b = (p₀ − p_{rated})/q_{rated}²;   r = maxᵢ[ṁᵈᵢ / max(ṁᵢ,10⁻¹⁰)]',16)
update(find(18,'Eₚ = '),'Eₚ = Δt Σ_{j=1}^{N} Pₚʲ / (3.6 × 10⁶);   E_aux = Δt Σ_{j=1}^{N} P_auxʲ / (3.6 × 10⁶)',15)
update(find(18,'E in kWh'),'E in kWh; P in W; Δt in s. Right-endpoint sum excludes j = 0.\nP̄ = (Δt/t_f)Σ_{j=1}^{N} Pʲ; t_f = NΔt.',12)
update(find(18,'Pᵥʲ = '),'Pᵥʲ = Σ_{i∈controlled} [P_run if moving; P_hold otherwise] + P_elec',16)
update(find(14,'Lᵢ = '),'Lᵢ = Sᵢ(ṁ) + Bᵢ(ṁᵢ, uᵢ) + Rᵢʰ(ṁ);   ṁₕ,ⱼ = Σ_{i≥j} ṁᵢ',17)
update('transient_score_definitions','P_ref = max(fixed pump W, 1); H_ref = max(fixed peak kPa, 1). Fixed weights and travel-based cycles: see notes.',9)
move('transient_score_definitions',32,220,656,16,intrinsic=1) # native size is 656 x 16; use exact identity below
R[-1]['updatePageElementTransform']['transform'].update(scaleX=1,scaleY=1)
for label,x in [('Selection constraints',32),('Selected design and goal',373)]:move(find(19,label),x,240,315,21)
for label,x in [('Connected Tₛ',32),('Compare dynamic',373)]:move(find(19,label),x,264,315,62)
json.dump(R,open('/tmp/nvl72-edit/tweaks.json','w'),ensure_ascii=False)
print('tweak requests',len(R))
