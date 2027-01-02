"""blender -b <scene with an opponent> -P bag.py -- <out.blend> [fly]     the opponent becomes a punching bag that stands on two legs
run it last, on a scene of build_combo.py or on a punch that went through retime.py. Rei is not touched.
the legs keep the reaction of the opponent they were cut from. the bag above them is worked out frame by frame: it follows the trunk, whips and sways on springs, and has a dent where the fist is.
it trembles in the hitstop and recoils after it, the more the bigger the blow. what the viewer or an engine needs to draw ink and move the camera is left in scene['blows']
fly: the blow lifts it off its feet and it lands on its back. the camera goes along"""
import bpy, json, math, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import scene, stance, timing
from skills import SKILLS
from limbs import STEP, go, leg, track
from rigkit import Clip, up
from mathutils import Matrix, Vector

out = scene.target(); FLY = 'fly' in sys.argv; sc = bpy.context.scene; rig, opp = bpy.data.objects['Rig'], bpy.data.objects['Opponent_Rig']
RADIUS, LENGTH, BELOW, AHEAD, N = .21, .93, .10, .045, 8      # metres. BELOW: how far the sack hangs down over the hips. AHEAD: how far it stands out to Rei, as a chest would. N: bones along the sack
THIN = .80                                        # how thick the legs are, against the legs of the dummy
SPRING, DAMP, TIE = (5.2, 2.3), .20, 260.         # swings a second at the bottom and at the top of the sack, how soon it calms down, how stiff the leather is
BLOW = {'A': (2.6, .10), 'B': (5.0, .16), 'C': (-1.6, .05), 'D': (5.0, .20, 2.6), 'E': (-4.0, .30, 3.2), 'F': (5.5, .24), 'punch': (6.5, .30)}      # how hard the top whips over the fist, how much of it is there at once, so the hitstop already shows it, and how hard it whips to the side the kick comes from
DENTS = {'fist': dict(z=.44, deep=.10, wide=(.155, .155), x=-.045, turn=0), 'shin': dict(z=.285, deep=.11, wide=(.21, .125), x=0, turn=38), 'head': dict(z=.72, deep=.11, wide=(.21, .165), x=0, turn=-44, bend=.30), 'ball': dict(z=.355, deep=.12, wide=(.135, .135), x=.0, turn=0)}      # z along the sack from 0 to 1, metres. turn: degrees round the sack to her left
WAY = {n: Vector((-math.sin(math.radians(d['turn'])), -math.cos(math.radians(d['turn'])), 0)) for n, d in DENTS.items()}      # into the sack
KIND = {'A': 'fist', 'B': 'fist', 'punch': 'fist', 'D': 'shin', 'E': 'head', 'F': 'ball'}
LEG = {'D': '.L', 'E': '.R', 'F': '.L'}
# by timing.LEVEL, metres at the top of the sack: how far it trembles in the hitstop and how far it is driven back when the hitstop lets go. calm: frames until the recoil is a third
KICK = {1: dict(shake=.030, push=.05, calm=5), 2: dict(shake=.045, push=.12, calm=5), 3: dict(shake=.070, push=.16, calm=14)}
FALL = {'C': .25}      # a sweep folds the opponent over his leg, towards her. a sack that leans on the one who hit it looks light, so only this part of it is left
BONE = {'A': 'fist.L', 'B': 'fist.R', 'punch': 'fist.R', 'C': 'foot.R', 'D': 'foot.L', 'E': 'foot.R', 'F': 'foot.L'}      # what strikes
STAND = -1.233      # where it stands for the kicks of a combo, as A has measured it. A, F and the punch find their own distance


