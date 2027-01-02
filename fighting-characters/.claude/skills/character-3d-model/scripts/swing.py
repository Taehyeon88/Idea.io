"""follow-through for coat, hair and sash: a small particle chain per swing chain (gravity, lag, leg collisions), baked to keys.
settle(): one still pose. bake(): a clip, optionally looping. Re-run after changing body keys; it only touches swing bones"""
import bpy, math
import numpy as np
from mathutils import Vector, Quaternion

# prefix: (stiffness towards the hanging shape, damping, how much the parent's tilt is followed, collision padding,
#          share of the body's own travel carried along, largest bend away from the hanging shape in degrees)
STYLE = {'coat': (.055, .88, .25, .050, .72, 50), 'sleeve': (.070, .86, .35, .06, .80, 28), 'hair': (.080, .86, .30, .015, .75, 30), 'sash': (.080, .86, .20, .020, .65, 48)}
# a run on the spot: degrees the hanging shape is blown back per metre per second she travels
WIND = {'coat': 6.5, 'sleeve': 6.5, 'hair': 12.5, 'hair_B': 14., 'sash': 5.}
# the long hair (hair_B) leaves the head in one curve: share of that angle from its first bone to its last
CURVE = (.42, .92, 1.12, 1.22)
# while she speeds up or brakes: share of the lean a loosely hanging cloth would take. back at the start, forward when she stops
PULL = {'coat': .32, 'sleeve': .32, 'hair': .30, 'sash': .6}
# stand: the coat was drawn in the fighting stance, where the calves hold its end out behind her. degrees the last part of each chain is laid back when she stands upright, or the hem rolls in under it
DROP = {'coat_R': 28, 'coat_B': 24}
# in the air: degrees the hanging shape is lifted per metre per second she falls, and the most it is ever lifted
LIFT = {'coat': (7., 70), 'sleeve': (7., 70), 'hair': (11., 85), 'sash': (8., 70)}
CAPS = [('thigh', 'shin', .118), ('shin', 'foot', .118), ('hips', 'spine', .150), ('spine', 'upper_chest', .125)]


def chains(rig):
    out = {}
    for b in rig.data.collections['Swing'].bones: out.setdefault(b.name.rsplit('_', 1)[0], []).append(b.name)
    return {k: sorted(v) for k, v in out.items()}


