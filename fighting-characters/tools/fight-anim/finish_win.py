"""blender -b <victory on a character model> -P finish_win.py -- <torami-rei-skill-e-model.blend>     the last step of build_win.py on the real model, after dress_clip.py
0. the sleeves, from the idle beside that file. dress_clip.py is run with `sleeves stand`. tied to the coat they hang a little off the stance she comes from, so they start there and take HOME frames to settle
1. the face. the drawn front face glares: it was made for the fight. CALM lays the brows and the eyes flatter while she turns away, and takes off the bits of the jaw line that lie on her left cheek like scars.
   a shape key on Face_Front, and the same shift in action['win']['calm'] for the viewer
2. the beaten one lies there: the punching bag of bag.py as the blow `fly` has left it. AT: where. the cigarette must come down beside it
action['win']['turn']: from this frame on the clothes drawn for the front are shown. there the two sets differ least
Rei's movement is not touched. it runs once: after a change start again from dress_clip.py"""
import bpy, json, sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[2] / '.claude/skills/character-3d-model/scripts'))
import swing
CALM = (.23, .44)      # how much of the slant goes: eyes, brows
HOME = 30
AT = (.16, -1.60)      # its hips, on the floor of the scene
sc = bpy.context.scene; rig = bpy.data.objects['Rig']; act = rig.animation_data.action; win = json.loads(act['win'])
if 'calm' in win: sys.exit('finish_win.py already ran on this file: start again from dress_clip.py')

# ---- 0. the sleeves ----
names = [b.name for b in rig.pose.bones if b.name.startswith('sleeve_')]; row = []
for f in range(1, HOME + 1): sc.frame_set(f); row.append({n: rig.pose.bones[n].rotation_quaternion.copy() for n in names})
with bpy.data.libraries.load(str(Path(sys.argv[-1]).with_name('torami-rei-idle-model.blend'))) as (a, b): b.actions = [n for n in a.actions if n.startswith('Rei_')]
first = b.actions[0]; swing.use(rig, first); sc.frame_set(1); stance = {n: rig.pose.bones[n].rotation_quaternion.copy() for n in names}; swing.use(rig, act); bpy.data.actions.remove(first)
for f, q in enumerate(row, 1):
    k = (f - 1) / (HOME - 1); k = k * k * (3 - 2 * k)
    for n in names: p = rig.pose.bones[n]; p.rotation_quaternion = stance[n].slerp(q[n], k); p.keyframe_insert('rotation_quaternion', frame=f)

# ---- 1. the face ----
f0 = bpy.data.objects['Face_Front']; me = f0.data
V = [v.co.copy() for v in me.vertices]; S = []; T = []
for n in ('Body', 'Face_Lids'): m = bpy.data.objects[n].data; k = len(S); S += [v.co.copy() for v in m.vertices]; T += [[k + i for i in p.vertices] for p in m.polygons]
skin = BVHTree.FromPolygons(S, T); depth = lambda x, z: (skin.ray_cast(Vector((x, -.4, z)), Vector((0, 1, 0)))[0] or Vector((0, 0, 0))).y
adj = {i: set() for i in range(len(V))}; step = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (x - a) / (b - a))))
for e in me.edges: a, b = e.vertices; adj[a].add(b); adj[b].add(a)
left, scars, fringe = set(adj), set(), set()
while left:
    st = [left.pop()]; isle = set(st)
    while st:
        for n in adj[st.pop()] & left: left.discard(n); st.append(n); isle.add(n)
    if all(.044 < V[i].x < .060 and 1.590 < V[i].z < 1.616 for i in isle): scars |= isle
    if len(isle) > 1000: fringe = isle      # the hair over the forehead, with the brow under it in one piece
new = []
for i, v in enumerate(V):
    x, h = abs(v.x), v.z - (1.6395 + .45 * (abs(v.x) - .042)); k = CALM[0] + (CALM[1] - CALM[0]) * step(h, .004, .014)
    w = step(x, .004, .012) * (1 - step(x, .074, .086)) * step(v.z, 1.618, 1.628) * (1 - step(v.z, 1.668, 1.682)); w *= step(v.x, .008, .014) * (1 - step(h, .013, .020)) if i in fringe else 1; dz = -k * (x - .042) * w
    new.append(v + Vector((0, .03, 0)) if i in scars else v + Vector((0, depth(v.x, v.z + dz) - depth(v.x, v.z), dz)) if abs(dz) > 1e-5 else v)