# what a blow that knocks it down does. frames are counted from the end of the hitstop, h is the contact.
# at: hips (metres away from Rei, height). pitch: 0 stands, -90 lies on its back. lean, fold, side: the whole sack, its top over its middle, its top away from the camera.
# legs: thigh (side, y, z) and knee. -y points to Rei. pan: how far the camera goes along and how far it steps back
FLIGHT = {
    # thrown back in one piece, folded round the fist
    'punch': {'at': {'h2': (.075, .835), 0: (.105, .842), 4: (.38, .95), 10: (.80, 1.03), 17: (1.20, .84), 24: (1.52, .36), 26: (1.59, .225), 33: (1.81, .40), 41: (2.02, .215), 46: (2.11, .255), 52: (2.19, .205), 72: (2.28, .205), 'end': (2.28, .205)},
              'pitch': {'h2': 0, 0: -2, 4: -14, 10: -42, 17: -72, 26: -93, 33: -98, 41: -91, 52: -90, 'end': -90}, 'yaw': {0: -30, 10: -12, 26: 0, 'end': 0},
              'lean': {'h2': -2, 0: -4, 4: -18, 10: -46, 17: -74, 26: -92, 33: -97, 41: -91, 52: -90, 'end': -90}, 'fold': {'h2': 34, 0: 46, 8: 40, 18: 16, 27: -14, 33: 10, 41: -4, 48: 0, 'end': 0}, 'side': {'end': 0}, 'pan': (1.30, 2.5),
              '.L': {3: (.16, -.55, -.85, 150), 8: (.20, -.85, -.55, 158), 15: (.20, -.95, -.05, 150), 23: (.18, -.90, .35, 138), 29: (.16, -.55, .85, 112), 36: (.18, -.62, .78, 120), 45: (.22, -.90, .42, 132), 53: (.26, -1, .12, 158), 58: (.27, -1, .03, 166), 78: (.27, -1, .03, 166), 84: (.22, -.86, .50, 118), 90: (.24, -.90, .42, 126), 98: (.27, -1, .03, 166)},
              '.R': {4: (-.16, -.25, -.95, 158), 10: (-.20, -.62, -.78, 140), 17: (-.22, -.92, -.25, 128), 25: (-.20, -.95, .20, 120), 32: (-.16, -.70, .70, 96), 40: (-.20, -.75, .65, 104), 49: (-.26, -.90, .42, 110), 58: (-.34, -.94, .30, 126), 66: (-.42, -1, .05, 158)}},
    # the top is swept away, the feet fly up after it and it slams down on its head
    'E': {'at': {'h2': (.01, .846), 0: (.02, .850), 4: (.12, .93), 9: (.34, .98), 14: (.60, .78), 19: (.80, .44), 22: (.88, .30), 29: (1.06, .46), 37: (1.26, .215), 42: (1.35, .250), 48: (1.42, .205), 66: (1.50, .205), 'end': (1.50, .205)},
          'pitch': {'h2': 2, 0: 0, 4: -18, 9: -58, 14: -96, 19: -116, 22: -112, 29: -98, 37: -91, 48: -90, 'end': -90}, 'yaw': {0: -28, 9: -10, 22: 0, 'end': 0},
          'lean': {'h2': -5, 0: -9, 4: -28, 9: -64, 14: -98, 19: -117, 22: -113, 29: -98, 37: -91, 48: -90, 'end': -90}, 'fold': {'h2': -30, 0: -40, 6: -30, 14: -6, 20: 22, 26: 12, 34: -8, 42: 0, 'end': 0}, 'side': {'h2': 20, 0: 27, 8: 14, 16: 0, 'end': 0}, 'pan': (.85, 1.5),
          '.L': {3: (.16, -.50, -.85, 160), 7: (.20, -.95, -.35, 166), 12: (.20, -.95, .35, 160), 18: (.22, -.45, .95, 156), 24: (.26, .05, 1, 140), 31: (.30, -.05, 1, 124), 39: (.34, -.50, .85, 118), 47: (.38, -.90, .42, 130), 54: (.42, -1, .05, 160), 60: (.42, -1, .03, 166)},
          '.R': {3: (-.16, -.30, -.95, 160), 8: (-.20, -.80, -.60, 150), 13: (-.20, -.98, .10, 138), 19: (-.18, -.70, .75, 130), 26: (-.16, -.15, 1, 110), 34: (-.18, -.30, .95, 92), 43: (-.22, -.66, .74, 96), 52: (-.26, -.88, .46, 112), 62: (-.28, -.92, .36, 120)}}}