class Sim:
    def __init__(s, rig, speed=0., tied=False, low=.13, stand=False):
        """speed: metres per second she travels while the clip runs on the spot. above 0 the cloth streams back and makes room for swinging arms. tied: the empty sleeves never part from the coat. low: how near the floor the end of the coat's bones may come. the hem hangs up to 18 cm below it. stand: see DROP"""
        s.rig = rig; s.speed = speed; s.breeze = 0.; s.tied = tied; s.low = low; s.stand = stand; s.gain = 0.; s.vary = False; s.still = {}; s.phase = s.fall = s.air = 0.; s.lay = False; s.C = chains(rig); s.B = rig.data.bones; s.p = {}; s.old = {}; s.last = {}
        s.rest = {k: [s.B[n].head_local.copy() for n in v] + [s.B[v[-1]].tail_local.copy()] for k, v in s.C.items()}; s.caps = []
        for a, b, r in CAPS:
            for sd in (('.L', '.R') if a in ('thigh', 'shin') else ('',)): s.caps.append((a + sd, b + sd, r))

    def wind(s, k): t = k.split('_')[0]; return WIND.get(k, WIND[t]) * (s.speed + (0 if t == 'hair' else s.breeze)) + min(LIFT[t][0] * s.fall, LIFT[t][1]) + PULL[t] * math.degrees(math.atan(s.gain / 9.8))      # degrees

    @property
    def run(s): return min(1, s.speed / 1.5)      # 0 standing, 1 running: how far the cloth obeys the rules of the run

    def target(s, k, blown=True):
        par = s.B[s.C[k][0]].parent.name; M = s.rig.pose.bones[par].matrix @ s.B[par].matrix_local.inverted(); q = M.to_quaternion(); f = STYLE[k.split('_')[0]][2]
        t = 2 * math.atan2(q.z, q.w); yaw = Quaternion((0, 0, 1), t); q = yaw.slerp(q if yaw.dot(q) > 0 else -q, f); r = s.rest[k]
        if blown and (s.speed or s.breeze or s.fall or s.gain): q = Quaternion((1, 0, 0), math.radians(s.wind(k))) @ q
        p0 = M @ r[0]; out = [p0 + q @ (x - r[0]) for x in r]
        if s.stand and k in DROP: out[-1] = out[-2] + yaw @ Quaternion((1, 0, 0), math.radians(DROP[k])) @ yaw.inverted() @ (out[-1] - out[-2])
        return out

    def wave(s, t, full):
        """the streaming hair bends little at the nape and more towards the tips. a ripple runs down it, one per step"""
        out = t[:1]; share = np.interp(np.linspace(0, 1, len(t) - 1), np.linspace(0, 1, len(CURVE)), CURVE)
        for i in range(1, len(t)): out.append(out[-1] + Quaternion((1, 0, 0), math.radians(full * (float(share[i - 1]) - 1) + 11 * s.run * i / (len(t) - 1) * math.sin(2 * s.phase - 1.1 * i))) @ (t[i] - t[i - 1]))
        return out

    def step(s, n=1):
        T = {k: s.wave(s.target(k), s.wind(k)) if (s.speed or s.fall or s.gain) and k.startswith('hair_B') else s.target(k) for k in s.C}; P = s.rig.pose.bones; caps = [(P[a].head.copy(), P[b].head.copy(), r) for a, b, r in s.caps]
        q = (P['hips'].matrix.to_3x3() @ s.B['hips'].matrix_local.to_3x3().inverted()).to_quaternion(); s.yaw = Quaternion((0, 0, 1), 2 * math.atan2(q.z, q.w))
        arms = s.arms() if s.speed else {}
        for k, t in T.items():
            st, dm, _, pad, carry, bend = STYLE[k.split('_')[0]]; bend = math.radians(bend); st *= 1 + .2 * s.fall; carry += (.45 - carry) * s.run if k.startswith('hair_B') else 0
            if k not in s.p: s.p[k] = [x.copy() for x in t]; s.old[k] = [x.copy() for x in t]
            p, o = s.p[k], s.old[k]; L = [(b - a).length for a, b in zip(s.rest[k], s.rest[k][1:])]
            r0 = s.rest[k]; cp = k.startswith('coat') and abs(r0[0].x) > .02; o_ = Vector((r0[1].x * 1.2, .25, 0)) if cp else Vector((r0[1].x * 2.2, r0[1].y, 0)); wide = (.45, 1.) if abs(r0[0].x) < .02 and k.startswith('coat') else (1., .6) if k.startswith('coat') else (1., 1.); yaw = s.yaw; side = (yaw @ o_).normalized(); lean = 2.5 if k.startswith('coat') else .6
            last = s.last.get(k, t); s.last[k] = t; still = s.target(k, False); was = s.still.get(k, still); s.still[k] = still
            if s.vary: t_, last = still, was      # a changing wind is not a movement of the body: the cloth has to follow it by itself
            else: t_ = t
            for i in range(1, len(p)): m = (t_[i] - last[i]) * carry; p[i] += m; o[i] += m      # most of a lunge is shared by the cloth, the rest is lag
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
                    p[i].z = max(p[i].z, s.low if k.startswith('coat') else .02); d = p[i] - p[i - 1]; p[i] = p[i - 1] + d * (L[i - 1] / max(d.length, 1e-6))
                if k[-1] in arms and k.startswith('coat'):
                    s.clear(p, *arms[k[-1]], s.run)
                    for i in range(1, len(p)): d = p[i] - p[i - 1]; p[i] = p[i - 1] + d * (L[i - 1] / max(d.length, 1e-6))
        s.between(caps[:4])
        if s.low > .13: s.lift()
        firm = 1 if s.tied else max(s.run, s.air)
        if firm: s.ride('coat_L', 'sleeve_L', firm); s.ride('coat_R', 'sleeve_R', firm)      # the empty sleeves move with the coat, so lines drawn across both stay whole
        free = max(s.run, min(1, s.fall / 2))      # in a run or a fall the hair flies up off her back and settles on it again afterwards
        if s.lay and free < 1: s.ride('coat_B', 'hair_B', 1 - free)      # left to itself the hair cuts through the coat
        if free: s.over(free)

    def lift(s):
        """the coat ends above the floor: a part that would hang lower is laid out to the side it already leans to"""
        for k in s.p:
            if not k.startswith('coat'): continue
            p, r = s.p[k], s.rest[k]
            for i in range(1, len(p)):
                l = (r[i] - r[i - 1]).length; d = p[i] - p[i - 1]; d = d * (l / max(d.length, 1e-6)); p[i] = p[i - 1] + d; need = s.low + (r[i].z - r[-1].z) * .8
                if p[i].z < need:
                    z = max(-l, min(l, need - p[i - 1].z)); h = Vector((d.x, d.y, 0)) + s.yaw @ Vector((r[1].x, .3, 0)).normalized() * .02; p[i] = p[i - 1] + h.normalized() * math.sqrt(max(0, l * l - z * z)) + Vector((0, 0, z))

    def arms(s):
        """per side: the direction the coat gives way (back and a little outwards) and points along the arm with their thickness"""
        P = s.rig.pose.bones; R = P['upper_chest'].matrix.to_3x3() @ s.B['upper_chest'].matrix_local.to_3x3().inverted(); out = {}
        for sd, x in (('L', .6), ('R', -.6)):
            a, b, c, d = (P[n + '.' + sd].head for n in ('upper_arm', 'forearm', 'hand', 'middle_1')); out[sd] = ((R @ Vector((x, .8, 0))).normalized(), [(a.lerp(b, .7), .055), (b.copy(), .055), (b.lerp(c, .5), .050), (c.copy(), .045), (d.copy(), .050)])
        return out

    def clear(s, p, n, pts, w=1):
        """the coat hangs over the arms: wherever an arm swings back past it, the cloth at that height moves behind the arm"""
        for x, r in pts:
            i = next((i for i in range(1, len(p)) if p[i].z <= x.z), None)
            if not i or x.z > p[0].z: continue
            t = (p[i - 1].z - x.z) / max(p[i - 1].z - p[i].z, 1e-6); g = r - (p[i - 1].lerp(p[i], t) - x).dot(n)
            if g <= 0: continue
            g *= w
            if i == 1: p[1] += n * min(g / max(t, .45), .30)
            else: p[i - 1] += n * g; p[i] += n * g

    def ride(s, c, k, w=1):
        """chain k lies on coat chain c and moves with it. w: how firmly"""
        if c not in s.p or k not in s.p: return
        p, r = s.p[c], s.rest[c]; q = s.p[k]; R = s.rest[k]; own = [x.copy() for x in q]
        for i in range(1, len(q)):
            if R[i].z > r[0].z: continue      # above the coat
            j = next((j for j in range(1, len(r)) if r[j].z <= R[i].z), len(r) - 1); a, b = r[j] - r[j - 1], p[j] - p[j - 1]; q[i] = p[j - 1] + a.rotation_difference(b) @ (R[i] - r[j - 1])
            if w < 1: q[i] = own[i].lerp(q[i], w)
        for i in range(1, len(q)): d = q[i] - q[i - 1]; q[i] = q[i - 1] + d * ((R[i] - R[i - 1]).length / max(d.length, 1e-6))

    def over(s, w=1):
        """the streaming hair stays above the coat: where an arm lifts the coat, the hair is lifted with it"""
        p, o, r = s.p.get('hair_B'), s.old.get('hair_B'), s.rest.get('hair_B')
        if not p: return
        was = [x.copy() for x in p]
        for _ in range(2):
            for i in range(1, len(p)):
                for c, pad in (('coat_R', .030), ('coat_L', .030), ('coat_B', .015)):
                    if c not in s.p: continue
                    best = None
                    for a, b in zip(s.p[c], s.p[c][1:]):      # nearest part of the coat, seen from the side
                        d = Vector((0, b.y - a.y, b.z - a.z)); l = max(d.length, 1e-6); d /= l; e = Vector((0, p[i].y - a.y, p[i].z - a.z)); t = e.dot(d); h = (e - d * max(0, min(l, t))).length
                        if best is None or h < best[0]: best = (h, e, d, t)
                    _, e, d, t = best; g = pad - e.dot(Vector((0, -d.z, d.y)))
                    if t > -.02 and g > 0: p[i] += Vector((0, -d.z, d.y)) * g * .7 * w
                d = p[i] - p[i - 1]; p[i] = p[i - 1] + d * ((r[i] - r[i - 1]).length / max(d.length, 1e-6))
        for i in range(1, len(p)): o[i] += p[i] - was[i]      # moved aside, not thrown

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
                for i in range(1, len(q)): q[i].z = max(q[i].z, s.low); d = q[i] - q[i - 1]; q[i] = q[i - 1] + d * ((R[i] - R[i - 1]).length / max(d.length, 1e-6))

    def quats(s):
        out = {}
        for k, names in s.C.items():
            par = s.B[names[0]].parent; M = s.rig.pose.bones[par.name].matrix.to_3x3(); R = par.matrix_local.to_3x3()
            for i, n in enumerate(names):
                b = s.B[n].matrix_local.to_3x3(); I = M @ (R.inverted() @ b); d = I.inverted() @ (s.p[k][i + 1] - s.p[k][i]); q = Vector((0, 1, 0)).rotation_difference(d); out[n] = q; M = I @ q.to_matrix(); R = b
        return out


