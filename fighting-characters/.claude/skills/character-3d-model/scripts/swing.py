"""follow-through for coat, hair and sash: a small particle chain per swing chain (gravity, lag, leg collisions), baked to keys.
settle(): one still pose. bake(): a clip, optionally looping. Re-run after changing body keys; it only touches swing bones"""
import bpy, math
import numpy as np
from mathutils import Vector, Quaternion

# prefix: (stiffness towards the hanging shape, damping, how much the parent's tilt is followed, collision padding,
#          share of the body's own travel carried along, largest bend away from the hanging shape in degrees)
STYLE = {'coat': (.055, .88, .25, .050, .72, 50), 'sleeve': (.070, .86, .35, .06, .80, 28), 'hair': (.080, .86, .30, .015, .75, 30), 'sash': (.080, .86, .20, .020, .65, 48)}
CAPS = [('thigh', 'shin', .118), ('shin', 'foot', .118), ('hips', 'spine', .150), ('spine', 'upper_chest', .125)]


def chains(rig):
    out = {}
    for b in rig.data.collections['Swing'].bones: out.setdefault(b.name.rsplit('_', 1)[0], []).append(b.name)
    return {k: sorted(v) for k, v in out.items()}


class Sim:
    def __init__(s, rig, legs=True):
        s.rig = rig; s.C = chains(rig); s.B = rig.data.bones; s.p = {}; s.old = {}; s.last = {}
        s.rest = {k: [s.B[n].head_local.copy() for n in v] + [s.B[v[-1]].tail_local.copy()] for k, v in s.C.items()}; s.caps = []
        for a, b, r in CAPS:
            for sd in (('.L', '.R') if a in ('thigh', 'shin') else ('',)): s.caps.append((a + sd, b + sd, r))

    def target(s, k):
        par = s.B[s.C[k][0]].parent.name; M = s.rig.pose.bones[par].matrix @ s.B[par].matrix_local.inverted(); q = M.to_quaternion(); f = STYLE[k.split('_')[0]][2]
        t = 2 * math.atan2(q.z, q.w); yaw = Quaternion((0, 0, 1), t); q = yaw.slerp(q if yaw.dot(q) > 0 else -q, f); r = s.rest[k]; p0 = M @ r[0]; return [p0 + q @ (x - r[0]) for x in r]

    def step(s, n=1):
        T = {k: s.target(k) for k in s.C}; P = s.rig.pose.bones; caps = [(P[a].head.copy(), P[b].head.copy(), r) for a, b, r in s.caps]
        q = (P['hips'].matrix.to_3x3() @ s.B['hips'].matrix_local.to_3x3().inverted()).to_quaternion(); s.yaw = Quaternion((0, 0, 1), 2 * math.atan2(q.z, q.w))
        for k, t in T.items():
            st, dm, _, pad, carry, bend = STYLE[k.split('_')[0]]; bend = math.radians(bend)
            if k not in s.p: s.p[k] = [x.copy() for x in t]; s.old[k] = [x.copy() for x in t]
            p, o = s.p[k], s.old[k]; L = [(b - a).length for a, b in zip(s.rest[k], s.rest[k][1:])]
            r0 = s.rest[k]; cp = k.startswith('coat') and abs(r0[0].x) > .02; o_ = Vector((r0[1].x * 1.2, .25, 0)) if cp else Vector((r0[1].x * 2.2, r0[1].y, 0)); wide = (.45, 1.) if abs(r0[0].x) < .02 and k.startswith('coat') else (1., .6) if k.startswith('coat') else (1., 1.); yaw = s.yaw; side = (yaw @ o_).normalized(); lean = 2.5 if k.startswith('coat') else .6
            last = s.last.get(k, t); s.last[k] = t
            for i in range(1, len(p)): m = (t[i] - last[i]) * carry; p[i] += m; o[i] += m      # most of a lunge is shared by the cloth, the rest is lag
            for _ in range(n):
                p[0] = t[0].copy()
                for i in range(1, len(p)):
                    v = (p[i] - o[i]) * dm; o[i] = p[i].copy(); p[i] = p[i] + v + (t[i] - p[i]) * st * (1.6 if i == 1 else 1)
                    a_, b_ = t[i] - t[i - 1], p[i] - p[i - 1]; w = a_.angle(b_, 0)
                    if w > bend: p[i] = p[i - 1] + (a_.rotation_difference(b_).slerp(Quaternion(), 1 - bend / w) @ a_)
                    for a, b, r in caps * (3 if k.startswith('coat') else 1) if not k.startswith('sleeve') else ():
                        if k.startswith('hair') and r < .12: continue
                        ab = b - a; u = max(0, min(1, (p[i] - a).dot(ab) / ab.length_squared)); c = a + ab * u; d = p[i] - c; l = yaw.inverted() @ d; l.x *= wide[0]; l.y *= wide[1]; dist = l.length      # the back panel is wide: it meets a leg sooner
                        if dist < r + pad:      # push out, away from the body rather than between the legs
                            e = (d.normalized() if d.length > 1e-5 else side) + side * lean; p[i] = p[i] + e.normalized() * min(r + pad - dist, .05)
                        if k.startswith('coat') and i > 1:      # the cloth between two joints must clear the leg as well
                            h = (p[i] + p[i - 1]) / 2; u = max(0, min(1, (h - a).dot(ab) / ab.length_squared)); d = h - (a + ab * u); l = yaw.inverted() @ d; l.x *= wide[0]; l.y *= wide[1]
                            if l.length < r + pad: e = (d.normalized() if d.length > 1e-5 else side) + side * lean; p[i] = p[i] + e.normalized() * min(r + pad - l.length, .05)
                    p[i].z = max(p[i].z, .13 if k.startswith('coat') else .02); d = p[i] - p[i - 1]; p[i] = p[i - 1] + d * (L[i - 1] / max(d.length, 1e-6))
        s.between(caps[:4])

    def between(s, caps, pad=.030):
        """a leg can slip between two coat chains without touching either: test the cloth spanning them and push both back"""
        for m, n in (('coat_B', 'coat_L'), ('coat_B', 'coat_R')):
            if m not in s.p or n not in s.p: continue
            A_, B_ = s.p[m], s.p[n]; back = s.yaw @ Vector((s.rest[n][1].x * .6, .30, 0)); back.normalize()
            for _ in range(4):
                for i in range(1, min(len(A_), len(B_))):
                    for t in (.2, .35, .5, .65, .8):
                        for a, b, r in caps:
                            for h in (A_[i].lerp(B_[i], t), (A_[i] + A_[i - 1]).lerp(B_[i] + B_[i - 1], t) / 2):
                                ab = b - a; u = max(0, min(1, (h - a).dot(ab) / ab.length_squared)); d = h - (a + ab * u); g = r + pad - d.length
                                if g > 0: e = back * min(g + max(0, -d.dot(back)), .04); A_[i] += e * (1 - t) * 1.4; B_[i] += e * t * 1.4
            for k in (m, n):
                q, R = s.p[k], s.rest[k]
                for i in range(1, len(q)): q[i].z = max(q[i].z, .13); d = q[i] - q[i - 1]; q[i] = q[i - 1] + d * ((R[i] - R[i - 1]).length / max(d.length, 1e-6))

    def quats(s):
        out = {}
        for k, names in s.C.items():
            par = s.B[names[0]].parent; M = s.rig.pose.bones[par.name].matrix.to_3x3(); R = par.matrix_local.to_3x3()
            for i, n in enumerate(names):
                b = s.B[n].matrix_local.to_3x3(); I = M @ (R.inverted() @ b); d = I.inverted() @ (s.p[k][i + 1] - s.p[k][i]); q = Vector((0, 1, 0)).rotation_difference(d); out[n] = q; M = I @ q.to_matrix(); R = b
        return out


