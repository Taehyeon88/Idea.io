"""blender -b <dummy.blend or the character model> -P build_intro.py -- <out.blend>
Torami Rei's entrance (draft): she is already there and in no hurry. she holds her neck with the right hand and cracks it to both sides, slips a cigarette into her mouth with the left
and lifts two fingers of the right. she does not light it herself: one of her men slips in from behind, bows, lights it with both hands and slips out. she never looks at him. she blows the smoke out and drops into her stance
the man is not here yet, only his beats are. she takes her time over every move and puts it down for good. only the cracks, the two fingers and the stance are sudden
when the cigarette, the sparks, the flame and the smoke come is in action['intro']: frames, read by whatever draws them"""
import bpy, json, math, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene, stance
from limbs import STEP, track
from rigkit import FINGERS, SPINE, Clip, euler
from mathutils import Matrix, Quaternion, Vector

out = scene.target(); sc = bpy.context.scene; rig = bpy.data.objects['Rig']; P, B = rig.pose.bones, rig.data.bones; up = bpy.context.view_layer.update
# ---- the beats. move these to change the rhythm ----
NECK, CRACK1, CRACK2, LET_GO = 40, 48, 84, 120     # the hand is on the neck. the head jerks to one side in two snaps, then to the other. the hand leaves
POCKET, LIPS = 150, 196                            # the far hand is in the pocket, puts the cigarette between the lips
CALL = 228                                         # two fingers of the near hand are up. the far hand goes back to the pocket and stays there
MAN = (214, 268, 322, 374)                         # her man sets off as her hand comes up, stands bowed at her far side with the lighter in both hands, turns to go, is gone
LIGHT, FLAME = 282, (282, 310)                     # his lighter catches, the flame burns from, to
PUFFS, LOWER = (298,), 252                         # she draws. her hand went down again before he was there: she only has to ask
BLOW, LINE = (330, 362), (334, 380)                # the smoke leaves her mouth. her line is said
FIGHT = 380; SNAP, END = FIGHT + 14, FIGHT + 40    # into the stance in 14 frames
CIG = Vector((-.010, -.146, 1.587)), Vector((-.24, -.90, -.37)).normalized(), .050      # on the head at rest: where the lips hold it, the way it points, its length
REAL = bpy.data.objects.get('Cigarette')      # the character model has its own, drawn between her lips
if REAL: v = [x.co for x in REAL.data.vertices]; a, b = (sum(k, Vector()) / 8 for k in (v[:8], v[-8:])); CIG = a, (b - a).normalized(), (b - a).length
TIP = CIG[0] + CIG[1] * CIG[2]