def falls(rig, first, last, loop=False):
    """how fast she drops in every frame, metres per second. 0 unless both feet are off the floor. after the landing the air under the cloth runs out over a few frames.
    second value: 0 on the floor, 1 in the air"""
    if last - first < 2: return {}
    sc = bpy.context.scene; P = rig.pose.bones; feet = [n + s for n in ('foot', 'toes') for s in ('.L', '.R') if n + s in P]; H, Z = [], []
    if not feet: return {}
    for f in range(first, last + 1): sc.frame_set(f); bpy.context.view_layer.update(); H.append(P['hips'].head.z); Z.append(min(min(P[n].head.z, P[n].tail.z) for n in feet))
    floor = min(Z[0], min(min(rig.data.bones[n].head_local.z, rig.data.bones[n].tail_local.z) for n in feet))      # the clip may start in the air
    if loop: H, Z = H[:-1] + H, Z[:-1] + Z      # one round ahead, so the air left over at the seam is known
    H, Z = np.array(H), np.array(Z); air = np.clip((Z - floor - .05) / .10, 0, 1); v = np.maximum(0, -np.gradient(H)) * sc.render.fps * air
    for i in range(1, len(v)): v[i] = max(v[i], v[i - 1] * .8 if v[i - 1] > .05 else 0); air[i] = max(min(air[i], air[i - 1] + .2), min(1, v[i] / 2))
    n = last - first + 1; return {first + i: (float(a), float(b)) for i, (a, b) in enumerate(zip(v[-n:], air[-n:]))}


