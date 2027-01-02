"""blender -b <clip.blend> -P contact.py -- <out.png> [frame ...]     look at every blow from close by, before anybody else does
for each blow: which part of her touches what and how deep it goes, and a sheet with three views of the contact. then the limbs that cut into her own body, over the whole clip
frames are only needed when the scene does not know its blows. nothing in the file is changed"""
import bpy, json, math, sys, tempfile
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; out = Path(a[0]).resolve(); out.parent.mkdir(parents=True, exist_ok=True); D = bpy.data; sc = bpy.context.scene; up = bpy.context.view_layer.update
LIMBS = ('hand', 'forearm', 'shin', 'foot', 'toes', 'index', 'middle', 'ring', 'pinky', 'thumb'); TRUNK = ('hips', 'spine', 'chest', 'upper_chest', 'neck', 'clavicle', 'thigh')
OVER = 3.      # cm. skin gives a little: up to here a contact looks firm, beyond it looks like a hole
foes = [D.objects[n] for n in ('Opponent_Body', 'Sack', 'Bag_Legs') if n in D.objects]; her = D.objects['Body']
for o in [her, *foes]:      # the plain skin: the character model hides it under her clothes
    for m in o.modifiers:
        if m.type in ('MASK', 'SOLIDIFY', 'SUBSURF'): m.show_viewport = False


def bones_of(o):
    g = {x.index: x.name for x in o.vertex_groups if x.name in rig_bones}; return [g[max(w, key=lambda q: q.weight).group] if (w := [x for x in v.groups if x.group in g]) else '' for v in o.data.vertices]


def skin(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); v = [e.matrix_world @ x.co for x in me.vertices]; f = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear(); return v, f


def deepest(points, names, tree):
    best = (-9., '')
    for p, n in zip(points, names):
        at, nor, _, d = tree.find_nearest(p)
        if at is not None: best = max(best, ((d if (p - at).dot(nor) < 0 else -d) * 100, n))
    return best


rig_bones = {b.name for b in D.objects['Rig'].data.bones}; dom = bones_of(her); act = D.objects['Rig'].animation_data.action; clock = json.loads(act['clock']) if 'clock' in act else {}
blows = json.loads(sc['blows']) if 'blows' in sc else []
frames = [int(x) for x in a[1:]] or [b['frame'] for b in blows] or ([h for p in json.loads(sc['combo_plan']) for h in p['hits']] if 'combo_plan' in sc else []) or ([clock['hit']] if clock.get('hit') else [])
if not frames: print('NO BLOWS in this scene. give the frames by hand')
if not foes: print('NO OPPONENT in this scene')
his = clock.get('by') == 'his' and 'Opponent_Body' in D.objects; hitter = D.objects['Opponent_Body'] if his else her; side = bones_of(hitter); targets = [her] if his else foes      # in a guard the blow is his
limb = [i for i, n in enumerate(side) if n.startswith(LIMBS)]; views = []; bad = 0
for k, f in enumerate(frames):
    near = None
    for g, what in ((f, 'contact'), (f + 1, 'held'), (f + 2, 'next')):
        sc.frame_set(g); up(); v, _ = skin(hitter)
        for o in targets:
            w, F = skin(o); d, part = deepest([v[i] for i in limb], [side[i] for i in limb], BVHTree.FromPolygons(w, F))
            if g == f and (near is None or d > near[0]): tree = BVHTree.FromPolygons(w, F); near = (d, next(v[i] for i in limb if side[i] == part and abs(deepest([v[i]], [''], tree)[0] - d) < 1e-3))
            if d > -3: bad += d > OVER; print(f'BLOW {g} {what}: {part} into {o.name}', f'{d:.1f} cm deep' + (' TOO DEEP' if d > OVER else '') if d >= 0 else f'{-d:.1f} cm away')
    if near: views += [(f, near[1], az) for az in (0, 55, -55)]
    if near and near[0] < -1: bad += 1; print(f'BLOW {f} DOES NOT TOUCH, {-near[0]:.1f} cm away')

# her own body. a limb is taken off the mesh and its skin is looked up in what is left. the hole at the joint is small, so the winding number still tells inside from outside
def inside(p, A, B, C):
    a, b, c = A - p, B - p, C - p; x, y, z = (np.linalg.norm(q, axis=1) for q in (a, b, c)); det = np.einsum('ij,ij->i', a, np.cross(b, c)); return np.arctan2(det, x * y * z + np.einsum('ij,ij->i', a, b) * z + np.einsum('ij,ij->i', b, c) * x + np.einsum('ij,ij->i', c, a) * y).sum() * 2 / (4 * np.pi) > .5