if me.shape_keys: f0.shape_key_clear()
f0.shape_key_add(name='Basis'); key = f0.shape_key_add(name='Calm', from_mix=False)
for i, v in enumerate(new): key.data[i].co = v
for f, x in ((1, 0), (win['leave'], 0), (win['leave'] + 14, 1)): key.value = x; key.keyframe_insert('value', frame=f)
r4 = lambda v: [round(x, 5) for x in v]; win['calm'] = [[*r4(a), *r4(b - a)] for a, b in zip(V, new) if (b - a).length > 1e-5]; win['turn'] = win['leave'] + 34; act['win'] = json.dumps(win); print('CALM moves', len(win['calm']), 'points, scars', len(scars), 'most %.1f mm' % max(1000 * abs(c[5]) for c in win['calm']))

# ---- 2. the beaten one ----
NAMES = ('Sack_Rig', 'Opponent_Rig', 'Sack', 'Sack_Straps', 'Bag_Legs'); end = sc.frame_end; col = bpy.data.collections['Opponent']
for o in list(col.objects): bpy.data.objects.remove(o)
with bpy.data.libraries.load(sys.argv[-1]) as (a, b): b.objects = list(NAMES)
for o in b.objects: col.objects.link(o)
col.hide_render = col.hide_viewport = False; sack, opp = (bpy.data.objects[n] for n in NAMES[:2]); last = int(opp.animation_data.action.frame_range[1]); last = max(last, int(sack.animation_data.action.frame_range[1]))
sc.frame_end = max(end, last); sc.frame_set(last); bpy.context.view_layer.update(); move = Vector((*AT, 0)) - (opp.matrix_world @ opp.pose.bones['hips'].head); move.z = 0
pose = {o: [(p, p.location.copy(), p.rotation_mode, p.rotation_quaternion.copy(), p.rotation_euler.copy(), p.scale.copy()) for p in o.pose.bones] for o in (sack, opp)}; at = {o: o.location.copy() + move for o in pose}; dents = [(k, k.value) for k in (bpy.data.objects['Sack'].data.shape_keys.key_blocks if bpy.data.objects['Sack'].data.shape_keys else ())]
for o in b.objects: 
    for d in (o, o.data, getattr(o.data, 'shape_keys', None)):
        if d and d.animation_data: d.animation_data_clear()
    o.hide_render = o.hide_viewport = False; o.hide_set(False)
for k, v in dents: k.value = v
sc.frame_end = end
for o, rows in pose.items():
    o.location = at[o]; o.animation_data_create().action = bpy.data.actions.new(o.name.replace('_Rig', '') + '_Down'); [o.keyframe_insert('location', frame=f) for f in (1, end)]
    for p, l, m, q, e, s in rows:
        p.location, p.rotation_mode, p.scale = l, m, s; p.rotation_quaternion = q; p.rotation_euler = e
        for f in (1, end): p.keyframe_insert('location', frame=f); p.keyframe_insert('rotation_quaternion' if m == 'QUATERNION' else 'rotation_euler', frame=f)
opp.hide_viewport = sack.hide_viewport = True; sc.frame_set(1); bpy.context.view_layer.update()
stub = bpy.data.objects.get('Cigarette_Thrown')      # does the cigarette run into it
if stub:
    near = (9, 0); dg = None
    for f in range(1, end + 1):
        if stub.animation_data is None: break
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        if f == 1: V = [(o.matrix_world @ v.co) for o in (bpy.data.objects[n].evaluated_get(dg) for n in ('Sack', 'Bag_Legs')) for v in o.data.vertices]
        if not stub.hide_render: p = stub.matrix_world.translation; near = min(near, (min((p - v).length for v in V), f))
    print('CIGARETTE comes as near as %.3f m in frame %d' % near)
    print('BAG', *['%.2f..%.2f' % (min(v[a] for v in V), max(v[a] for v in V)) for a in range(3)])
sc.frame_set(1); bpy.ops.wm.save_mainfile(compress=True); print('down', last)