LAND = {'punch': (26, 41), 'E': (22, 37)}      # when it hits the floor, and again after the bounce. for the sound


# ---- what is known about the blows ----
held = {int(f) for f in rig.animation_data.action.get('hold', ())}      # the hitstop, as the cloth reads it: from two frames after the contact on. a clip made with --raw has none
if 'combo_plan' in sc: plan = [(h, k, timing.facts(k, SKILLS[k][2]['HIT'])) for p in json.loads(sc['combo_plan']) for k, h in zip(p['word'], p['hits'])]; hits = [(h, k, t['stop']) for h, k, t in plan]; slow = {h: t['slow'] for h, _, t in plan}
else: t = json.loads(rig.animation_data.action['clock']); hits = [(t['hit'], 'punch', t['stop'])]; slow = {t['hit']: t.get('slow', 0)}
if FLY and (len(hits) > 1 or hits[0][1] not in FLIGHT): sys.exit('fly is for a single blow out of ' + ' '.join(FLIGHT))
hits = [(h, k, n if h + 2 in held else 0) for h, k, n in hits]; slow = {h: slow[h] if n else 0 for h, _, n in hits}; half = {f for h, _, n in hits for f in range(h + n + 2, h + n + 2 + 2 * slow[h])}      # half: the slow motion after it
level = {h: timing.LEVEL[(timing.BEATS.get(k) or timing.CLIPS[k])['grade']] for h, k, _ in hits}; later = lambda k: timing.late(k, slow[hits[0][0]])


# ---- the flight, for the hips and the legs ----
def fly(h, stop):
    """from the contact on. y > 0 is away from Rei. the legs are thrown after the sack and flop down last"""
    g = h + (stop + 2 if stop else 1); end = g + later(118); X, _, Z = stance.HIPS; c = Clip(opp, 'Bag_Fly', mirror=True); t = FLIGHT[hits[0][1]]; T = lambda keys: track({{'h': h, 'h2': h + 2, 'end': end}.get(k, g + later(k) if isinstance(k, int) else k): v for k, v in keys.items() if stop or k != 'h2'})      # without a hitstop there is no frame for h2: it would come after the start of the flight
    for f in (1, h): c.hips(f, (X, 0, Z), -34, 2); stance.feet(c, f)
    P, L, W = T({'h': (0, Z), **t['at']}), T({'h': 2, **t['pitch']}), T({'h': -34, **t['yaw']})
    for f in range(h, end + 1): y, z = P(f); c.turn('hips', f, Matrix.Rotation(math.radians(L(f)[0]), 3, 'X') @ Matrix.Rotation(math.radians(W(f)[0]), 3, 'Z'), STEP, Vector((X, y, z)) - opp.data.bones['hips'].head_local)
    for f in (g, end + 8): stance.feet(c, f)
    fwd = lambda side, y, z, bend: ((side, y, z), (0, z, -y), bend)
    for sd in ('.L', '.R'): k = {g + later(f): fwd(*v) for f, v in t[sd].items()}; k[end + 1] = k[max(k)]; leg(c, sd, k, g, end + 8, {g: 10, g + later(6): 45, g + later(30): 20, g + later(58): 25, end: 25})
    return end, g


if FLY: END, GONE = fly(hits[0][0], hits[0][2])
else: END, GONE = sc.frame_end, None
sc.frame_end = END


# ---- the legs, cut off the dummy and made thinner ----
body = bpy.data.objects['Opponent_Body']; me = body.data = body.data.copy(); names = [g.name for g in body.vertex_groups]; B = opp.data.bones
for o in list(opp.children):
    if o != body: bpy.data.objects.remove(o)