# 1. the trunk. (x, y, z), yaw, pitch, side of the pelvis. then the trunk on top of it. she comes from the left of the screen, +y
S = stance.HIPS; UP = (.005, .280, .918); stand = lambda dx=0, dy=0, dz=0, yaw=-30, pitch=0, side=0: (UP[0] + dx, UP[1] + dy, UP[2] + dz, yaw, pitch, side)
c = Clip(rig, 'Rei_Intro'); FREE = math.pi * 2 / 170      # one breath
hips = track({1: stand(), CRACK1: stand(), CRACK1 + 20: stand(dx=.010, side=1.5), CRACK2: stand(dx=.010, side=1.5), CRACK2 + 20: stand(dx=-.010, side=-1.5), LET_GO: stand(dx=-.010, side=-1.5), LET_GO + 22: stand(), FIGHT: stand(), SNAP: (S[0], S[1], S[2] - .012, -34, 2, 0), SNAP + 10: (*S, -34, 2, 0), END: (*S, -34, 2, 0)})
trunk = track({1: (-6, -2, 0), NECK - 24: (-6, -2, 0), NECK: (-3, -2, 0), CRACK1: (-3, -2, 0), CRACK1 + 20: (-3, 0, -4), CRACK2: (-3, 0, -4), CRACK2 + 20: (-3, -2, 4), LET_GO: (-3, -2, 4), LET_GO + 22: (-6, -2, 0), LIPS: (-4, -2, 0), FLAME[1]: (-4, -2, 0), BLOW[0]: (-6, -7, 0), BLOW[1]: (-6, -2, 0), FIGHT: (-6, -2, 0), SNAP: (stance.TURN, 1, 0), SNAP + 10: (stance.TURN, 0, 0), END: (stance.TURN, 0, 0)})
# shoulders: (forward, lifted). they stay down: only the arm that reaches up takes its own along
near = track({1: (0, -2), NECK - 24: (0, -2), NECK: (10, 5), LET_GO: (10, 5), LET_GO + 22: (0, -2), CALL - 28: (0, -2), CALL: (7, 0), LOWER: (7, 0), LOWER + 34: (0, -2), FIGHT: (0, -2), SNAP: (0, 0), END: (0, 0)})
far = track({1: (0, -2), POCKET + 8: (0, -2), LIPS: (8, 3), LIPS + 12: (8, 3), LIPS + 44: (0, -2), FIGHT: (0, -2), SNAP: (20, -16), END: (20, -16)})
for f in range(1, END + 1):
    h, t, n, a = hips(f), trunk(f), near(f), far(f); air = math.sin(f * FREE) * min(1, max(0, (FIGHT - f) / 20)); t[1] -= .7 * air; h[2] += .0015 * air      # she breathes, or she would look like a statue
    c.hips(f, h[:3], *h[3:], STEP); c.torso(f, *t, STEP); c.turn('clavicle.R', f, euler(n[0], 0, n[1]), STEP); c.turn('clavicle.L', f, euler(-a[0], 0, -a[1]), STEP)

# 2. the feet: ball x, y, yaw, heel, lift. both stand under the pelvis, or she leans. the rear one is already where the stance wants it, so only the lead foot steps
R0, L1 = stance.REAR, (.150, .150, -16, 0, 0)
FEET = {'.L': {1: L1, FIGHT: L1, FIGHT + 5: (.130, -.12, -15, 6, .065), FIGHT + 11: (*stance.LEAD[0], stance.LEAD[1], 0, 0), END: (*stance.LEAD[0], stance.LEAD[1], 0, 0)},
        '.R': {1: (*R0[0], R0[1], 0, 0), FIGHT: (*R0[0], R0[1], 0, 0), SNAP: (*R0[0], R0[1], R0[2], 0), END: (*R0[0], R0[1], R0[2], 0)}}
KNEE = {'.L': track({1: (-.02, -1.135, .55), FIGHT: (-.02, -1.135, .55), SNAP: (.08, -1.1, .55), END: (.08, -1.1, .55)}), '.R': track({1: (-.62, -.535, .45), FIGHT: (-.62, -.535, .45), SNAP: (-.50, -.45, .45), END: (-.50, -.45, .45)})}      # seen from the pelvis
for sd, keys in FEET.items():
    go = track(keys)
    for f in range(1, END + 1): x, y, yaw, hl, lift = go(f); k = KNEE[sd](f); c.foot(sd, f, (x, y), yaw, hl, lift, STEP); c.pole('leg' + sd, f, (k[0], k[1] + hips(f)[1], k[2]), STEP)

