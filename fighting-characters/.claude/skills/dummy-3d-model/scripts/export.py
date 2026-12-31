"""save the .blend with IK, then strip the controls and write game-ready GLB and FBX"""
import bpy,sys,os
out,prefix=sys.argv[-2:]; sc=bpy.context.scene
for im in bpy.data.images:
    if im.name.startswith('body_color'): im.name='body_color'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out,prefix+'.blend'),compress=True)
# drop the IK controls: poses are also keyed on the deform bones, so the game rig stays plain FK
arm=bpy.data.objects['Rig']
for p in arm.pose.bones:
    if p.name.startswith('hem.'): continue      # follows the foot, not a control: its turn must reach the exported poses
    for c in list(p.constraints): c.driver_remove('influence'); p.constraints.remove(c)
    p.custom_shape=None
ctl=[b.name for b in arm.data.bones if b.name.startswith(('ik_','pole_'))]
for a in bpy.data.actions:
    for l in a.layers:
        for s in l.strips:
            for cb in s.channelbags:
                for fc in list(cb.fcurves):
                    if any(f'"{n}"' in fc.data_path for n in ctl): cb.fcurves.remove(fc)
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='EDIT')
for n in ctl: arm.data.edit_bones.remove(arm.data.edit_bones[n])
bpy.ops.object.mode_set(mode='OBJECT')
for o in list(bpy.data.collections['Rig_Widgets'].objects): bpy.data.objects.remove(o)
# game export: bake subdivision, then rebuild clean <=4-influence weights
import numpy as np
for o in [o for o in sc.objects if o.type=='MESH']:
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
    for m in [m for m in o.modifiers if m.type!='ARMATURE']:
        while o.modifiers[0]!=m: bpy.ops.object.modifier_move_up(modifier=m.name)
        bpy.ops.object.modifier_apply(modifier=m.name)
    for m in o.modifiers: m.use_deform_preserve_volume=False
    o.data.validate()
    if len(o.vertex_groups)<5: continue      # rigid parts already have few influences
    me=o.data; n=len(me.vertices); G=len(o.vertex_groups); W=np.zeros((n,G))
    for v in me.vertices:
        for g in v.groups: W[v.index,g.group]=g.weight
    E=np.array([x.vertices[:] for x in me.edges]); deg=np.bincount(E.ravel(),minlength=n)[:,None]
    bone={g.name:g.index for g in o.vertex_groups}; body=o.name=='Body'
    soft=np.zeros(n)                      # smooth only around shoulders and hips, keep fingers and face crisp
    for k,i in bone.items():
        if k[:-2] in('upper_arm','clavicle','thigh') or k in('upper_chest','chest','hips','spine'): soft+=W[:,i]
    soft=np.clip(soft,0,1)[:,None]
    def lap(W): S=np.zeros_like(W); np.add.at(S,E[:,0],W[E[:,1]]); np.add.at(S,E[:,1],W[E[:,0]]); return S/deg
    def lim(W):
        # soft truncation: subtract the 5th largest weight so influences fade to zero instead of popping
        t=np.sort(W,axis=1)[:,-5][:,None] if G>4 else 0; W=np.maximum(W-t,0); return W/W.sum(1,keepdims=True)
    if body:
        for _ in range(10): W=W+(lap(W)-W)*soft*.6
    W=lim(W); print(o.name,'max influences',(W>1e-5).sum(1).max())
    for g in o.vertex_groups: g.remove(range(n))
    for i,g in enumerate(o.vertex_groups):
        for k in np.where(W[:,i]>1e-5)[0]: g.add([int(k)],float(W[k,i]),'REPLACE')
bpy.ops.export_scene.gltf(filepath=os.path.join(out,prefix+'.glb'),export_format='GLB',export_apply=True,export_animations=True,export_animation_mode='ACTIONS',export_yup=True)
bpy.ops.export_scene.fbx(filepath=os.path.join(out,prefix+'.fbx'),use_mesh_modifiers=True,add_leaf_bones=False,bake_anim=False,path_mode='COPY',embed_textures=True,object_types={'ARMATURE','MESH'})