her.data.calc_loop_triangles(); tris = np.array([t.vertices[:] for t in her.data.loop_triangles]); names = np.array(dom); ARM, LEG = ('clavicle', 'shoulder', 'upper_arm', 'elbow', 'forearm', 'hand') + LIMBS[5:], ('thigh', 'knee', 'shin', 'foot', 'toes', 'hem'); parts = {}
for s in '.L', '.R':
    for what, chain, tip in (('arm', ARM, ('forearm', 'hand') + LIMBS[5:]), ('leg', LEG, ('thigh', 'shin', 'foot', 'toes'))):
        off = np.array([n.startswith(chain) and n.endswith(s) for n in dom]); parts[what + s] = (tris[~off[tris].any(1)], [i for i, n in enumerate(dom) if n.startswith(tip) and n.endswith(s)])
worst = {k: [] for k in parts}
for f in range(sc.frame_start, sc.frame_end + 1, 2):
    sc.frame_set(f); up(); v, _ = skin(her); V = np.array(v)
    for k, (T, I) in parts.items():
        tree = BVHTree.FromPolygons(v, T.tolist()); A, B, C = (V[T[:, q]] for q in range(3)); best, spot = (0., '', ''), None; hits = []
        for i in I:
            at, nor, t, d = tree.find_nearest(v[i]); to = names[T[t][0]]
            if d * 100 > OVER and (v[i] - at).dot(nor) < 0 and not (dom[i].startswith('thigh') and not to.startswith(('chest', 'upper_chest', 'head'))): hits.append((d * 100, dom[i], to, i))
        for d, n, to, i in sorted(hits, reverse=True):
            if inside(V[i], A, B, C): best = (d, n, to); spot = V[i]; break
        worst[k].append((*best, f, spot if best[0] else None))
def spans(L):
    o = []
    for f in L: o[-1].__setitem__(1, f) if o and f - o[-1][1] <= 2 else o.append([f, f])
    return ', '.join(f'{a}-{b}' if a != b else str(a) for a, b in o)


for k, L in worst.items():
    w = max(L, key=lambda q: q[0])
    if w[0] > OVER: views += [(w[3], Vector(w[4]), az) for az in (0, 55, -55)]
    d, n, to, f, _ = max(L, key=lambda q: q[0]); over = [q[3] for q in L if q[0] > OVER]; bad += bool(over)
    print(f'SELF {k}', f'{n} {d:.1f} cm inside {to} at {f}, TOO DEEP at {spans(over)}' if over else 'clear')

if views:
    for o in [her, *foes]:
        for m in o.modifiers:
            if m.type in ('MASK', 'SUBSURF'): m.show_viewport = True
    for o in D.objects:      # coat and hair would hide the place. plain colors, so that two parts are easy to tell apart. her trunk stays dark: the top is painted on the skin and must look like a top here too
        if o.type != 'MESH': continue
        group = {c.name for c in o.users_collection}; tint = (.55, .75, .55, 1) if o in foes or 'Opponent' in group else (.35, .42, .75, 1)
        if o.data.users > 1: o.data = o.data.copy()      # the grey opponent can share her mesh
        paint = o.data.color_attributes.new('Check', 'FLOAT_COLOR', 'POINT'); o.data.color_attributes.active_color = paint
        paint.data.foreach_set('color', np.array([(.10, .10, .13, 1) if n.startswith(TRUNK) else (.95, .72, .6, 1) for n in dom] if o == her else [tint] * len(o.data.vertices), np.float32).ravel())
        for m in o.modifiers:
            if m.type == 'SOLIDIFY': m.show_viewport = m.show_render = False
        if group & {'Coat', 'Hair'} or o.name.startswith(('Ink_', 'Outline')): o.hide_render = True
    cam = D.objects.new('Check', D.cameras.new('Check')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = .95; cam.data.clip_start = .01; sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = sc.render.resolution_y = 420; sc.render.resolution_percentage = 100
    sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'VERTEX'; sc.display.shading.show_cavity = True; sc.view_settings.exposure = 0; sc.render.image_settings.file_format = 'PNG'; sheet = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, (f, at, az) in enumerate(views):
            sc.frame_set(f); r = math.radians(az); cam.location = at + Vector((-math.cos(r), math.sin(r), .12)) * 3; cam.rotation_euler = (at - cam.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f'{tmp}/{i}.png'; bpy.ops.render.render(write_still=True)
            im = D.images.load(sc.render.filepath); p = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(p); sheet.append(p.reshape(420, 420, -1)[..., :4].copy()); D.images.remove(im)
    rows = [np.concatenate(sheet[i:i + 3], 1) for i in range(0, len(sheet), 3)]; big = np.concatenate(rows[::-1], 0); big[..., 3] = 1; im = D.images.new('sheet', big.shape[1], big.shape[0]); im.pixels.foreach_set(big.ravel()); im.filepath_raw = str(out); im.file_format = 'PNG'; im.save(); print('SHEET', out, 'rows: frames', [q[0] for q in views[::3]], '(blows, then the deepest moment of every limb), columns: game side, two slants')
print('CONTACT', 'ok' if not bad else f'{bad} to look at')