# 3. the head: yaw, pitch, side of the head and of the neck, on the stage
LOOK = (stance.YAW, 0, 0, stance.YAW - 10, -8, 0); ONE, TWO = (-16, 7, -1), (-18, 2, 1)      # she looks down on him. to her right, over the hand, then to her left. 따그닥: a snap, and a second one further
tilt = lambda at, k: (at[0], at[1], at[2] * 32 * k, at[0] - 4, at[1] - 4, at[2] * 18 * k)
STANCE = (stance.YAW, stance.BOW, 0, stance.YAW - 10, stance.NECK, 0); LIFTED = (-8, -11, 0, -16, -14, 0)
head = track({1: LOOK, NECK - 20: LOOK, NECK: (-12, 5, 0, -16, 0, 0), CRACK1: (-12, 5, 0, -16, 0, 0), CRACK1 + 5: tilt(ONE, .6), CRACK1 + 13: tilt(ONE, .57), CRACK1 + 17: tilt(ONE, 1), CRACK2: tilt(ONE, .96), CRACK2 + 8: tilt(TWO, .6), CRACK2 + 16: tilt(TWO, .57), CRACK2 + 20: tilt(TWO, 1), LET_GO: tilt(TWO, .96), LET_GO + 20: LOOK, LIPS - 22: LOOK, LIPS: (-9, 4, 0, -16, -5, 0), LIPS + 12: (-9, 4, 0, -16, -5, 0), CALL: LOOK, FLAME[1]: LOOK, BLOW[0]: LIFTED, BLOW[0] + 10: LIFTED, BLOW[1] + 4: LOOK, FIGHT: LOOK, SNAP: STANCE, END: STANCE})
keep = {}
for f in range(1, END + 1):
    sc.frame_set(f); up(); body = (P['upper_chest'].matrix.to_3x3() @ B['upper_chest'].matrix_local.to_3x3().inverted()).inverted(); v = head(f)
    q, n = (body @ euler(*v[:3])).to_quaternion(), (body @ euler(*v[3:])).to_quaternion(); keep[f] = n, n.inverted() @ q
for f, qs in keep.items():
    for b, r in zip(('neck', 'head'), qs): M = B[b].matrix_local.to_3x3(); c._key(b, f, None, (M.inverted() @ r.to_matrix() @ M).to_quaternion(), STEP)

# 4. the hands. every key is a place on a part of the body at rest (None: on the stage), so the hand keeps to it while the body moves
def held(y, z): y = Vector(y).normalized(); z = Vector(z); z = (z - y * z.dot(y)).normalized(); return y * .176 + z * .002      # between the first two fingers, seen from the wrist
LAY = (-.55, .0, .83), (.02, 1, .0); HOLD = CIG[0] + CIG[1] * .021 - held(*LAY)
def hang(s, k, y=0., z=0.): return 'upper_chest', (k * .290, -.050 + y, .945 + z), (k * .05, -.16 + y * .6, -1), (-k, .35, 0), (k * .50, .55 + y, 1.05)      # wrist, knuckles, palm, the point the elbow looks at
HANG = {'.L': hang('.L', 1), '.R': hang('.R', -1)}
INTO = 'hips', (.190, -.075, .965), (-.10, -.22, -1), (-1, .30, 0), (.62, .35, 1.05)
ABOVE = 'hips', (.225, -.105, 1.035), (-.12, -.30, -1), (-1, .30, 0), (.66, .25, 1.05)
DEEP = 'hips', (.168, -.038, .955), (-.06, -.14, -1), (-1, .30, 0), (.62, .35, 1.05)      # down in the pocket: only the wrist is left outside
NAPE = 'neck', (-.136, -.062, 1.508), (.30, .92, .14), (.93, -.26, .05), (-.46, -.62, 1.06)      # the hand lies around the neck, it does not sink in
BESIDE = 'neck', (-.192, -.085, 1.500), (.22, .92, .28), (.93, -.26, .05), (-.50, -.60, 1.02)      # and comes to it from outside
RAISE = 'upper_chest', (-.27, -.28, 1.34), (.20, .25, .93), (.85, .25, -.2), (-.56, -.35, .95)
STAND = {'.R': (None, (-.319, -.133, 1.210), (.10, -.62, .78), (1, .1, .1), (-.192, .224, .673)), '.L': (None, (.005, -.374, 1.200), (-.16, -.40, .90), (-1, -.1, 0), (.521, -.275, .768))}      # as in stance.hands
ASK = 'upper_chest', (-.265, -.330, 1.300), (.05, -.30, .95), (.90, .42, .10), (-.52, .02, .92)      # two fingers, below the cigarette and in front of it
ASKING = 'upper_chest', (-.265, -.325, 1.265), (.05, -.80, .60), (.90, .42, .10), (-.52, .02, .92)      # the last of it comes from the wrist
mouth = ('head', tuple(HOLD), *LAY, (.72, -.26, 1.0))
OUT = 'upper_chest', (.22, -.29, 1.30), (-.50, -.65, .55), (-.5, .7, -.1), (.66, -.10, 1.0)
BACK = 'upper_chest', (.24, -.24, 1.20), (-.30, -.70, -.1), (-.7, .6, -.2), (.64, .0, .95)
PASSED = RAISE, BESIDE, OUT, BACK      # only places on the way: the wrist goes past them without taking a pose
KEYS = {'.R': {1: HANG['.R'], NECK - 36: HANG['.R'], NECK - 15: RAISE, NECK - 6: BESIDE, NECK: NAPE, LET_GO + 2: NAPE, LET_GO + 9: BESIDE, LET_GO + 19: RAISE, LET_GO + 42: HANG['.R'], CALL - 30: HANG['.R'], CALL - 7: ASKING, CALL: ASK, LOWER: ASK, LOWER + 36: HANG['.R'], FIGHT: HANG['.R'], SNAP: STAND['.R'], END: STAND['.R']},
        '.L': {1: HANG['.L'], LET_GO + 6: HANG['.L'], POCKET - 10: ABOVE, POCKET: INTO, POCKET + 6: INTO, POCKET + 18: ABOVE, POCKET + 32: OUT, LIPS: mouth, LIPS + 12: mouth, LIPS + 32: BACK, LIPS + 46: ABOVE, LIPS + 58: DEEP, FIGHT: DEEP, FIGHT + 5: ABOVE, SNAP: STAND['.L'], END: STAND['.L']}}
