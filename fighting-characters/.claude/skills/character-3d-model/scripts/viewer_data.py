"""Blender, called by viewer.py: what the GLB cannot carry. on the model .blend: two-tone colours, outline widths, face light.
on a clip .blend: the motion alone, as a rig-only GLB. a punching bag (fight-anim/bag.py) goes into a second GLB with its own mesh, <out>.bag.glb"""
import bpy, json, os, sys
import numpy as np
mode, out = sys.argv[-2:]; rig = bpy.data.objects['Rig']
if mode == 'clip':
    if bpy.context.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT'); rig.hide_set(False); rig.hide_viewport = False; rig.select_set(True); bpy.context.view_layer.objects.active = rig
    for o in bpy.data.objects:
        if o.type == 'MESH': o.hide_viewport = True
    bpy.context.scene.frame_end = max(bpy.context.scene.frame_end, round(rig.animation_data.action.frame_range[1]))      # a loop keeps its first pose one frame past the end: without it the seam skips a frame
    GLB = dict(export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='ACTIVE_ACTIONS', export_yup=True, export_frame_range=True, export_anim_slide_to_zero=True); bpy.ops.export_scene.gltf(filepath=out, **GLB)
    if 'Sack_Rig' in bpy.data.objects:
        bpy.ops.object.select_all(action='DESELECT')
        for n in ('Sack_Rig', 'Opponent_Rig', 'Sack', 'Sack_Straps', 'Bag_Legs'): o = bpy.data.objects[n]; o.hide_viewport = False; o.hide_set(False); o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=out + '.bag.glb', export_def_bones=True, export_image_format='NONE', export_texcoords=False, export_morph_normal=True, **GLB)
    if 'blows' in bpy.context.scene:      # bag.py: the viewer draws ink and moves the camera from this. seconds, and the axes of the GLB
        fps = bpy.context.scene.render.fps; B = json.loads(bpy.context.scene['blows'])
        json.dump([dict(t=(b['frame'] - 1) / fps, from_=(b['first'] - 1) / fps, level=b['level'], stop=b['stop'], slow=b['slow'], land=[(f - 1) / fps for f in b.get('land', [])], path=[[x, z, -y] for x, y, z in b['path']]) for b in B], open(out + '.blows.json', 'w'))
    A = rig.animation_data.action; go = A['speed'] if 'speed' in A else [round(x, 4) for x in A['travel']] if 'travel' in A else None      # build_run.py, build_run_ends.py: metres per second, or metres gone at each frame
    if go: json.dump(go, open(out + '.travel.json', 'w'))
    for k in ('intro', 'win'):      # build_intro.py, build_win.py
        if k in rig.animation_data.action: open(out + '.scene.json', 'w', encoding='utf-8').write(rig.animation_data.action[k])      # when the cigarette, the flame, the smoke and her line come. frames, the axes of Blender
    print('clip', rig.animation_data.action.name)
else:
    lined = []; hx = lambda c: '#' + ''.join('%02X' % round(255 * (12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055)) for x in c[:3]); mats, line = {}, {}
    for m in bpy.data.materials:
        g = m.node_tree and next((n for n in m.node_tree.nodes if n.type == 'GROUP' and n.node_tree.name == 'Toon_Light'), None); mx = m.node_tree and next((n for n in m.node_tree.nodes if n.type == 'MIX'), None)
        if g and mx: a, b = [s for s in mx.inputs if s.type == 'RGBA']; mats[m.name] = dict(shade=hx(a.default_value), light=hx(b.default_value), t=g.inputs[0].default_value)
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.parent == rig and 'Outline' in o.modifiers: line[o.name] = o.modifiers['Outline'].thickness; o.modifiers['Outline'].show_viewport = False
    for o in bpy.data.objects:      # linings are drawn from the inside only, or thin cloth lets them flicker through
        m = o.modifiers.get('Cloth') if o.type == 'MESH' and o.parent == rig else None
        if m and m.material_offset: mats[o.data.materials[m.material_offset].name]['inner'] = 1; lined.append(o.name)
    d = next(n for n in bpy.data.node_groups['Toon_Light'].nodes if n.name == 'Light_Direction').inputs[1].default_value
    sh = next(i for i in bpy.data.images if i.name.startswith('body_shade')); sh.filepath_raw = os.path.join(out, 'shade.png'); sh.file_format = 'PNG'; sh.save()
    b = bpy.data.objects['Body']; w = b.data.attributes.new('ink_width', 'FLOAT', 'POINT'); gi = b.vertex_groups['Outline_Width'].index
    for v in b.data.vertices: w.data[v.index].value = next((g.weight for g in v.groups if g.group == gi), 1)
    rig.data.pose_position = 'REST'; bpy.context.view_layer.update(); e = b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; n = len(e.vertices); q = {}
    for k, a, s in (('co', e.vertices, 'co'), ('face', e.attributes['face_light'].data, 'value'), ('ink', e.attributes['ink_width'].data, 'value')): z = np.empty(n * (3 if k == 'co' else 1), np.float32); a.foreach_get(s, z); q[k] = z
    np.savez(os.path.join(out, 'body.npz'), **q); json.dump(dict(views={o.name: o['view'] for o in bpy.data.objects if o.get('view')}, mats=mats, line=line, lined=lined, ink=mats['Outline']['light'], sun=[d[0], d[2], -d[1]]), open(os.path.join(out, 'toon.json'), 'w'))
    print('viewer data', len(mats), 'materials,', len(line), 'outlined parts,', n, 'body vertices')
