"""Blender: hand a finished character to the Unity project, with the drawing information the plain FBX drops.

model:  blender -b --factory-startup <이름>.blend -P export_unity.py -- model <Assets/Characters/이름>
clip:   blender -b --factory-startup <이름>-idle-model.blend -P export_unity.py -- clip <Assets/Characters/이름>
        a clip with a punching bag (fight-anim/bag.py) also leaves bag/<이름>.fbx, the bag with its own motion, and bag/<이름>.json, when and where it is hit
        a clip listed in marks.json next to the .blend leaves marks/<이름>.json: dust, blocks and sounds (the same table the browser view reads)
        the entrance, the victory and the stance leave scenes/<이름>.json (export_scene.py). run make_words.py after a line has changed

vertex colour  R = light bias (.5 normal, 1 always lit, 0 always shaded), G = outline width / 8 mm, B = 1 on drawn lines
an optional 'shade_bias' point attribute moves the shadow edge of any part (-1.9 .. 1.9, larger = lighter)
look.json in the target folder is written by hand and says how the colours differ from the Blender file"""
import bpy, json, os, runpy, sys, tempfile
from pathlib import Path
from mathutils import Vector
import numpy as np
sys.dont_write_bytecode = True; mode, out = sys.argv[-2:]; out = Path(out).resolve(); rig = bpy.data.objects['Rig']; ROOT = Path(__file__).resolve().parents[2]; MAXW = .008
FBX = dict(use_selection=True, add_leaf_bones=False, use_armature_deform_only=True, apply_scale_options='FBX_SCALE_ALL', use_mesh_modifiers=True, mesh_smooth_type='OFF', colors_type='LINEAR', prioritize_active_color=True)
name = bpy.path.basename(bpy.data.filepath).removesuffix('.blend')
if bpy.context.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')


def pick(*obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.hide_set(False); o.hide_viewport = False; o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


if mode == 'clip':
    a = rig.animation_data.action; sc = bpy.context.scene; loop = 'idle' in name; end = json.loads(a.get('clock', '{}')).get('last') or int(round(a.frame_range[1])); sc.frame_start, sc.frame_end = 1, end
    for o in bpy.data.objects:
        if o.type == 'MESH': o.hide_viewport = True
    pick(rig); f = out / f'{name.removesuffix("-model")}.fbx'
    bpy.ops.export_scene.fbx(filepath=str(f), **{**FBX, 'object_types': {'ARMATURE'}}, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0)
    print('CLIP', f.name, end, 'frames', sc.render.fps, 'fps')
    unity = lambda p: dict(x=round(-p[0], 4), y=round(p[2], 4), z=round(-p[1], 4)); fps = sc.render.fps
    table = Path(bpy.data.filepath).parent / 'marks.json'; key = f.stem.removeprefix('torami-rei-') if f.stem.startswith('torami-rei-') else f.stem; L = json.loads(table.read_text(encoding='utf-8')).get(key) if table.exists() else None
    if L:
        act = rig.animation_data.action; go = [round(x, 4) for x in act['travel']] if 'travel' in act else [round(act['speed'] * i / fps, 4) for i in range(end + 2)] if 'speed' in act else []; spots = []
        for i, m in enumerate(L):
            sc.frame_set(m['frame']); H = [rig.matrix_world @ rig.pose.bones[b].head for b in m.get('at', [])]; c = sum(H, Vector()) / len(H) if H else Vector()
            if m['kind'] == 'dust': c.z = 0
            if m['kind'] == 'block': c.y -= .05
            spots.append(dict(time=(m['frame'] - 1) / fps, kind=m['kind'], at=unity(c), back=m.get('way') == 'back', size=m.get('size', 0), shake=m.get('shake', 0), stop=m.get('stop', 4), seed=i + (len(key) * 7 if m['kind'] == 'dust' else 3), sound=m.get('sound', ''), volume=m.get('volume', 0), man=m.get('man', False)))
        top = []
        for i in range(1, end + 1): sc.frame_set(i); top.append((rig.matrix_world @ rig.pose.bones['head'].head).z)
        high = round(max(top) - top[0], 3); high = high if high > .2 else 0      # how far a jump rises, so the camera can step back
        (out / 'marks').mkdir(exist_ok=True); (out / 'marks' / f'{f.stem}.json').write_text(json.dumps(dict(high=high, gone=go, loop='speed' in act, spots=spots), indent=1), encoding='utf-8'); print('MARKS', f.stem, len(spots), 'spots')
    act = rig.animation_data.action; tip = json.loads(look.read_text(encoding='utf-8')).get('smoke_tip') if (look := out / 'look.json').exists() and key == 'idle' else None
    if tip or 'intro' in act or 'win' in act: sys.path.insert(0, str(Path(__file__).resolve().parent)); import export_scene; export_scene.export(rig, out, f.stem, tip)      # the cigarette, the smoke, her line, her man
    if 'Sack_Rig' in bpy.data.objects:
        (out / 'bag').mkdir(exist_ok=True); last = int(round(max(bpy.data.objects[n].animation_data.action.frame_range[1] for n in ('Sack_Rig', 'Opponent_Rig')))); sc.frame_end = last; bag = [bpy.data.objects[n] for n in ('Sack_Rig', 'Opponent_Rig', 'Sack', 'Sack_Straps', 'Bag_Legs')]
        for o in bag[2:]:      # no outline, as in the browser
            me = o.data
            for c in list(me.color_attributes): me.color_attributes.remove(c)
            c = me.color_attributes.new('Ink', 'FLOAT_COLOR', 'CORNER'); c.data.foreach_set('color', np.tile(np.array([.5, 0, 0, 1], np.float32), len(me.loops))); me.color_attributes.active_color = c
        pick(*bag); f = out / 'bag' / f.name
        bpy.ops.export_scene.fbx(filepath=str(f), **{**FBX, 'object_types': {'ARMATURE', 'MESH'}}, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0, path_mode='STRIP')
        far = 0.; S = bpy.data.objects['Sack_Rig']
        for i in range(1, last + 1, 3): sc.frame_set(i); far = max(far, *(-(S.matrix_world @ S.pose.bones[b].head).y for b in ('sack_0', 'sack_7')))
        blows = [dict(name=b['name'], time=(b['frame'] - 1) / fps, first=(b['first'] - 1) / fps, level=b['level'], stop=b['stop'], slow=b['slow'], land=[(x - 1) / fps for x in b.get('land', [])], path=[unity(p) for p in b['path']]) for b in json.loads(sc.get('blows', '[]'))]
        f.with_suffix('.json').write_text(json.dumps(dict(far=round(far, 3), blows=blows), indent=1), encoding='utf-8'); print('BAG', f.name, last, 'frames, far', round(far, 2), [(b['name'], round(b['time'], 3), b['level']) for b in blows])
    sys.exit()

# ---------------------------------------------------------------- poses, before the controls go
look = json.loads((out / 'look.json').read_text(encoding='utf-8')); hx = lambda c: '#' + ''.join('%02X' % round(255 * (12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055)) for x in c[:3])
parts = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]; mats, line = {}, {}; views = [dict(name=o.name, view=o['view']) for o in parts if o.get('view')]      # which parts belong to which view
for o in parts: o.hide_viewport = o.hide_render = False
for m in bpy.data.materials:
    g = m.node_tree and next((n for n in m.node_tree.nodes if n.type == 'GROUP' and n.node_tree.name == 'Toon_Light'), None); mx = m.node_tree and next((n for n in m.node_tree.nodes if n.type == 'MIX'), None)
    if g and mx and m.name != 'Outline': a, b = [s for s in mx.inputs if s.type == 'RGBA']; mats[m.name] = dict(name=m.name, light=hx(b.default_value), shade=hx(a.default_value), threshold=round(g.inputs[0].default_value, 4))