def outside(rig, s, frames, hair='hair_B', coat='coat_B'):
    """after a jump hair and coat settle separately and the tips sink through the coat. lift them back to where they lie in the first frame"""
    if hair not in s.C or coat not in s.C: return
    P = rig.pose.bones; line = lambda k: [P[n].head.copy() for n in s.C[k]] + [P[s.C[k][-1]].tail.copy()]; need = None
    def gap(p, c):      # seen from the side: how far p lies behind the coat, and the way out
        best = None
        for a, b in zip(c, c[1:]):
            d = Vector((0, b.y - a.y, b.z - a.z)); l = max(d.length, 1e-6); d /= l; e = Vector((0, p.y - a.y, p.z - a.z)); h = (e - d * max(0, min(l, e.dot(d)))).length; n = Vector((0, -d.z, d.y))
            if best is None or h < best[0]: best = (h, e.dot(n), n)
        return best[1:]
    for f in frames:
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update(); q, c = line(hair), line(coat); r = s.rest[hair]
        if need is None: need = [gap(x, c)[0] for x in q]; continue
        for _ in range(3):
            for i in range(1, len(q)):
                g, n = gap(q[i], c)
                if g < need[i]: q[i] += n * (need[i] - g)
                d = q[i] - q[i - 1]; q[i] = q[i - 1] + d * ((r[i] - r[i - 1]).length / max(d.length, 1e-6))
        s.p = {k: line(k) for k in s.C}; s.p[hair] = q; z = s.quats()
        for n in s.C[hair]: b = P[n]; was = b.rotation_quaternion.copy(); b.rotation_quaternion = z[n] if z[n].dot(was) > 0 else -z[n]; b.keyframe_insert('rotation_quaternion', frame=f)


