"""blender -b <clip.blend> -P swapm.py -- <new model.blend> <out.blend>   겉모습과 머리 뼈 자리만 새 모델로 바꾼다. 키, 상대, 카메라는 그대로"""
import bpy,sys
from pathlib import Path
src,out=(str(Path(x).resolve()) for x in sys.argv[-2:]);D=bpy.data;rig=D.objects['Rig'];sc=bpy.context.scene;act=rig.animation_data.action
for o in D.objects:   # 상대가 쓰는 재질, 메시와 섞이지 않게
    pass
coll={o.name:[c.name for c in o.users_collection] for o in D.objects};old=[o for o in D.objects if o.type=='MESH' and o.parent==rig and not o.name.startswith('WGT')]
vis={o.name:(o.hide_viewport,o.hide_render) for o in old}
mats={m for o in old for m in o.data.materials if m}
for o in old: D.objects.remove(o)
for _ in range(3): D.orphans_purge(do_recursive=True)
left={m.name for m in D.materials}|{g.name for g in D.node_groups}|{i.name for i in D.images}
with D.libraries.load(src) as (a,b): b.objects=[n for n in a.objects if not n.startswith('WGT')]
new=[o for o in b.objects if o];nr=next(o for o in new if o.type=='ARMATURE')
for c in ('Hair','Coat','Clothes','Props'):
    assert c in D.collections,c
where={}
with D.libraries.load(src) as (a,b): b.collections=[c for c in a.collections]
for c in b.collections:
    for o in c.objects: where.setdefault(o.name.split('.0')[0] if o.name[-4:-3]=='.' else o.name,c.name.split('.')[0])
# bones
sc.collection.objects.link(nr) if nr.name not in sc.collection.objects else None
P={b.name:(b.matrix_local.copy(),b.length) for b in nr.data.bones};move=[b.name for b in rig.data.bones if b.name in P and ((b.matrix_local.translation-P[b.name][0].translation).length>1e-5 or max(abs(x-y) for r,s in zip(b.matrix_local,P[b.name][0]) for x,y in zip(r,s))>1e-4)]
print('BONES changed',move,'missing',[b.name for b in rig.data.bones if b.name not in P],[n for n in P if n not in rig.data.bones])
hide=rig.hide_viewport;rig.hide_viewport=False;h2=rig.hide_get();rig.hide_set(False);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
for n in move: e=rig.data.edit_bones[n];e.matrix=P[n][0];e.length=P[n][1]
bpy.ops.object.mode_set(mode='OBJECT');rig.hide_viewport=hide;rig.hide_set(h2)
ms=[o for o in new if o.type=='MESH']
bpy.data.objects.remove(nr)
for c in list(D.collections):
    if c not in list(sc.collection.children_recursive) and c.name[-4:-3]=='.': D.collections.remove(c)
for o in ms:
    for c in list(o.users_collection): c.objects.unlink(o)
    t=D.collections.get(where.get(o.name,''),None) or D.collections[coll[o.name][0]] if o.name in coll or where.get(o.name) else None
    (t or sc.collection).objects.link(o);o.parent=rig
    for m in o.modifiers:
        if m.type=='ARMATURE': m.object=rig
for _ in range(3): D.orphans_purge(do_recursive=True)
for g in (D.materials,D.node_groups,D.images,D.meshes):
    for x in list(g):
        b=x.name[:-4]
        if x.name[-4:-3]=='.' and x.name[-3:].isdigit() and b in g: g[b].name='Opponent_'+b; x.name=b      # 상대가 쓰던 것에 이름을 양보받는다
print('PARTS',len(ms),'old',len(old),'dup',[x.name for g in (D.materials,D.node_groups,D.images,D.objects,D.meshes) for x in g if x.name[-4:-3]=='.' and x.name[-3:].isdigit()],'colls',{o.name:o.users_collection[0].name for o in ms if o.name in coll and coll[o.name]!=[c.name for c in o.users_collection]},'acts',[a.name for a in D.actions],'noact',rig.animation_data.action==act)
bpy.ops.wm.save_as_mainfile(filepath=out,compress=True)
