"""drive arms and legs by the direction of their bones, frame by frame, through the IK controls.
everything is read and written in the clip's own sides, so a mirrored clip needs nothing special"""
import bpy, math
import numpy as np
from mathutils import Matrix, Vector

STEP = ('LINEAR', 'AUTO')


def track(keys, fast=0):
    """smooth curve through {frame: value} that never swings past a key. fast: it leaves the first key at speed. 2 matches Blender's quadratic ease out, 3 the cubic one"""
    fs = sorted(keys); x = np.array(fs, float); y = np.array([np.atleast_1d(np.array(keys[f], float)) for f in fs]); h = np.diff(x)[:, None]; d = np.diff(y, axis=0) / h
    m = np.zeros_like(y); a, b = d[:-1], d[1:]; ok = a * b > 0; m[1:-1][ok] = (2 * a * b)[ok] / (a + b)[ok]
    if fast: m[0] = d[0] * fast
    def at(f):
        i = int(np.clip(np.searchsorted(x, f, 'right') - 1, 0, len(x) - 2)); t = min(1, max(0, (f - x[i]) / h[i, 0])); H = h[i, 0]
        return (2 * t**3 - 3 * t**2 + 1) * y[i] + (t**3 - 2 * t**2 + t) * H * m[i] + (3 * t**2 - 2 * t**3) * y[i + 1] + (t**3 - t**2) * H * m[i + 1]
    return at


def go(f): bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
def joint(c, bone): return c._v(c.P[c._n(bone)].head)
def turned(c, bone): b = c.P[c._n(bone)]; return c._r(b.matrix.to_3x3() @ b.bone.matrix_local.to_3x3().inverted())
def unit(v): return Vector(v).normalized()


def bend(c, limb, joint_bone, f, root, mid, end, out):
    """point the pole so that the elbow or knee really comes to `mid`. the rig's pole angle is a little off, so look where it went and turn the pole by the rest"""
    axis = (end - root).normalized(); at = mid + out; c.pole(limb, f, at, STEP)
    for _ in range(2):
        go(f); a, b = (v - axis * v.dot(axis) for v in (joint(c, joint_bone) - root, mid - root))
        if min(a.length, b.length) < .01: return
        at = root + Matrix.Rotation(math.atan2(axis.dot(a.cross(b)), a.dot(b)), 3, axis) @ (at - root); c.pole(limb, f, at, STEP)


def read_arm(c, sd, f):
    """upper arm, forearm, knuckles and palm as directions seen from the chest"""
    go(f); Q = turned(c, 'upper_chest').inverted(); s, e, w = (joint(c, b + sd) for b in ('upper_arm', 'forearm', 'hand')); M = c.P[c._n('ik_hand' + sd)].matrix
    return [Q @ (e - s).normalized(), Q @ (w - e).normalized(), Q @ c._v(M.col[1].to_3d()), Q @ c._v(M.col[2].to_3d())]


def arm(c, sd, keys, fast=0, shift=None):
    """keys: {frame: (upper arm, forearm, knuckles, palm)} seen from the chest. knuckles None: straight wrist. shift: {frame: metres the hand is moved on the stage}"""
    T = [track({f: unit(k[i] if k[i] is not None else k[1]) for f, k in keys.items()}, fast) for i in range(4)]; move = track(shift) if shift else None
    A, B = c.rig.data.bones['upper_arm' + sd].length, c.rig.data.bones['forearm' + sd].length
    for f in range(min(keys), max(keys) + 1):
        go(f); Q = turned(c, 'upper_chest'); u, v, k, p = (Q @ unit(t(f)) for t in T); s = joint(c, 'upper_arm' + sd); e = s + u * A; w = e + v * B
        if move: w = w + Vector(move(f))
        c.hand(sd, f, w, k, p, STEP); bend(c, 'arm' + sd, 'forearm' + sd, f, s, e, w, (e - (s + w) / 2).normalized() * .45)


def read_leg(c, sd, f):
    """thigh, front of the thigh, knee angle and the turn of the foot, on the stage"""
    go(f); h, k, a = (joint(c, b + sd) for b in ('thigh', 'shin', 'foot')); t, s = (k - h).normalized(), (a - k).normalized(); fold = t.angle(s); b = c.P[c._n('ik_foot' + sd)]
    return t, ((t * math.cos(fold) - s) / math.sin(fold)).normalized(), 180 - math.degrees(fold), c._r(b.matrix.to_3x3() @ b.bone.matrix_local.to_3x3().inverted())


def leg(c, sd, keys, first, last, point):
    """swing a leg through the air between two frames where the foot is already keyed on the floor.
    keys: {frame: (thigh, front of the thigh, knee angle)}. point: {frame: degrees the foot is stretched}"""
    ends = {f: read_leg(c, sd, f) for f in (first, last)}; full = {**{f: e[:3] for f, e in ends.items()}, **keys}
    T, N, K = (track({f: k[i] for f, k in full.items()}) for i in range(3)); P = track(point); A, B = c.rig.data.bones['thigh' + sd].length, c.rig.data.bones['shin' + sd].length
    for f in range(first + 1, last):
        go(f); h = joint(c, 'thigh' + sd); t = unit(T(f)); n = Vector(N(f)); n = (n - t * n.dot(t)).normalized(); fold = math.radians(180 - K(f)[0])
        s = t * math.cos(fold) - n * math.sin(fold); front = n * math.cos(fold) + t * math.sin(fold); k = h + t * A; a = k + s * B
        p = math.radians(P(f)[0]); toe = front * math.cos(p) + s * math.sin(p); sole = s * math.cos(p) - front * math.sin(p); R = Matrix((toe.cross(sole), -toe, -sole)).transposed()
        w = min(1, (f - first) / 5, (last - f) / 5); near = ends[first if f - first < last - f else last][3]; R = near.to_quaternion().slerp(R.to_quaternion(), w).to_matrix()
        b = c._n('ik_foot' + sd); c.place('ik_foot' + sd, f, c._r(R) @ c.rig.data.bones[b].matrix_local.to_3x3(), a, STEP)
        bend(c, 'leg' + sd, 'shin' + sd, f, h, k, a, (k - (h + a) / 2).normalized() * .5 if fold > .15 else n * .5)