def aside(rig, frames, coat, sleeve, hold=(), chain='sleeve_L', most=.14):
    """a high kick turns the hips so far that the coat is pressed through the empty sleeve behind it, and the sleeve shows on the lining.
    coat, sleeve: the two meshes. the sleeve is moved out until no more of it lies inside the coat than in the first frame. hold: see bake"""
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene; P = rig.pose.bones; names = sorted(b.name for b in rig.data.collections['Swing'].bones if b.name.startswith(chain)); show = [(m, m.show_viewport) for o in (coat, sleeve) for m in o.modifiers]; hid = [(o, o.hide_viewport) for o in (coat, sleeve)]
    for o, _ in hid: o.hide_viewport = False
    for m, _ in show: m.show_viewport = m.type == 'ARMATURE'
    g = {x.index for x in sleeve.vertex_groups if x.name in names}; loose = [v.index for v in sleeve.data.vertices if sum(w.weight for w in v.groups if w.group in g) > .9]
    def inside():      # the loose points of the sleeve that lie in the coat
        d = bpy.context.evaluated_depsgraph_get(); t = BVHTree.FromObject(coat, d); e = sleeve.evaluated_get(d).data; out = set()
        for i in loose:
            p = e.vertices[i].co; at, n, _, _ = t.find_nearest(p)
            if (at - p).dot(n) > .003: out.add(i)
        return out
    def turn(f, by):
        sc.frame_set(f); bpy.context.view_layer.update(); p = [P[n].head.copy() for n in names] + [P[names[-1]].tail.copy()]; L = [(b - a).length for a, b in zip(p, p[1:])]
        for i in range(1, len(p)): p[i] += by * min(1, i / 1.5); d = p[i] - p[i - 1]; p[i] = p[i - 1] + d * (L[i - 1] / d.length)
        for i, n in enumerate(names): b = P[n]; h = b.matrix.to_3x3(); q = (h.inverted() @ (p[i + 1] - p[i])); b.rotation_quaternion = b.rotation_quaternion @ Vector((0, 1, 0)).rotation_difference(q); bpy.context.view_layer.update()
    frames = sorted(frames); sc.frame_set(frames[0]); known = inside(); far = np.linspace(0, most, 8); chest = P['upper_chest']; W, K = [], []
    for f in frames:      # the shortest way out, to her left and a little back
        sc.frame_set(f); bpy.context.view_layer.update(); w = chest.matrix.to_3x3() @ chest.bone.matrix_local.to_3x3().inverted() @ Vector((1, .35, 0)); w.z = 0; w.normalize(); W.append(w); n = []
        for x in far:
            if x: turn(f, w * float(x))
            n.append(len(inside() - known))
            if n[-1] < 2: break
        K.append(far[next(i for i, c in enumerate(n) if c <= min(n) + 1)])
    go = [i for i, f in enumerate(frames) if f not in hold]; top = np.array([max(K[j] for j in go[max(0, i - 1):i + 2]) for i in range(len(go))]); size = np.convolve(np.pad(top, 2, 'edge'), [.1, .2, .4, .2, .1], 'valid'); size[0] = size[-1] = 0
    at = [max(j for j, g in enumerate(go) if g <= i) for i in range(len(frames))]; size, W = [size[j] for j in at], [W[go[j]] for j in at]      # it stands still in the hitstop
    for f, w, x in zip(frames, W, size):
        if x < 1e-4: continue
        turn(f, w * float(x))
        for n in names: P[n].keyframe_insert('rotation_quaternion', frame=f)
    for m, v in show: m.show_viewport = v
    for o, v in hid: o.hide_viewport = v
    print('aside', chain, 'by', [round(float(x) * 100) for x in size], 'cm')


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