import bmesh
bm = bmesh.new(); bm.from_mesh(me); dl = bm.verts.layers.deform.active; gone = []
for v in bm.verts:
    w = {names[i]: x for i, x in v[dl].items()}; low = sum(x for n, x in w.items() if n.startswith(('thigh', 'shin', 'foot', 'toes', 'hips')))
    if low < .5 or v.co.z > .97: gone.append(v); continue
    sd = '.L' if v.co.x > 0 else '.R'; z = v.co.z; a, b = (B['thigh' + sd], B['shin' + sd])
    bone = a if z > a.tail_local.z else b; k = min(1, max(0, (bone.head_local.z - z) / (bone.head_local.z - bone.tail_local.z))); mid = bone.head_local.lerp(bone.tail_local, k); s = 1 if z < .11 else THIN + (1 - THIN) * max(0, (.20 - z) / .09) if z < .20 else THIN
    v.co.x = mid.x + (v.co.x - mid.x) * s; v.co.y = mid.y + (v.co.y - mid.y) * s
bmesh.ops.delete(bm, geom=gone, context='VERTS'); bm.to_mesh(me); bm.free(); body.name = 'Bag_Legs'
skin = scene.mat('Bag_Skin', (.52, .43, .36))
for sl in body.material_slots: sl.link = 'OBJECT'; sl.material = skin
body.color = (.42, .45, .47, 1)


# ---- the sack: a tube on a chain of bones, with one dent to switch on ----
col = bpy.data.collections['Opponent']; SEG, ROUND = 36, 40
prof = [(0, 0), (.45, .0), (.80, .010), (.95, .035), (1.0, .075)] + [(1.0 + .035 * math.sin(math.pi * k / 23), .075 + (LENGTH - .135) * k / 23) for k in range(1, 23)] + [(1.0, LENGTH - .06), (.96, LENGTH - .025), (.84, LENGTH - .005), (.45, LENGTH), (0, LENGTH)]
V, F, M = [], [], []
for r, z in prof:
    for i in range(ROUND): a = 2 * math.pi * i / ROUND; V.append((math.sin(a) * RADIUS * r, math.cos(a) * RADIUS * r, z))
BANDS = ((.16, .20), (.66, .70)); CAP = .93
for j in range(len(prof) - 1):
    z = (prof[j][1] + prof[j + 1][1]) / 2 / LENGTH
    for i in range(ROUND): F.append((j * ROUND + i, j * ROUND + (i + 1) % ROUND, (j + 1) * ROUND + (i + 1) % ROUND, (j + 1) * ROUND + i)); M.append(1 if z > CAP or z < .055 or any(a < z < b for a, b in BANDS) else 0)