d = next(n for n in bpy.data.node_groups['Toon_Light'].nodes if n.name == 'Light_Direction').inputs[1].default_value; sun = dict(x=-d[0], y=d[2], z=-d[1])      # Blender (x, y, z), facing -y  ->  Unity (-x, z, -y), facing +z

# ---------------------------------------------------------------- the two body pictures, in the drawing's exact colours
rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32); src = np.array([rgb(k) for k in look['paint']]); dl, ds = [np.array([rgb(v[i]) for v in look['paint'].values()]) for i in (0, 1)]
im = next(i for i in bpy.data.images if i.name.startswith('body_color')); n = im.size[0]; a = np.empty(n * n * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, 4); ix = np.concatenate([((a[i:i + (1 << 19), None, :3] - src) ** 2).sum(2).argmin(1) for i in range(0, len(a), 1 << 19)])
box = lambda q, r: (lambda c: (c[2 * r + 1:, 2 * r + 1:] - c[:-2 * r - 1, 2 * r + 1:] - c[2 * r + 1:, :-2 * r - 1] + c[:-2 * r - 1, :-2 * r - 1]) / (2 * r + 1) ** 2)(np.pad(np.pad(q.astype(np.float64), r).cumsum(0).cumsum(1), ((1, 0), (1, 0))))
if look.get('drawn'):      # bandage lines: ink them thicker and smoother. blended pixels at any other edge are not lines
    keys = list(look['paint']); j, w = keys.index(look['drawn']), keys.index(look['drawn_on']); dk = keys.index(look['dark']); I = ix.reshape(n, n); near = box(I == w, 6) > .3; q = (a[:, :3].mean(1).reshape(n, n) < look['drawn_dark']) & near & (box((I == dk) & (box(I == w, 1) < .1), 3) < .15); I[(box(I == w, 2) > .15) & near & (I != j)] = w; I[I == j] = w; I[box(box(q, 2), 2) > look['drawn_edge']] = j
    print('picture', n)