def wrist(sd, f, y, z, side=30, fold=62):
    """a hand on its way may not break the wrist: turn it back until it bends no further than a wrist does"""
    sc.frame_set(f); up(); d = (P['hand' + sd].head - P['forearm' + sd].head).normalized(); y = Vector(y).normalized(); z = Vector(z); z = (z - y * z.dot(y)).normalized()
    for axis, most in ((z, side), (y.cross(z), fold)):
        x = axis.cross(y); a = math.degrees(math.atan2(d.dot(x), d.dot(y))); over = a - max(-most, min(most, a)); R = Matrix.Rotation(math.radians(over), 3, axis); y, z = R @ y, R @ z
    return y, z


def frame(y, z): y = Vector(y).normalized(); z = Vector(z); z = (z - y * z.dot(y)).normalized(); return Matrix((y.cross(z), y, z)).transposed()
for sd, keys in KEYS.items():
    fore = lambda: P['forearm' + sd].matrix.to_3x3().normalized(); aim = {}; pose = {g: k for g, k in keys.items() if k not in PASSED}; at = sorted(pose)
    for f in range(1, END + 1):
        sc.frame_set(f); up(); D = {b: P[b].matrix @ B[b].matrix_local.inverted() for b in ('hips', 'upper_chest', 'neck', 'head')}; D[None] = Matrix(); val = {}
        for g, (b, w, y, z, e) in keys.items(): R = D[b].to_3x3(); val[g] = (*(D[b] @ Vector(w)), *(R @ Vector(y)).normalized(), *(R @ Vector(z)).normalized(), *(D[b] @ Vector(e)))
        v = track(val)(f); c.pole('arm' + sd, f, v[9:12], STEP); c.hand(sd, f, v[:3], v[3:6], v[6:9], STEP)
        aim[f] = Vector(v[:3]), *(wrist(sd, f, v[3:6], v[6:9]) if f < FIGHT else (Vector(v[3:6]), Vector(v[6:9])))
    # a hand that hangs points down, a raised one up. turned on its own in between it flips over the forearm, so on the way the wrist goes from one pose to the next as seen from the forearm
    seen = {}; last = None
    for g in at:
        sc.frame_set(g); up(); q = (fore().inverted() @ frame(*aim[g][1:])).to_quaternion(); q = -q if last and q.dot(last) < 0 else q; seen[g] = tuple(q); last = q
    turn = track(seen)
    for a, b in zip(at, at[1:]):
        if pose[a] == pose[b]: [c.hand(sd, f, *aim[f], STEP) for f in range(a, b + 1)]; continue      # it stays there: on the neck, at the lips
        for f in range(a + 1, b): sc.frame_set(f); up(); M = fore() @ Quaternion(turn(f)).normalized().to_matrix(); c.hand(sd, f, aim[f][0], M.col[1], M.col[2], STEP)
    for g in at: c.hand(sd, g, *aim[g], STEP)

