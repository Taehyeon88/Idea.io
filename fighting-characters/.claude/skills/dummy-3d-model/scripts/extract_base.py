"""Blender: official base mesh -> s1.npz (coords, face sets, rig, weights) and uv.npz. character independent"""
import bpy,numpy as np
from mathutils import Vector
SRC='GEO-body_female_realistic'
b=bpy.data.objects[SRC]
for o in list(bpy.data.objects):
    if o is not b: bpy.data.objects.remove(o)
sc=bpy.context.scene
if b.name not in sc.collection.all_objects: sc.collection.objects.link(b)
b.hide_set(False); b.hide_render=False; b.hide_viewport=False; b.asset_clear()
b.modifiers.clear(); b.location=(0,0,0); me=b.data      # drop Multires: the 10k cage is what we sculpt
if me.shape_keys: b.shape_key_clear()
bpy.context.view_layer.objects.active=b; b.select_set(True)
# the source UVs are spread over UDIM tiles -> pack into one 0-1 square
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True,margin=.006,udim_source='CLOSEST_UDIM'); bpy.ops.object.mode_set(mode='OBJECT')
u=np.zeros(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',u); u=u.reshape(-1,2); u-=np.floor(u.min(0)); assert u.max()<=1.001,'uv not packed'
np.savez('uv.npz',uv=u)
def nn(a,b):
    r=np.empty(len(a),int)
    for i in range(0,len(a),500): r[i:i+500]=((a[i:i+500,None]-b[None])**2).sum(2).argmin(1)
    return r
co=np.array([v.co for v in me.vertices]); fs=np.array([d.value for d in me.attributes['.sculpt_face_set'].data])
# symmetrise (topology is mirrored, tiny coordinate noise)
m=nn(co*[-1,1,1],co); co=(co+co[m]*[-1,1,1])/2
print('sym',np.abs(co[m]*[-1,1,1]-co).max(), (m[m]==np.arange(len(m))).mean())
me.vertices.foreach_set('co',co.ravel()); me.update()
vs={s:set() for s in np.unique(fs)}
for p,s in zip(me.polygons,fs): vs[s].update(p.vertices)
def J(a,c): p=co[list(vs[a]&vs[c])]; return (p.min(0)+p.max(0))/2
wri=J(12,9); 
B={}
def bone(n,h,t,par,conn=True): B[n]=(np.array(h,float),np.array(t,float),par,conn)
S=[(0,.0,.86),(0,-.030,.95),(0,-.040,1.05),(0,-.015,1.20),(0,.012,1.36),(0,-.022,1.455),(0,-.022,1.641)]
for i,n in enumerate(['hips','spine','chest','upper_chest','neck','head']): bone(n,S[i],S[i+1],['hips','spine','chest','upper_chest','neck'][i-1] if i else None)
sh=np.array([.150,.012,1.325]); el=J(21,12)+[0,.002,0]
bone('clavicle',(.016,-.04,1.355),sh,'upper_chest',False)
bone('upper_arm',sh,el,'clavicle'); bone('forearm',el,wri,'upper_arm')
mid=J(9,72); bone('hand',wri,mid+(wri-mid)*.12,'forearm')
def tip(s): c=co[list(vs[s])]; d=co[list(vs[s])].mean(0); return d
for n,ids,tp in [('index',(76,77,78),79),('middle',(72,73,74),75),('ring',(68,69,70),71),('pinky',(64,65,66),67)]:
    j1,j2,j3=J(9,ids[0]),J(ids[0],ids[1]),J(ids[1],ids[2])
    c=co[list(vs[ids[2]])]; d=j3-j2; d/=np.linalg.norm(d); t=j3+d*((c-j3)@d).max()
    a=j1-j2; a/=np.linalg.norm(a); mc=j1+a*.009+ (wri-j1)/np.linalg.norm(wri-j1)*.006
    bone(n+'_1',mc,j2,'hand',False); bone(n+'_2',j2,j3,n+'_1'); bone(n+'_3',j3,t,n+'_2')
t2,t3=J(80,81),J(81,82); c=co[list(vs[82])]; d=t3-t2; d/=np.linalg.norm(d)
bone('thumb_1',(.338,-.045,.846),t2,'hand',False); bone('thumb_2',t2,t3,'thumb_1'); bone('thumb_3',t3,t3+d*((c-t3)@d).max(),'thumb_2')
bone('thigh',(.088,-.002,.83),(.106,.012,.462),'hips',False); bone('shin',(.106,.012,.462),(.125,.052,.075),'thigh')
bone('foot',(.125,.052,.075),(.152,-.075,.018),'shin'); bone('toes',(.152,-.075,.018),(.166,-.132,.012),'foot')
pn=np.cross(J(9,64)-J(9,76),mid-wri); pn/=np.linalg.norm(pn)
full={}
for n,(h,t,p,c) in B.items():
    if h[0]==0 and t[0]==0: full[n]=(h,t,p,c); continue
    for s,sg in (('.L',1),('.R',-1)):
        q=(p+s) if p in B and not(B[p][0][0]==0 and B[p][1][0]==0) else p
        full[n+s]=(h*[sg,1,1],t*[sg,1,1],q,c)
arm=bpy.data.objects.new('Rig',bpy.data.armatures.new('Rig')); bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT')
for n,(h,t,p,c) in full.items():
    e=arm.data.edit_bones.new(n); e.head=h; e.tail=t
    if p: e.parent=arm.data.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT'); b.select_set(True); arm.select_set(True)
print(bpy.ops.object.parent_set(type='ARMATURE_AUTO'))
names=list(full); W=np.zeros((len(co),len(names))); gi={g.index:names.index(g.name) for g in b.vertex_groups}
for v in me.vertices:
    for g in v.groups: W[v.index,gi[g.group]]=g.weight
print('unweighted',(W.sum(1)<.01).sum())
W/=np.maximum(W.sum(1,keepdims=True),1e-9)
mb=[names.index(n[:-2]+('.R' if n.endswith('.L') else '.L')) if n[-2]=='.' else i for i,n in enumerate(names)]
W=(W+W[m][:,mb])/2
np.savez('s1.npz',co=co,fs=fs,W=W,mir=m,names=names,head=np.array([full[n][0] for n in names]),tail=np.array([full[n][1] for n in names]),
 parent=[full[n][2] or '' for n in names],conn=[full[n][3] for n in names],pn=pn,
 faces=np.array([list(p.vertices)+[-1]*(4-len(p.vertices)) for p in me.polygons]))