for k, t in (('light', dl), ('shade', ds)): b = a.copy(); b[:, :3] = t[ix]; b[:, 3] = 1; q = bpy.data.images.new('u_' + k, n, n); q.pixels.foreach_set(b.ravel()); q.filepath_raw = str(out / f'body_{k}.png'); q.file_format = 'PNG'; q.save()

# ---------------------------------------------------------------- keep per-vertex drawing data through the modifiers
for o in parts:
    k = o.modifiers.get('Outline'); line[o.name] = k.thickness if k else 0; g = o.vertex_groups.get('Outline_Width'); w = o.data.attributes.new('ink_width', 'FLOAT', 'POINT')
    w.data.foreach_set('value', [next((x.weight for x in v.groups if g and x.group == g.index), 1.) for v in o.data.vertices])
    if o.name == 'Body':
        hd = o.vertex_groups['head'].index; w = o.data.attributes.new('head_w', 'FLOAT', 'POINT'); w.data.foreach_set('value', [next((x.weight for x in v.groups if x.group == hd), 0.) for v in o.data.vertices])
    if k: o.modifiers.remove(k)
    if 'Outline' in o.data.materials: o.data.materials.pop(index=o.data.materials.find('Outline'))
    if g: o.vertex_groups.remove(g)
o = bpy.data.objects['Body']; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='Covered'); o.vertex_groups.remove(o.vertex_groups['Covered'])
with tempfile.TemporaryDirectory() as t: argv = sys.argv; sys.argv = ['', t, 'x']; runpy.run_path(str(ROOT / '.claude/skills/dummy-3d-model/scripts/export.py')); sys.argv = argv      # bakes modifiers, cleans weights to 4 influences

lin = look.get('linings', {}); wide = look.get('line_scale', {}); extra = look.get('line_width', {})
for o in parts:
    me = o.data; nl = len(me.loops); vi = np.empty(nl, int); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    get = lambda k: (lambda z: (me.attributes[k].data.foreach_get('value', z), z)[1])(np.empty(len(me.vertices))); R = np.full(nl, .5); G = get('ink_width')[vi] * extra.get(o.name, line[o.name] * wide.get(o.name, wide['*'])) / MAXW; mi = np.concatenate([[p.material_index] * p.loop_total for p in me.polygons]); mn = [m.name for m in me.materials]
    if o.name == 'Body':
        f = get('face_light'); r = np.where(f < -.5, 0, .5 + .5 * np.clip(get('head_w') * 1.5 - .25, 0, 1)); e = np.array([x.vertices[:] for x in me.edges]); dg = np.maximum(np.bincount(e.ravel(), minlength=len(r)), 1)
        for _ in range(look.get('face_smooth', 6)): r = .5 * r + .5 * (np.bincount(e[:, 0], r[e[:, 1]], len(r)) + np.bincount(e[:, 1], r[e[:, 0]], len(r))) / dg      # a soft field gives a clean shadow edge
        R = r[vi]
    if 'shade_bias' in me.attributes: R = .5 + np.clip(get('shade_bias')[vi], -1.9, 1.9) / 4      # painted correction, added to the light. still answers to it
    for i, m in enumerate(mn):
        if m in lin.get(o.name, {}): s = lin[o.name][m]; p = co[vi]; q = np.clip(.5 + (s['z'] + s['slope'] * p[:, 0] - p[:, 2]) / s['soft'], 0, 1); R = np.where(mi == i, q, R)
    B = np.isin(mi, [i for i, m in enumerate(mn) if m in ('Lines', 'Edge_Line')]) * 1.; G = np.where(np.isin(mi, [i for i, m in enumerate(mn) if m == 'Edge_Line']), 0, G)
    for c in list(me.color_attributes): me.color_attributes.remove(c)
    c = me.color_attributes.new('Ink', 'FLOAT_COLOR', 'CORNER'); c.data.foreach_set('color', np.stack([R, np.clip(G, 0, 1), B, np.ones(nl)], 1).astype(np.float32).ravel()); me.color_attributes.active_color = c
json.dump(dict(sun=sun, body='Body', materials=list(mats.values()), views=views), open(out / 'toon.json', 'w', encoding='utf-8'), indent=1)
pick(rig, *parts); rig.animation_data.action = None; rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
bpy.ops.export_scene.fbx(filepath=str(out / f'{name}.fbx'), **FBX, object_types={'ARMATURE', 'MESH'}, bake_anim=False, path_mode='STRIP')
rig.data.pose_position = 'POSE'; pick(rig); rig.animation_data_create()
for a in [a for a in bpy.data.actions if a.name[:2].isdigit()]:
    rig.animation_data.action = a; rig.animation_data.action_slot = a.slots[0]; bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 2
    bpy.ops.export_scene.fbx(filepath=str(out / 'poses' / f'{a.name[3:]}.fbx'), **{**FBX, 'object_types': {'ARMATURE'}}, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_simplify_factor=0)
print('MODEL', len(parts), 'parts', len(mats), 'materials')
