"""read a Mixamo clip (fbx, with or without skin) and express it on the dummy's skeleton"""
import bpy, math
from mathutils import Matrix, Vector, Quaternion

NAMES = {'hips': 'Hips', 'spine': 'Spine', 'chest': 'Spine1', 'upper_chest': 'Spine2', 'neck': 'Neck', 'head': 'Head'}
for s, L in (('.L', 'Left'), ('.R', 'Right')):
    NAMES |= {'clavicle' + s: L + 'Shoulder', 'upper_arm' + s: L + 'Arm', 'forearm' + s: L + 'ForeArm', 'hand' + s: L + 'Hand', 'thigh' + s: L + 'UpLeg', 'shin' + s: L + 'Leg', 'foot' + s: L + 'Foot', 'toes' + s: L + 'ToeBase'}
ARM = ('clavicle', 'upper_arm', 'forearm')
FINGERS = {'index': 'Index', 'middle': 'Middle', 'ring': 'Ring', 'pinky': 'Pinky', 'thumb': 'Thumb'}
unit = lambda M: M.to_3x3().normalized()


def frame(d, k):
    """axes from a direction and a second hint"""
    y = d.normalized(); z = (k - y * k.dot(y)).normalized(); return Matrix((y.cross(z), y, z)).transposed()


def read(path, rig, fps=60):
    """one entry per frame of the project: world rotation of every body bone, pelvis place on her size, how far each hand is closed (one value per hand, the fingers are not copied one by one).
    also the distance travelled per frame"""
    sc = bpy.context.scene; before = set(bpy.data.objects); keep = sc.render.fps; bpy.ops.import_scene.fbx(filepath=str(path)); src_fps = sc.render.fps; sc.render.fps = keep
    new = [o for o in bpy.data.objects if o not in before]; src = next(o for o in new if o.type == 'ARMATURE'); up = bpy.context.view_layer.update; up()
    W = src.matrix_world.copy(); R3 = unit(W); S = src.data.bones; B = rig.data.bones; M = lambda n: 'mixamorig:' + NAMES[n]
    ours = {n: unit(B[n].matrix_local) for n in NAMES}; rest = {n: unit(R3 @ unit(S[M(n)].matrix_local)) for n in NAMES}; align = {}
    for n in NAMES:      # her arms rest lower than Mixamo's T pose: bring the rest poses together first
        align[n] = Matrix.Identity(3)
        if n.startswith(ARM): align[n] = ours[n].col[1].rotation_difference(rest[n].col[1]).to_matrix()
        if n.startswith('hand'):
            sd, L = n[-2:], NAMES[n]; a = frame(ours[n].col[1], B['index_1' + sd].head_local - B['pinky_1' + sd].head_local)
            align[n] = frame(rest[n].col[1], R3 @ (S[f'mixamorig:{L}Index1'].head_local - S[f'mixamorig:{L}Pinky1'].head_local)) @ a.inverted()
    leg = lambda D, a, b, c: (D[a] - D[b]).length + (D[b] - D[c]).length
    size = leg({n: B[n].head_local for n in NAMES}, 'thigh.L', 'shin.L', 'foot.L') / leg({n: W @ S[M(n)].head_local for n in NAMES}, 'thigh.L', 'shin.L', 'foot.L')
    a, b = src.animation_data.action.frame_range; count = round((b - a) * fps / src_fps)
    if count < 1: raise SystemExit(f'{path}: the clip has no motion, only one pose')
    out = []; low = W @ S[M('hips')].head_local
    for i in range(count + 1):
        t = a + i * src_fps / fps; sc.frame_set(int(t), subframe=t - int(t)); up(); P = src.pose.bones; e = {}
        for n in NAMES: e[n] = (unit(R3 @ unit(P[M(n)].matrix)) @ rest[n].inverted() @ align[n] @ ours[n]).to_quaternion()
        h = W @ P[M('hips')].head; e['at'] = Vector((h.x * size, h.y * size, B['hips'].head_local.z + (h.z - low.z) * size))
        for sd in ('.L', '.R'):
            L = NAMES['hand' + sd]; seg = [[P[f'mixamorig:{L}{F}{j}'] for j in (1, 2)] for k, F in FINGERS.items() if k != 'thumb']; hd = P[M('hand' + sd)]
            e['fist' + sd] = sum((x.head - hd.head).angle(x.tail - x.head) + (x.tail - x.head).angle(y.tail - y.head) for x, y in seg) / len(seg)
        out.append(e)
    travel = (out[0]['at'].y - out[-1]['at'].y) / count
    for i, e in enumerate(out): e['at'].y += travel * i - out[0]['at'].y if i else 0
    out[0]['at'].y = 0
    for o in new: bpy.data.objects.remove(o)
    return out, travel


def mix(a, b, w):
    """between two frames"""
    o = {}
    for k, x in a.items():
        y = b[k]
        if isinstance(x, Quaternion): o[k] = x.slerp(y if x.dot(y) > 0 else -y, w)
        else: o[k] = x + (y - x) * w
    return o


def local(rig, e):
    """rotations relative to the parent bone, ready to key"""
    B = rig.data.bones; out = {}
    for n in NAMES:
        p = B[n].parent.name; R = unit(B[n].matrix_local)
        out[n] = ((e[p].to_matrix() @ unit(B[p].matrix_local).inverted() @ R) if p in e else R).inverted().to_quaternion() @ e[n]
    return out
