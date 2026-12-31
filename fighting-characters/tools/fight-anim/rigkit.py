"""key the dummy rig's controls in armature space: +X her left, -Y forward (screen right), +Z up"""
import bpy, math
from mathutils import Matrix, Vector, Quaternion

FINGERS = ('index', 'middle', 'ring', 'pinky', 'thumb')
SPINE = (('spine', .3), ('chest', .35), ('upper_chest', .35))
up = lambda: bpy.context.view_layer.update()


def euler(yaw=0, pitch=0, side=0):
    """yaw > 0 brings the right shoulder forward, pitch > 0 leans forward, side > 0 leans to her left"""
    return Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(math.radians(pitch), 3, 'X') @ Matrix.Rotation(math.radians(side), 3, 'Y')


class Clip:
    def __init__(s, rig, name, fist_from='01_Stance_Front', mirror=False):
        s.rig, s.P, s.m = rig, rig.pose.bones, mirror
        s.quat = {}
        ad = rig.animation_data or rig.animation_data_create()
        # constant base: closed fists, plus a pre-bend that tells the IK which way knees and elbows fold
        src = {}
        for n in (fist_from, '04_Test_Squat_Guard'):
            ad.action = bpy.data.actions[n]; ad.action_slot = ad.action.slots[0]; bpy.context.scene.frame_set(1); up()
            src[n] = {p.name: p.matrix_basis.copy() for p in s.P}
        ad.action = None
        for p in s.P: p.rotation_mode = 'QUATERNION'; p.matrix_basis = Matrix()
        for sd in ('.L', '.R'):
            for f in FINGERS:
                for i in (1, 2, 3): s.P[f'{f}_{i}{sd}'].matrix_basis = src[fist_from][f'{f}_{i}{sd}']
            for b in ('forearm', 'shin'):
                x = src['04_Test_Squat_Guard'][b + sd].to_quaternion().x
                s.P[b + sd].rotation_quaternion = Quaternion((1, 0, 0), math.radians(math.copysign(20, x)))
            for c in ('ik_hand', 'ik_foot'): s.P[c + sd]['IK'] = 1.0
        s.act = bpy.data.actions.new(name); s.act.use_fake_user = True; ad.action = s.act
        for p in s.P:
            if not p.name.startswith(('ik_', 'pole_', 'elbow.', 'hem.')) and p.name not in ('root', 'hips'): p.keyframe_insert('rotation_quaternion', frame=1)
            if 'IK' in p: p.keyframe_insert('["IK"]', frame=1)
        ad.action_slot = s.act.slots[0]; up()

    # mirrored clips (opposite lead foot) flip every value on the way in
    def _n(s, b): return b[:-1] + {'L': 'R', 'R': 'L'}[b[-1]] if s.m and b[-2:] in ('.L', '.R') else b
    def _v(s, v): v = Vector(v); return Vector((-v.x, v.y, v.z)) if s.m else v
    def _r(s, R): F = Matrix.Diagonal((-1, 1, 1)); return F @ R @ F if s.m else R

    def _key(s, bone, f, loc=None, q=None, ease=None):
        p = s.P[bone]; paths = []
        if loc is not None: p.location = loc; paths.append('location')
        if q is not None:
            last = s.quat.get(bone)
            if last and last.dot(q) < 0: q = -q
            s.quat[bone] = q; p.rotation_quaternion = q; paths.append('rotation_quaternion')
        for path in paths: p.keyframe_insert(path, frame=f)
        # a key without its own easing passes through smoothly. left alone, Blender copies the easing of the key before it
        for fc in s.curves():
            if f'"{bone}"' in fc.data_path:
                for k in fc.keyframe_points:
                    if abs(k.co.x - f) < .01: k.interpolation, k.easing = ease or ('BEZIER', 'AUTO')

    def curves(s): return [fc for l in s.act.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]

    def turn(s, bone, f, R, ease=None, loc=None):
        """rotate a bone relative to its posed parent, R given in armature axes"""
        b = s._n(bone); M = s.rig.data.bones[b].matrix_local.to_3x3(); q = (M.inverted() @ s._r(R) @ M).to_quaternion()
        s._key(b, f, None if loc is None else M.inverted() @ s._v(loc), q, ease)

    def hips(s, f, loc, yaw=0, pitch=0, side=0, ease=None):
        """loc is the pelvis position on the stage"""
        s.turn('hips', f, euler(yaw, pitch, side), ease, Vector(loc) - s.rig.data.bones['hips'].head_local)

    def torso(s, f, yaw=0, pitch=0, side=0, ease=None):
        for b, w in SPINE: s.turn(b, f, euler(yaw * w, pitch * w, side * w), ease)

    def place(s, bone, f, M3, head, ease=None):
        """put a control at an armature-space position with an armature-space orientation"""
        b = s._n(bone); R = s.rig.data.bones[b].matrix_local; T = Matrix.Translation(s._v(head)) @ M3.to_4x4(); L = R.inverted() @ T
        s._key(b, f, L.to_translation(), L.to_quaternion(), ease)

    def hand(s, sd, f, wrist, point, palm, ease=None):
        """wrist position, direction of the knuckles, direction of the palm"""
        y = s._v(point).normalized(); z = s._v(palm); z = (z - y * z.dot(y)).normalized(); x = y.cross(z)
        s.place('ik_hand' + sd, f, Matrix((x, y, z)).transposed(), wrist, ease)

    def foot(s, sd, f, ball, yaw=0, heel=0, lift=0, ease=None):
        """ball of the foot on the floor (x, y); heel raises around it in degrees, lift raises the whole foot"""
        b = s.rig.data.bones['foot' + sd]; d = b.tail_local - b.head_local; d.z = 0; d.normalize(); ax = Vector((0, 0, 1)).cross(d)
        R = Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(math.radians(heel), 3, ax)
        ank = Vector((ball[0], ball[1], b.tail_local.z + lift)) + R @ (b.head_local - b.tail_local)
        s.place('ik_foot' + sd, f, s._r(R) @ s.rig.data.bones[s._n('ik_foot' + sd)].matrix_local.to_3x3(), ank, ease)
        s.turn('toes' + sd, f, Matrix.Rotation(math.radians(-heel), 3, ax), ease)

    def pole(s, limb, f, at, ease=None):
        b = s._n('pole_' + limb); s._key(b, f, s.rig.data.bones[b].matrix_local.inverted() @ s._v(at), None, ease)

    def gaze(s, frames, yaw=0, pitch=0, neck=None):
        """hold the head on the target while the body turns under it. pitch may be a dict per frame.
        neck: its own lean in degrees (number or dict), otherwise it shares the head's turn"""
        sc = bpy.context.scene; keep = {}
        for f in sorted(frames):
            sc.frame_set(f); up(); U = s.P['upper_chest']; body = U.matrix.to_3x3() @ U.bone.matrix_local.to_3x3().inverted()
            t = pitch[f] if isinstance(pitch, dict) else pitch
            n = neck.get(f) if isinstance(neck, dict) else neck
            keep[f] = (body.inverted() @ s._r(euler(yaw, t))).to_quaternion(), None if n is None else (body.inverted() @ s._r(euler(yaw - 10, n))).to_quaternion()
        for f, (q, n) in keep.items():
            half = n or Quaternion().slerp(q, .45); rest = half.inverted() @ q
            for b, r in (('neck', half), ('head', rest)):
                M = s.rig.data.bones[b].matrix_local.to_3x3(); s._key(b, f, None, (M.inverted() @ r.to_matrix() @ M).to_quaternion())