def wipe(act, names):
    for l in act.layers:
        for st in l.strips:
            for cb in st.channelbags:
                for f in list(cb.fcurves):
                    if any(f'"{n}"' in f.data_path for n in names): cb.fcurves.remove(f)


def use(rig, act): rig.animation_data.action = act; rig.animation_data.action_slot = act.slots[0]


def settle(rig, act, frame=1):
    use(rig, act); names = [n for v in chains(rig).values() for n in v]; wipe(act, names); bpy.context.scene.frame_set(frame); bpy.context.view_layer.update(); s = Sim(rig); s.step(240)
    for n, q in s.quats().items(): p = rig.pose.bones[n]; p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = q; p.keyframe_insert('rotation_quaternion', frame=frame)


def bake(rig, act, first, last, loop=False, every=2, home=0):
    """every: key spacing in frames. loop: run the clip three times and keep the last round, so the seam closes.
    home: over the last frames ease the cloth into its first shape, so a clip that returns to its start hands over without a pop"""
    sc = bpy.context.scene; use(rig, act); names = [n for v in chains(rig).values() for n in v]; wipe(act, names); s = Sim(rig); K = {}
    sc.frame_set(first); bpy.context.view_layer.update(); s.step(240)
    for r in range(3 if loop else 1):
        for f in range(first, last + 1):
            sc.frame_set(f); s.step(1)
            if (f - first) % every == 0 or f == last: K[f] = s.quats()
    if loop: K[last] = K[first] if (last - first) % every == 0 else K[last]
    prev = {}
    for f in sorted(K):
        w = max(0, 1 - (last - f) / home) if home and not loop else 0; w = w * w * (3 - 2 * w)
        for n, q in K[f].items():
            if w: z = K[first][n]; q = q.slerp(z if q.dot(z) > 0 else -z, w)
            if n in prev and prev[n].dot(q) < 0: q = -q
            prev[n] = q; p = rig.pose.bones[n]; p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = q; p.keyframe_insert('rotation_quaternion', frame=f)