ms = bpy.data.meshes.new('Sack'); ms.from_pydata(V, [], F); ms.validate(); sack = bpy.data.objects.new('Sack', ms); col.objects.link(sack)
ms.materials.append(scene.mat('Sack_Leather', (.30, .105, .045), .75)); ms.materials.append(scene.mat('Sack_Tape', (.13, .12, .12), .8))
ms.polygons.foreach_set('material_index', M[:len(ms.polygons)]); ms.polygons.foreach_set('use_smooth', [True] * len(ms.polygons)); sack.color = (.42, .45, .47, 1)
bm = bmesh.new(); bm.from_mesh(ms); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ms); bm.free()
# straps and ring: it once hung from a ceiling
rings = []
for i in range(4):
    a = math.pi / 4 + i * math.pi / 2; p = [(math.sin(a) * r, math.cos(a) * r, z) for r, z in ((RADIUS * 1.02, LENGTH * .90), (RADIUS * 1.03, LENGTH - .03), (RADIUS * .55, LENGTH + .050), (.012, LENGTH + .095))]
    cu = bpy.data.curves.new('Strap', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .010; s = cu.splines.new('POLY'); s.points.add(3)
    for q, v in zip(s.points, p): q.co = (*v, 1)
    o = bpy.data.objects.new('Strap', cu); col.objects.link(o); cu.materials.append(ms.materials[1]); rings.append(o)
bpy.ops.object.select_all(action='DESELECT') if bpy.context.mode == 'OBJECT' else None
bpy.ops.mesh.primitive_torus_add(major_radius=.035, minor_radius=.009, location=(0, 0, LENGTH + .125), rotation=(0, math.pi / 2, 0)); ring = bpy.context.object; ring.data.materials.append(ms.materials[1])
for o in [*rings]: o.select_set(True)
bpy.context.view_layer.objects.active = rings[0]; ring.select_set(False); bpy.ops.object.convert(target='MESH'); ring.select_set(True); bpy.context.view_layer.objects.active = ring; bpy.ops.object.join(); ring.name = 'Sack_Straps'; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for c in list(ring.users_collection): c.objects.unlink(ring)
col.objects.link(ring); ring.color = (.42, .45, .47, 1)

arm = bpy.data.armatures.new('Sack_Rig'); sr = bpy.data.objects.new('Sack_Rig', arm); col.objects.link(sr); bpy.context.view_layer.objects.active = sr; bpy.ops.object.mode_set(mode='EDIT'); last = None
for i in range(N):
    e = arm.edit_bones.new(f'sack_{i}'); e.head, e.tail = (0, 0, LENGTH * i / N), (0, 0, LENGTH * (i + 1) / N); e.roll = 0; e.parent = last; last = e
bpy.ops.object.mode_set(mode='OBJECT')
for o in (sack, ring):
    for i in range(N): o.vertex_groups.new(name=f'sack_{i}')
    for v in o.data.vertices:
        x = min(N - 1.001, max(0, v.co.z / LENGTH * N - .5)); i = int(x); u = x - i; o.vertex_groups[i].add([v.index], 1 - u, 'REPLACE')
        if i + 1 < N: o.vertex_groups[i + 1].add([v.index], u, 'REPLACE')
    o.parent = sr; m = o.modifiers.new('Rig', 'ARMATURE'); m.object = sr; m.use_deform_preserve_volume = True
# it looks along +y of its own space towards Rei. the dent goes in there and the leather around it bulges
sack.shape_key_add(name='Basis'); keys = {}
for name, t in DENTS.items():
    key = keys[name] = sack.shape_key_add(name='Dent_' + name.title(), from_mix=False); key.value = 0; q = Matrix.Rotation(math.radians(t['turn']), 3, 'Z')      # turned so that the dent is in front
    for v in ms.vertices:
        x, y, z = q @ v.co; r2 = ((x - t['x']) / t['wide'][0]) ** 2 + ((z - t['z'] * LENGTH) / t['wide'][1]) ** 2; front = max(0, y / RADIUS); d = t['deep'] * math.exp(-2.2 * r2) * min(1, front * 1.6)
        around = .020 * math.exp(-.8 * (math.sqrt(r2) - 1.15) ** 2 * 4) * (1 if front > 0 else .6); n = Vector((x, y, 0)).normalized() if x or y else Vector(); key.data[v.index].co = q.inverted() @ (Vector((x, y, z)) + n * around - Vector((0, d, 0)))


# ---- the springs. lean of each bone: + to Rei. side: + to the left of the picture's depth ----
def read():
    """where the hips are and how the trunk of the opponent stands, on every frame"""
    rows = []; M = opp.matrix_world
    for f in range(1, END + 1):
        go(f); P = opp.pose.bones; h, c, n = (M @ P[b].head for b in ('hips', 'chest', 'neck')); Q = (M.to_3x3() @ P['hips'].matrix.to_3x3() @ P['hips'].bone.matrix_local.to_3x3().inverted())
        ang = lambda v: (math.atan2(v.y, v.z), math.atan2(v.x, v.z)); rows.append((h.copy(), ang(c - h), ang(n - c)))
    return rows


fall = np.ones(END + 2)
for h, k, _ in hits: fall[h:] = FALL.get(k, 1)
rows = read(); base0, top0 = rows[0][1], rows[0][2]; h0 = hits[0][0]; s = (np.arange(N) + .5) / N
if FLY:
    lean, fold, tilt = (track({h0: 0, **{{'h2': h0 + 2, 'end': END}.get(k, k if isinstance(k, str) else GONE + later(k)): v for k, v in FLIGHT[hits[0][1]][n].items() if held or k != 'h2'}}) for n in ('lean', 'fold', 'side'))
def target(f):
    """lean and side of every bone, without the springs"""
    if FLY and f >= h0: a, b = math.radians(lean(f)[0]), math.radians(fold(f)[0]); k = np.clip((s - .30) / .5, 0, 1); return np.stack([a - .08 * b * (1 - k) + b * k * .9, math.radians(tilt(f)[0]) * np.clip((s - .15) / .6, 0, 1)], 1)
    _, lo, hi = rows[f - 1]; k = np.clip((s - .15) / .5, 0, 1)[:, None]; d = np.array([[lo[i] - base0[i], hi[i] - top0[i]] for i in (0, 1)]); idle = np.array([math.radians(1.1) * math.sin(f / 19), math.radians(.7) * math.sin(f / 27)])
    d[0] = np.where(d[0] > 0, d[0] * fall[f], d[0])
    return d[:, 0][None] * (1 - k) + d[:, 1][None] * k + idle * s[:, None]


w = 2 * math.pi * (SPRING[0] + (SPRING[1] - SPRING[0]) * s)[:, None]; a = target(1); v = np.zeros_like(a); poses = []; blow = {h: BLOW[k] for h, k, _ in hits}; kind = {h: k for h, k, _ in hits}
def shape(k): d = DENTS[KIND.get(k, 'fist')]; cut = d.get('bend', d['z']); return np.where(s > cut, (s - cut) / (1 - cut), -.12 * (cut - s) / cut)[:, None]      # over the fist, and away from it below
for f in range(1, END + 1):
    if f in blow: p, now, *side = blow[f]; p = np.array([[p, *(side or [0])]]); a = a + shape(kind[f]) * now * p / abs(p[0, 0]) * .9; v = v + shape(kind[f]) * p
    dt = (.06 if f in held else .5 if f in half else 1) / scene.FPS; goal = target(f); stiff = 2.2 if FLY and f > GONE else 1
    for _ in range(6):
        h = dt / 6; bendy = np.zeros_like(a); e = a - goal; bendy[1:] += e[:-1] - e[1:]; bendy[:-1] += e[1:] - e[:-1]
        v += h * (-(w * stiff) ** 2 * e - 2 * DAMP * w * stiff * v + TIE * bendy); a = a + h * v
    poses.append(a.copy())


# ---- the tremble and the recoil: the whole of it leans away from the blow, the feet stay ----
kick = np.zeros(END + 2)
for i, (h, k, n) in enumerate(hits):
    K = KICK[level[h]]; after = hits[i + 1][0] if i + 1 < len(hits) else None
    for f in range(h + 1, (after or END + 1)):
        j = f - h
        if j <= n + 1: kick[f] = K['push'] * .1 + K['shake'] * (1 - (j - 1) / (n + 1)) * (1 if j // 2 % 2 == 0 else -.55)
        elif not FLY: j = j - n - 1; j = j - min(j, 2 * slow[h]) / 2; kick[f] = K['push'] * min(1, j / 2) * math.exp(-max(0, j - 2) / K['calm']) * (min(1, max(0, (after - 1 - f) / 4)) if after else 1)
HIGH = .84 + LENGTH - BELOW; LOW = .84 / HIGH      # the top of the sack, and how much of the way the hips go
poses = [p - np.array([[kick[f] * (1 - LOW) / (LENGTH - BELOW), 0]]) for f, p in enumerate(poses, 1)]


DEPTH = {'A': .055, 'B': .070, 'D': .085, 'E': .050, 'F': .075, 'punch': .070}      # how deep the knuckles are in the sack at the contact


# ---- write it down ----
act = bpy.data.actions.new('Sack'); sr.animation_data_create().action = act; R0 = opp.matrix_world.to_3x3(); locs, rots = [], [[] for _ in range(N)]
for f in range(1, END + 1):
    a = poses[f - 1]; R = [Matrix.Rotation(-x, 3, 'X') @ Matrix.Rotation(y, 3, 'Y') for x, y in a]; hip = rows[f - 1][0]; root = hip - R[0] @ Vector((0, -AHEAD, BELOW)); p = root.copy(); low = 0.
    for i in range(N + 1):
        ax = R[min(i, N - 1)].col[2]; rim = RADIUS * 1.0 * math.sqrt(max(0, 1 - ax.z ** 2)); low = min(low, p.z - rim - .004); p = p + R[min(i, N - 1)] @ Vector((0, 0, LENGTH / N)) if i < N else p
    root.z -= low; locs.append(root)
    for i in range(N): Q = (R[i - 1].inverted() @ R[i]) if i else R[0]; L = arm.bones[i].matrix_local.to_3x3(); q = (L.inverted() @ Q @ L).to_quaternion(); rots[i].append(q if not rots[i] or rots[i][-1].dot(q) >= 0 else -q)
def write(path, i, vals): c = act.fcurve_ensure_for_datablock(sr, path, index=i); c.keyframe_points.add(END); c.keyframe_points.foreach_set('co', [z for f, x in enumerate(vals, 1) for z in (f, x)]); c.keyframe_points.foreach_set('interpolation', [1] * END); c.update()
for p in sr.pose.bones: p.rotation_mode = 'QUATERNION'
for i in range(3): write('location', i, [l[i] for l in locs])
for b in range(N):
    for i in range(4): write(f'pose.bones["sack_{b}"].rotation_quaternion', i, [q[i] for q in rots[b]])
# how deep the fist is in the sack on every frame. the dent fills again slowly
def fist(sd): return [rig.matrix_world @ rig.pose.bones[x + '_2' + sd].head - Vector((0, .012, 0)) for x in ('index', 'middle', 'ring')]
SIDE = {'A': '.L', 'B': '.R', 'punch': '.R'}
her = bpy.data.objects['Body']; part = {sd: {g.index for g in her.vertex_groups if g.name in ('shin' + sd, 'foot' + sd, 'toes' + sd)} for sd in LEG.values()}; SHIN = {sd: [v.index for v in her.data.vertices if sum(g.weight for g in v.groups if g.group in p) > .6] for sd, p in part.items()}
cut = [m for m in her.modifiers if m.type in ('MASK', 'SOLIDIFY') and m.show_viewport]      # the character model hides the skin under her clothes, and that mixes up the numbers of its points
def shin(sd): e = her.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; return [her.matrix_world @ e.vertices[i].co for i in SHIN[sd]]
def depth(k):
    e = sack.evaluated_get(bpy.context.evaluated_depsgraph_get()); inv = e.matrix_world.inverted(); best = -1
    way = WAY[KIND[k]]
    for p in fist(SIDE[k]) if k in SIDE else shin(LEG[k]):
        ok, at, *_ = e.ray_cast(inv @ (p - way * 2), inv.to_3x3() @ way)
        if ok: best = max(best, (p - e.matrix_world @ at).dot(way))
    return best


def line(vals): act.fcurves_y.keyframe_points.foreach_set('co', [z for f, x in enumerate(vals, 1) for z in (f, x)]); act.fcurves_y.update()
class _A: pass
act = _A(); act.fcurves_y = next(c for l in sr.animation_data.action.layers for st in l.strips for b in st.channelbags for c in b.fcurves if c.data_path == 'location' and c.array_index == 1)
for m in cut: m.show_viewport = False
ys = [l[1] for l in locs]; h, k, _ = hits[0]; go(h); near = DEPTH[k] - depth(k) if k in ('A', 'F', 'punch') else STAND - opp.location.y; opp.location.y += near; ys = [y + near for y in ys]; line(ys); print('he stands', round(near * 100, 1), 'cm closer, at', round(opp.location.y, 3))
push = np.zeros(END + 2)      # the sack stays on the fist as long as the blow is held, and is let go softly. never more than a hand's width off the hips
for h, k, n in hits:
    if k not in KIND: continue
    for f in range(h, h + n + 2): go(f); push[f] = max(-.07, min(.07, DEPTH[k] * (1 if f == h else 1.15) - depth(k)))
    for i in range(1, 13):
        if h + n + 1 + i <= END: push[h + n + 1 + i] = push[h + n + 1] * (1 - i / 13) ** 2
    print('  blow', h, k, 'sack moved', round(push[h] * 100, 1), round(push[h + n + 1] * 100, 1), 'cm')
push = push - LOW * kick
ys = [y + push[f] for f, y in enumerate(ys, 1)]; line(ys); D = B['hips'].matrix_local.to_3x3().inverted() @ Vector((0, -1, 0))      # the hips go along, the feet stay
for fc in [c for l in opp.animation_data.action.layers for st in l.strips for b in st.channelbags for c in b.fcurves if c.data_path == 'pose.bones["hips"].location']:
    if abs(D[fc.array_index]) < 1e-4: continue
    v = [fc.evaluate(f) + D[fc.array_index] * push[f] for f in range(1, END + 1)]; fc.keyframe_points.clear(); fc.keyframe_points.add(END); fc.keyframe_points.foreach_set('co', [z for f, x in enumerate(v, 1) for z in (f, x)]); fc.keyframe_points.foreach_set('interpolation', [1] * END); fc.update()
vals, left = {n: [] for n in keys}, dict.fromkeys(keys, 0.)
for f in range(1, END + 1):
    near = next((k for h, k, n in reversed(hits) if h - 1 <= f <= h + n + 9 and k in KIND), None)
    if near: go(f)
    for n, key in keys.items():
        d = max(0, depth(near)) if near and KIND[near] == n else 0; x = max(d / DENTS[n]['deep'] * 1.05, left[n] * (1 if f in held else .90)); left[n] = x if x > .01 else 0; vals[n].append(left[n])
for n, key in keys.items():
    key.slider_max = 1.5
    for f, x in enumerate(vals[n], 1): key.value = min(1.5, x); key.keyframe_insert('value', frame=f)
print('BAG', {h: [round(vals[KIND[k]][h - 1 + i] * DENTS[KIND[k]]['deep'] * 100, 1) for i in (0, 1, 3)] for h, k, _ in hits if k in KIND}, 'cm deep. frames', END)
if FLY:      # the camera goes after it and steps back a little
    cam = sc.camera; cam.lock_location = (False,) * 3; y0 = cam.location.y; x0 = cam.location.x; g = GONE; pan = FLIGHT[hits[0][1]]['pan']; T = track({1: 0, g: 0, g + later(30): 1, END: 1})
    for f in range(1, END + 1): k = float(T(f)[0]); cam.location.y = y0 - pan[0] * k; cam.location.x = x0 - pan[1] * k; cam.keyframe_insert('location', frame=f)
    cam.lock_location = (True,) * 3
    for v in bpy.data.objects['Floor'].data.vertices: v.co.x = -9 if v.co.x < 0 else v.co.x
for m in cut: m.show_viewport = True
# ---- what is needed to draw the blow: when, how big, and where the fist or the foot was, from 4 frames before the contact to 1 after it ----
def striker(b): return sum((p for p in fist(b[-2:])), Vector()) / 3 if b.startswith('fist') else rig.matrix_world @ rig.pose.bones[b].head
blows = []
for h, k, n in hits:
    path = {}
    for f in range(max(1, h - 4), min(END, h + 1) + 1): go(f); path[f] = [round(x, 4) for x in striker(BONE[k])]
    blows.append(dict(frame=h, name=k, level=level[h], stop=n, slow=slow[h], first=min(path), path=list(path.values()), land=[GONE + later(f) for f in LAND[k]] if FLY else []))
sc['blows'] = json.dumps(blows)
opp.hide_set(True); sr.hide_set(True); bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE'); sc.frame_set(1)
out.parent.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
