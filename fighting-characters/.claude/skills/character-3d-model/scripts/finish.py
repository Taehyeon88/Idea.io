"""Blender, on character.blend: check it, save the .blend, export GLB/FBX without the drawing tricks, re-import the GLB"""
import bpy, os, sys, runpy, math
from pathlib import Path
sys.dont_write_bytecode = True; out, prefix = sys.argv[-2:]; sc = bpy.context.scene; rig = bpy.data.objects['Rig']; bad = []


def ok(c, m):
    print(('  ok    ' if c else '  FAIL  ') + m)
    if not c: bad.append(m)


parts = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]; bones = {b.name for b in rig.data.bones if b.use_deform}; swing = {b.name for c in ('Swing', 'Helper') if c in rig.data.collections for b in rig.data.collections[c].bones}
for o in parts:
    names = {g.index: g.name for g in o.vertex_groups}; w = [[g.weight for g in v.groups if names[g.group] in bones and g.weight > 0] for v in o.data.vertices]
    ok(max(map(len, w)) <= 4 and all(abs(sum(x) - 1) < .03 for x in w), f'{o.name}: at most 4 influences, weights sum to 1')
ok(len(bones - swing) == 54, f'54 body bones + {len(swing)} swing and helper bones'); ok(all(o.users_collection for o in parts), f'{len(parts)} separate parts')
for s in [s for w in bpy.data.screens for a in w.areas if a.type == 'VIEW_3D' for s in a.spaces if s.type == 'VIEW_3D']:      # opens on her right side, the side the game shows
    r = s.region_3d; r.view_perspective = 'ORTHO'; r.view_rotation = (.5, .5, -.5, -.5); r.view_location = (0, 0, .9); r.view_distance = 3.2
import drape; drape.look(-90)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, prefix + '.blend'), compress=True)
want = {o.name for o in parts if o.get('view') not in ('side', 'face_side', 'profile')}; sides = {o.name for o in parts} - want
for o in parts: o.hide_viewport = o.hide_render = False      # hidden parts cannot be baked
# engines draw their own cel shading and outlines: hand over plain light colours, no hull
for o in parts:
    if 'Outline' in o.modifiers: o.modifiers.remove(o.modifiers['Outline'])
    if 'Outline' in o.data.materials: o.data.materials.pop(index=o.data.materials.find('Outline'))
    if 'Outline_Width' in o.vertex_groups: o.vertex_groups.remove(o.vertex_groups['Outline_Width'])
for m in {s.material for o in parts for s in o.material_slots if s.material}:
    t = m.node_tree; im = t.nodes.active.image if t.nodes.active and t.nodes.active.type == 'TEX_IMAGE' else None; c = m.diffuse_color[:]; t.nodes.clear(); b, o = t.nodes.new('ShaderNodeBsdfPrincipled'), t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(b.outputs[0], o.inputs[0])
    b.inputs['Base Color'].default_value = c; b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0
    if im: q = t.nodes.new('ShaderNodeTexImage'); q.image = im; t.links.new(q.outputs[0], b.inputs['Base Color'])
for n in ('Covered',):      # apply the hidden-body mask, then forget its group so weight clean-up only sees bones
    o = bpy.data.objects['Body']; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=n); o.vertex_groups.remove(o.vertex_groups[n])
tmp = os.getcwd(); sys.argv = [*sys.argv[:-2], tmp, prefix]; runpy.run_path(str(Path(__file__).resolve().parents[2] / 'dummy-3d-model/scripts/export.py'))
import shutil
shutil.copy(f'{prefix}.glb', 'viewer.glb')      # every part, for viewer.py. the general files get one set only, or two coats would overlap
if sides:
    for n in sides: bpy.data.objects.remove(bpy.data.objects[n])
    bpy.ops.export_scene.gltf(filepath=os.path.join(tmp, prefix + '.glb'), export_format='GLB', export_apply=True, export_animations=True, export_animation_mode='ACTIONS', export_yup=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(tmp, prefix + '.fbx'), use_mesh_modifiers=True, add_leaf_bones=False, bake_anim=False, path_mode='COPY', embed_textures=True, object_types={'ARMATURE', 'MESH'})
for e in ('glb', 'fbx'): shutil.copy(f'{prefix}.{e}', out)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.join(out, prefix + '.glb')); arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); ms = [o for o in bpy.data.objects if o.type == 'MESH' and o.users_scene and o.name != 'Icosphere']
got = {o.name for o in ms}; ok(want <= got and not sides & got, f'glb: {len(want)} parts, {len(sides)} side-view parts left out'); ok(len(arm.data.bones) == 55 + len(swing), f'glb: {len(arm.data.bones)} bones, no IK controls'); ok(len(bpy.data.actions) >= 7, f'glb: {len(bpy.data.actions)} poses'); ok(any(i.size[0] >= 1024 for i in bpy.data.images), 'glb: colour texture embedded')
a = next(a for a in bpy.data.actions if 'Punch' in a.name); ad = arm.animation_data_create(); [ad.nla_tracks.remove(t) for t in list(ad.nla_tracks)]; ad.action = a; ad.action_slot = a.slots[0]; bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
for m in bpy.data.materials:
    t = [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'] if m.node_tree else []
    if t: m.node_tree.nodes.active = t[0]
import rlib; h = (arm.matrix_world @ arm.pose.bones['head'].head).z; rlib.shot(os.path.abspath('v3_glb.png'), (0, -.1, h * .62), h * 1.45, -62, 4, (900, 900), color='TEXTURE')
print('VERIFY', 'PASS' if not bad else 'FAIL')
