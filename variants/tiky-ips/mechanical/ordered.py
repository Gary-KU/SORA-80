from pathlib import Path
import cadquery as cq, numpy as np,json,base64,hashlib
out=Path(__file__).resolve().parent
s=cq.Assembly.importStep(str(out/"SORA80_IPS_Tails.step"))
groups=['01_Front_shell','02_Key_speaker_seal','03_IPS_display','04_Tiky_adapter','05_FFC40','06_Mainboard','07_Rear_shell','08_Qi_receiver','09_Insulating_carrier','10_Battery_NTC','11_Mic_seal','12_Wire_envelopes','13_Screws','14_Foot']
def group(n):
 if n=='01_Face':return 0
 if n in ('03_Key','Acoustic_seal','Speaker'):return 1
 if n in ('Panel_body','Display','Frame','Panel_bond'):return 2
 if n in ('J1','Adapter') or n.startswith(('Tiky_','Adapter_bond','Native_')):return 3
 if n=='FFC40':return 4
 if n=='02_Back':return 6
 if n=='QI':return 7
 if n=='04_Carrier':return 8
 if n in ('Cell','NTC_10K','TS2_100k'):return 9
 if n=='Mic_seal':return 10
 if n in ('NTC_pair','J3_1_wire','J3_2_wire'):return 11
 if n.startswith('Fix_'):return 12
 if n=='05_Foot':return 13
 return 5
root=cq.Assembly(name='SORA80_Tiky_IPS')
sub=[cq.Assembly(name=g)for g in groups]
meta={}; meshes=[];total=0
for sh,n,loc,color in sorted(s,key=lambda it: {'Fix_1':1,'Fix_3':2,'Fix_2':3,'Fix_4':4}.get(it[1].split('/')[-1],0)):
 k=n.split('/')[-1]
 sh=sh.moved(loc)
 g=group(k)
 if k.startswith("Native_"):assert sh.isValid() and len(sh.Solids())==1
 assert k not in meta
 key=('0'+str([1,3,2,4].index(int(k[-1]))+1)+'_'+k)if g==12 else k
 sub[g].add(sh,name=key,color=color)
 meta[k]=[g,sh.Volume(),list(sh.Center().toTuple())]
 verts,faces=sh.tessellate(.016,.115)
 a=np.rint(np.array([v.toTuple()for v in verts])*500).astype('<i2')
 b=np.array(faces,dtype='<u2' if len(a)<65536 else '<u4')
 total+=len(b)
 enc=lambda a:base64.b64encode(a.tobytes()).decode()
 meshes.append([g,k,enc(a),enc(b),len(a),[round(x,3)for x in color.toTuple()[:3]]])
print(len(meta),total,flush=True)
assert len(meta)==112
if __import__('os').getenv('SORA_MESH'):Path(__import__('os').environ['SORA_MESH']).write_text(json.dumps(meshes,separators=(',',':')))
for i in sub:root.add(i)
file=out/'SORA80_IPS_Ordered.step'
root.export(str(file))
re=cq.Assembly.importStep(str(file))
seen=set()
for sh,n,loc,color in re:
 k=n.split('/')[-1]
 if '_Fix_' in k:k=k[3:]
 g,vol,center=meta[k]
 assert groups[g] in n and k not in seen
 a=sh.moved(loc)
 assert abs(a.Volume()-vol)<.005 and np.linalg.norm(np.array(a.Center().toTuple())-center)<1e-4,(k,a.Volume(),vol)
 seen.add(k)
assert len(seen)==112
(out/'ordered-check.txt').write_text('STEP readback verified. 14 groups / 112 named bodies. Individual volume delta < 0.005 mm3 and centre of mass displacement < 0.0001 mm relative to SORA80_IPS_Tails.step. Static placements only.\n'+'\n'.join(g+': '+', '.join(k for k,v in meta.items() if v[0]==i) for i,g in enumerate(groups))+'\n','utf8')
print('OK',file)
