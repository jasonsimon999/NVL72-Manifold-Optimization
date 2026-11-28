import json
o=json.load(open('/tmp/nvl72-edit/before.json'));r=[]
for n in [9,13,14,15,16,17,18,19]:
 for e in o['slides'][n-1]['pageElements']:
  if 'line' not in e:continue
  oid=e['objectId'];p=e['line']['lineProperties']
  r += [{'createLine':{'objectId':oid,'lineCategory':'STRAIGHT','elementProperties':{'pageObjectId':o['slides'][n-1]['objectId'],'size':e['size'],'transform':e['transform']}}},{'updateLineProperties':{'objectId':oid,'lineProperties':p,'fields':','.join(p)}}]
def text(k,t,fs=None,xy=None):
 oid=f'hd789d79ddaba76a_1_{k}'
 r.extend([{'deleteText':{'objectId':oid,'textRange':{'type':'ALL'}}},{'insertText':{'objectId':oid,'text':t}},{'updateTextStyle':{'objectId':oid,'textRange':{'type':'ALL'},'style':{'baselineOffset':'NONE','fontSize':{'magnitude':fs or 10,'unit':'PT'}},'fields':'fontSize,baselineOffset'}}])
 if xy:
  x,y,w,h=xy;r.append({'updatePageElementTransform':{'objectId':oid,'applyMode':'ABSOLUTE','transform':{'scaleX':w*12700/3000000,'scaleY':h*12700/3000000,'translateX':x,'translateY':y,'unit':'PT'}}})
text(137,'Pump speed n(t)\n[–]',10)
text(142,'Thermal inputs Θ\nQ(t), Tin, R, Cs, Cf, cp, T₀',9.5)
text(146,'Temperature limits\nTs ≤ 80°C; Tf ≤ 65°C',9)
text(147,'Electrical inputs\nη, valve power',10)
text(149,'Selected design\nScore J [–]\nPump saving [%]',9,(392,332,105,34))
r.append({'updatePageElementsZOrder':{'pageElementObjectIds':['hd789d79ddaba76a_1_149'],'operation':'BRING_TO_FRONT'}})
text(233,'E',10,(533,262,15,14))
text(237,'η, Pv',9,(628,308,36,14))
# Keep feedback label clear of the dashed horizontal segment.
r.append({'updatePageElementTransform':{'objectId':'original_style_9_1','applyMode':'ABSOLUTE','transform':{'scaleX':170*12700/3000000,'scaleY':14*12700/3000000,'translateX':185,'translateY':242,'unit':'PT'}}})
for k in range(0,len(r),50):json.dump(r[k:k+50],open(f'/tmp/nvl72-restyle/fix-{k//50}.json','w'),separators=(',',':'))
print((len(r)+49)//50)