def bake(rig, act, first, last, loop=False, every=2, home=0, speed=0., stride=0., before=None, after=None, tied=False, hold=(), breeze=0., low=.13, stand=False):
    """every: key spacing in frames. loop: run the clip a few times and keep the last round, so the seam closes. last shows the first pose again.
    hold: frames in which the game stands still for a hit. the cloth stands still with the body
    breeze: metres per second of a walk on the spot, or a list with one value per frame. only the coat and the sash trail, the hair stays on her back
    speed: metres per second of a run on the spot. a list when it changes, one value per frame. stride: metres in one round of the run. tied, low, stand: see Sim
    before, after: the looping clips she comes from and goes into, (action, first, last, speed). the cloth arrives moving as in the first and leaves as in the second
    home: over the last frames ease the cloth into its first shape, so a clip that returns to its start hands over without a pop"""
    sc = bpy.context.scene; use(rig, act); names = [n for v in chains(rig).values() for n in v]; wipe(act, names); V = list(speed) if hasattr(speed, '__len__') else None; s = Sim(rig, V[0] if V else speed, tied, low, stand); s.lay = True; K = {}; B = list(breeze) if hasattr(breeze, '__len__') else None; s.breeze = B[0] if B else breeze; fall = falls(rig, first, last, loop) if not speed else {}
    if V: gain = np.gradient(V) * sc.render.fps; gone = np.concatenate([[0], np.cumsum((np.array(V[1:]) + V[:-1]) / 2)]) / sc.render.fps; gone -= gone[-1] if V[-1] > V[0] else 0      # the ripple in the hair counts from where the run is joined
    if before:
        b, f0, f1, s.speed = before; use(rig, b); sc.frame_set(f0); bpy.context.view_layer.update(); s.step(240)
        for r in range(8 if s.speed else 3):
            for f in range(f0, f1): sc.frame_set(f); s.phase = 2 * math.pi * (f - f0) / (f1 - f0); s.step(1)
        use(rig, act)
    else: sc.frame_set(first); bpy.context.view_layer.update(); s.step(240)
    for r in range((8 if speed else 3) if loop else 1):
        for f in range(first, last + (not loop)):      # the last pose is the first one: stepping both would make the cloth stutter
            sc.frame_set(f); s.fall, s.air = fall.get(f, (0., 0.)); s.phase = 2 * math.pi * (f - first) / max(last - first, 1)
            if V: s.vary = True; s.speed, s.gain, s.phase = V[f - first], float(gain[f - first]), 2 * math.pi * gone[f - first] / stride
            if B: s.vary = True; s.breeze = B[f - first]
            if f not in hold: s.step(1)
            if (f - first) % every == 0 or f == last: K[f] = s.quats()
    if loop: K[last] = K[first]
    goal = {}
    if after:      # its last frames lead into its first one: the cloth joins that movement, not only the pose
        b, f0, f1 = after[:3]; use(rig, b)
        for f in K:
            if last - f < home: sc.frame_set(f1 - (last - f)); goal[f] = {n: rig.pose.bones[n].rotation_quaternion.copy() for n in names}
        use(rig, act)
    lead = {}
    if before:      # the first frame is exactly the frame she comes from. the small difference fades out
        use(rig, before[0]); sc.frame_set(before[1])
        for n in names: q = rig.pose.bones[n].rotation_quaternion.copy(); lead[n] = q @ K[first][n].inverted(); lead[n] = lead[n] if lead[n].w >= 0 else -lead[n]
        use(rig, act)
    prev = {}
    for f in sorted(K):
        w = max(0, 1 - (last - f) / home) if home and not loop else 0; w = w * w * (3 - 2 * w)
        for n, q in K[f].items():
            if w: z = goal[f][n] if after else K[first][n]; q = q.slerp(z if q.dot(z) > 0 else -z, w)
            if lead and f - first < 8: q = Quaternion().slerp(lead[n], 1 - (f - first) / 8) @ q
            if n in prev and prev[n].dot(q) < 0: q = -q
            prev[n] = q; p = rig.pose.bones[n]; p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = q; p.keyframe_insert('rotation_quaternion', frame=f)
    if any(a > 0 for a, _ in fall.values()): outside(rig, s, sorted(K))
    return sorted(K)