# 5. the fingers, between the open hand of the rest pose and the fist
FIST = {f'{n}_{i}{s}': P[f'{n}_{i}{s}'].rotation_quaternion.copy() for s in ('.L', '.R') for n in FINGERS for i in (1, 2, 3)}
LOOSE, TIGHT, TWO_OUT = (.42, .42, .30), (1, 1, 1), (.22, .80, .45)      # first two fingers, last two, thumb
side_by_side = {}      # two fingers side by side, not a V: the first one turned until it points along the second
for s in ('.L', '.R'):
    a, b = (B[f'{n}_1{s}'] for n in ('index', 'middle')); d, e = ((k.tail_local - k.head_local).normalized() for k in (a, b)); gap = (b.head_local - a.head_local); M = a.matrix_local.to_3x3()
    R = d.rotation_difference((e + gap.normalized() * .07).normalized()).to_matrix(); side_by_side[f'index_1{s}'] = (M.inverted() @ R @ M).to_quaternion()
CLOSE = {'.R': track({1: (0,), CALL - 24: (0,), CALL - 8: (1,), LOWER: (1,), LOWER + 24: (0,), END: (0,)}), '.L': lambda f: (0,)}
curl = {'.R': {1: LOOSE, NECK - 26: LOOSE, NECK - 9: (.10, .10, .1), NECK: (.30, .26, .05), LET_GO + 2: (.30, .26, .05), LET_GO + 24: LOOSE, CALL - 24: LOOSE, CALL - 8: (.30, .90, .6), CALL: (.10, 1, .85), LOWER: (.10, 1, .85), LOWER + 24: LOOSE, FIGHT: LOOSE, SNAP - 4: TIGHT, END: TIGHT},
        '.L': {1: LOOSE, LET_GO + 8: LOOSE, POCKET - 8: (.15, .15, .1), POCKET + 6: TWO_OUT, LIPS + 8: TWO_OUT, LIPS + 20: LOOSE, LIPS + 46: (.2, .2, .2), LIPS + 58: (.75, .75, .6), FIGHT: (.75, .75, .6), SNAP - 4: TIGHT, END: TIGHT}}
for sd, k in curl.items():
    tr = track(k)
    for f in sorted({*k, *range(1, END + 1, 2), END}):
        v = tr(f)
        for n in FINGERS:
            for i in (1, 2, 3): b = f'{n}_{i}{sd}'; c._key(b, f, None, Quaternion().slerp(side_by_side.get(b, Quaternion()), float(CLOSE[sd](f)[0])).slerp(FIST[b], float(v[2] if n == 'thumb' else v[0] if n in ('index', 'middle') else v[1])), STEP)

# 6. the props, on the head and in the hand
def box(name, size, at, bone, M, col):
    me = bpy.data.meshes.new(name); x, y, z = (s / 2 for s in size); V = [M @ (Vector(at) + Vector((a * x, b * y, d * z))) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]
    me.from_pydata(V, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); me.materials.append(scene.mat(name, col, .4)); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    o.parent = rig; g = o.vertex_groups.new(name=bone); g.add(range(8), 1, 'REPLACE'); m = o.modifiers.new('Rig', 'ARMATURE'); m.object = rig; return o
d = CIG[1]; side = d.orthogonal().normalized(); F = Matrix((side, d, side.cross(d))).transposed().to_4x4(); F.translation = CIG[0]
lips = REAL or box('Cigarette', (.0085, CIG[2], .0085), (0, CIG[2] / 2, 0), 'head', F, (.90, .89, .86))
sc.frame_set(LIPS + 4); up(); to_hand = (P['hand.L'].matrix @ B['hand.L'].matrix_local.inverted()).inverted() @ P['head'].matrix @ B['head'].matrix_local.inverted()      # the same cigarette, lying in the hand as it lies when the lips take it
if REAL:
    hand_cig = REAL.copy(); hand_cig.data = REAL.data.copy(); hand_cig.name = 'Cigarette_Hand'; REAL.users_collection[0].objects.link(hand_cig); hand_cig.data.transform(to_hand); hand_cig.vertex_groups.clear(); hand_cig.vertex_groups.new(name='hand.L').add(range(len(hand_cig.data.vertices)), 1, 'REPLACE')
else: hand_cig = box('Cigarette_Hand', (.0085, CIG[2], .0085), (0, CIG[2] / 2, 0), 'hand.L', to_hand @ F, (.90, .89, .86))
SHOW = {lips: (LIPS + 4, END + 1), hand_cig: (POCKET + 5, LIPS + 4)}
for o, (on, off) in SHOW.items():
    for f, hide in ((1, True), (on, False), *([(off, True)] if off <= END else [])):
        o.hide_render = o.hide_viewport = hide; o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
c.act['to'] = 'Idle'      # the cloth ends as it hangs in the stance: dress_clip.py
c.act['intro'] = json.dumps(dict(say='시시하게 하지 마.', flame=FLAME, puffs=PUFFS, blow=BLOW, line=LINE, fight=FIGHT, snap=SNAP, end=END, flicks=(LIGHT,), man=MAN, call=CALL, show={o.name: v for o, v in SHOW.items()}, tip=list(TIP), cig=list(CIG[0]), to_hand=[list(x) for x in to_hand]))

# 7. did the hands get there
for s in ('.L', '.R'):
    q = []
    for f in range(1, END + 1): sc.frame_set(f); up(); q.append((P['forearm' + s].matrix.to_3x3().normalized().inverted() @ P['hand' + s].matrix.to_3x3().normalized()).to_quaternion())
    d = [math.degrees(2 * math.acos(min(1, abs(a.dot(b))))) for a, b in zip(q, q[1:])]
    for what, k in (('before FIGHT', d[:FIGHT - 1]), ('into the stance', d[FIGHT - 1:])): m = max(k); print('WRIST turns most', s, what, round(m, 1), 'deg a frame at', d.index(m) + 2, '<-- it flips' if m > (12 if what == 'before FIGHT' else 30) else '')
worst = {}
for f in range(1, END + 1):
    sc.frame_set(f); up()
    for s in ('.L', '.R'):
        for a, b in (('ik_hand', 'hand'), ('ik_foot', 'foot')): e = (P[a + s].head - P[b + s].head).length; worst[b + s] = max(worst.get(b + s, (0, 0)), (round(e * 1000, 1), f))
print('REACH off by mm, frame', worst)
opp = scene.opponent(rig); o = Clip(opp, 'Opponent_Guard', mirror=True); scene.guard(o, 1); stance.feet(o, 1); k = bpy.data.collections['Opponent']; k.hide_render = k.hide_viewport = True
scene.finish(out, rig, opp, END, 0, (('목 잡기', NECK), ('따그닥', CRACK1), ('따그닥', CRACK2), ('담배', LIPS), ('손짓', CALL), ('불', LIGHT), ('후', BLOW[0]), ('FIGHT', FIGHT), ('대기', SNAP)))
