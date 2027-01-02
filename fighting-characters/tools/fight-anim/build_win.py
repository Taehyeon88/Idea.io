"""blender -b <dummy.blend> -P build_win.py -- <out.blend>
Torami Rei's victory (draft): the fists come down and she stands up. she takes the cigarette out with two fingers, lets the smoke go, says her line,
and flicks the stub over to the one on the floor. it lands beside him, never on him. she does not pick it up with her eyes again: who lost to her is of no interest any more.
she lets it roll out, a hand in her pocket, and as it comes to rest she turns her back to him, one step, and stands: feet apart, both hands in the pockets, the chest open, the chin up. it was fun, and it is over: a calm face, no sigh, no regret. she never looks back
she starts in the fighting stance and stands the way build_intro.py does. only the flick is fast
when the cigarette changes hands, the smoke and the line come is in action['win']: frames, read by whatever draws them. 'flight' has the stub on every frame after it leaves the hand"""
import bpy, json, math, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene, stance
from limbs import STEP, track
from rigkit import FINGERS, Clip, euler
from mathutils import Matrix, Quaternion, Vector

out = scene.target(); sc = bpy.context.scene; rig = bpy.data.objects['Rig']; P, B = rig.pose.bones, rig.data.bones; up = bpy.context.view_layer.update
# ---- the beats. move these to change the rhythm ----
RISE = (14, 64)                                    # out of the stance, until she stands
TAKE, OUT = (68, 104), (112, 138)                  # the near hand goes up to the lips. it takes the cigarette out and stays below the chin
BLOW, LINE = (132, 174), (142, 196)                # the smoke leaves her mouth. her line is said
READY, FLICK = 210, 220                            # the hand is down at her side. the stub leaves it
LEAVE, POSE = 294, 340                             # she watches it roll, the hand finds the pocket. as the stub comes to rest she turns, unhurried. everything stands
END = 430                                          # the last pose is held, she only breathes
WAY = -142                                         # where she faces in the end: -90 is the camera, -180 is straight to the left. her face must stay in the picture
CIG = Vector((-.010, -.146, 1.587)), Vector((-.24, -.90, -.37)).normalized(), .030      # as in build_intro.py, but burnt down: the fight took its time
REAL = bpy.data.objects.get('Cigarette')      # the character model has its own, drawn between her lips
if REAL: v = [x.co for x in REAL.data.vertices]; a, b = (sum(k, Vector()) / 8 for k in (v[:8], v[-8:])); CIG = a, (b - a).normalized(), (b - a).length
TIP = CIG[0] + CIG[1] * CIG[2]
THROW, BOUNCE = Vector((.02, -1.50, 1.15)), (.30, .52)      # metres a second when it leaves her hand: to the beaten one, short of him and on this side. what a bounce leaves of the height and of the way

# 1. the trunk: pelvis (x, y, z), yaw, pitch, side. then the trunk on top of it
S = stance.HIPS; UP = (.005, .280, .918)      # the stance, standing
LAST = (-.190, .262, .880, -1, 4)      # the last pose: feet apart, more over the near foot
c = Clip(rig, 'Rei_Win'); FREE = math.pi * 2 / 170      # one breath
hips = track({1: (*S, -34, 2, 0), RISE[0]: (*S, -34, 2, 0), RISE[1]: (*UP, -30, 0, 0), LEAVE: (*UP, -30, 0, 0), LEAVE + 22: (-.105, .245, .902, -98, 1, 1), POSE: (*LAST[:3], WAY + 3, *LAST[3:]), POSE + 14: (*LAST[:3], WAY, *LAST[3:]), END: (*LAST[:3], WAY, *LAST[3:])})
trunk = track({1: (stance.TURN, 0, 0), RISE[0]: (stance.TURN, 0, 0), RISE[1]: (-6, -2, 0), TAKE[1]: (-4, 0, 0), OUT[0]: (-4, 0, 0), BLOW[0] + 4: (-6, -5, 0), BLOW[1]: (-6, -2, 0), READY: (-4, -2, 0), FLICK + 4: (-9, -2, 0), FLICK + 30: (-4, -2, 0), LEAVE - 2: (-4, -2, 0), LEAVE + 16: (-13, -1, 0), POSE: (6, -3, -4), POSE + 16: (14, -6, -5), END: (14, -6, -5)})
# shoulders: (forward, lifted)
near = track({1: (0, 0), RISE[0]: (0, 0), RISE[1]: (0, -2), TAKE[0]: (0, -2), TAKE[1]: (9, 4), OUT[0]: (9, 4), OUT[1]: (5, 0), READY: (0, -2), LEAVE: (0, -2), POSE + 8: (-8, -3), END: (-8, -3)})
far = track({1: (20, -16), RISE[0]: (20, -16), RISE[1]: (0, -2), LEAVE: (0, -2), POSE + 8: (-8, -3), END: (-8, -3)})
for f in range(1, END + 1):
    h, t, n, a = hips(f), trunk(f), near(f), far(f); air = math.sin(f * FREE) * min(1, max(0, (f - RISE[0]) / 30)); t[1] -= .7 * air; h[2] += .0015 * air
    c.hips(f, h[:3], *h[3:], STEP); c.torso(f, *t, STEP); c.turn('clavicle.R', f, euler(n[0], 0, n[1]), STEP); c.turn('clavicle.L', f, euler(-a[0], 0, -a[1]), STEP)

# 2. the feet: ball x, y, yaw, heel, lift. the lead foot comes back under her. then she turns on the ball of the rear foot and the lead foot swings round in front of her
L0, R0, L1 = stance.LEAD, stance.REAR, (.150, .150, -16, 0, 0); R1 = (*R0[0], R0[1], 0, 0); L2, R2 = (-.225, .075, WAY + 42, 0, 0), (-.215, .545, WAY - 16, 0, 0)
FEET = {'.L': {1: (*L0[0], L0[1], 0, 0), RISE[0] + 6: (*L0[0], L0[1], 0, 0), RISE[0] + 14: (*L0[0], L0[1], 14, .006), RISE[0] + 25: (.140, -.12, -15, 9, .050), RISE[1] - 10: L1, LEAVE + 2: L1, LEAVE + 8: (.130, .120, -34, 14, .012), LEAVE + 17: (-.060, .030, -72, 12, .050), LEAVE + 26: (*L2[:3], -5, .012), LEAVE + 30: L2, END + 1: L2},
        '.R': {1: (*R0[0], *R0[1:], 0), RISE[0]: (*R0[0], *R0[1:], 0), RISE[1] - 8: R1, LEAVE + 2: R1, LEAVE + 14: (*R1[:2], -74, 8, 0), LEAVE + 27: (*R1[:2], WAY + 4, 20, 0), LEAVE + 32: (-.150, .330, WAY, 26, .020), LEAVE + 39: (-.195, .470, WAY - 6, 2, .030), POSE: R2, END + 1: R2}}
# where the knees point, as an angle round the pelvis like a yaw, and how far out the pole stands
KNEE = {'.L': track({1: (4.7, 1.1), RISE[0]: (4.7, 1.1), RISE[1]: (-1.5, 1.135), LEAVE: (-1.5, 1.135), LEAVE + 17: (-76, 1.1), LEAVE + 30: (WAY + 36, 1.1), END: (WAY + 36, 1.1)}), '.R': track({1: (-47, .665), RISE[0]: (-47, .665), RISE[1]: (-49, .82), LEAVE: (-49, .82), LEAVE + 27: (WAY, 1.0), POSE: (WAY - 12, 1.1), END: (WAY - 12, 1.1)})}
for sd, keys in FEET.items():
    go = track(keys)
    for f in range(1, END + 1): x, y, yaw, hl, lift = go(f); k, r = KNEE[sd](f); k = math.radians(k); h = P[c._n('hips')].head.copy() if not sc.frame_set(f) and not up() else None; c.foot(sd, f, (x, y), yaw, hl, lift, STEP); c.pole('leg' + sd, f, (h[0] + math.sin(k) * r, h[1] - math.cos(k) * r, .55 if sd == '.L' else .45), STEP)

# 3. the head: yaw, pitch, side of the head and of the neck, on the stage. her eyes stay on the one on the floor until the stub has left her hand. then they are done with him
STANCE = (stance.YAW, stance.BOW, 0, stance.YAW - 10, stance.NECK, 0); DOWN = (-7, 9, 0, -16, -2, 0); DRAW = (-9, 7, 0, -16, 0, 0); SMOKE = (-8, -2, 0, -16, -7, 0); CALM = (-120, -4, 3, -128, -5, 1); ROLL = (-9, 11, 0, -18, 0, 0)
head = track({1: STANCE, RISE[0]: STANCE, RISE[1]: DOWN, TAKE[1] - 14: DOWN, TAKE[1]: DRAW, OUT[0]: DRAW, BLOW[0]: SMOKE, BLOW[0] + 14: SMOKE, BLOW[1] + 4: DOWN, FLICK + 4: DOWN, FLICK + 44: ROLL, LEAVE - 6: ROLL, LEAVE + 17: (-88, 3, 0, -80, -1, 0), POSE - 2: (-118, -1, 2, -124, -3, 1), POSE + 14: CALM, END: CALM})
keep = {}
for f in range(1, END + 1):
    sc.frame_set(f); up(); body = (P['upper_chest'].matrix.to_3x3() @ B['upper_chest'].matrix_local.to_3x3().inverted()).inverted(); v = head(f)
    q, n = (body @ euler(*v[:3])).to_quaternion(), (body @ euler(*v[3:])).to_quaternion(); keep[f] = n, n.inverted() @ q
for f, qs in keep.items():
    for b, r in zip(('neck', 'head'), qs): M = B[b].matrix_local.to_3x3(); c._key(b, f, None, (M.inverted() @ r.to_matrix() @ M).to_quaternion(), STEP)

# 4. the hands. every key is a place on a part of the body at rest (None: on the stage): wrist, knuckles, palm, the point the elbow looks at
def held(y, z): y = Vector(y).normalized(); z = Vector(z); z = (z - y * z.dot(y)).normalized(); return y * .176 + z * .002      # between the first two fingers, seen from the wrist
LAY = (.42, .30, .86), (-.25, .92, -.20); HOLD = CIG[0] + CIG[1] * .016 - held(*LAY)
def hang(k, y=0.): return 'upper_chest', (k * .290, -.050 + y, .945 + .3 * abs(y)), (k * .05, -.16 + 2 * y, -1), (-k, .35, 0), (k * .50, .55, 1.05)
STAND = {'.R': (None, (-.319, -.133, 1.210), (.10, -.62, .78), (1, .1, .1), (-.192, .224, .673)), '.L': (None, (.005, -.374, 1.200), (-.16, -.40, .90), (-1, -.1, 0), (.521, -.275, .768))}      # as in stance.hands
MOUTH = ('head', tuple(HOLD), *LAY, (-.72, -.26, 1.0))
CHIN = 'upper_chest', (-.235, -.345, 1.265), (.16, -.42, .90), (.45, .88, .10), (-.62, .02, .92)            # out of her mouth, below the face
SIDE = 'upper_chest', (-.290, -.330, 1.130), (.34, -.30, .89), (.52, .84, .08), (-.60, .22, .92)             # wound up: the knuckles point up, the palm is turned to her
AWAY = 'upper_chest', (-.235, -.425, 1.125), (.52, -.85, .08), (.50, .22, -.84), (-.56, .06, .92)            # the wrist has dropped forward, the fingers point at him
ABOVE = 'hips', (-.235, -.105, 1.035), (.12, -.30, -1), (1, .30, 0), (-.66, .25, 1.05)
DEEP = 'hips', (-.168, -.038, .955), (.06, -.14, -1), (1, .30, 0), (-.62, .35, 1.05)
OVER, IN = (('hips', (.245, -.095, 1.045), (-.12, -.30, -1), (-1, .30, 0), (.66, .25, 1.05)), ('hips', (.168, -.038, .955), (-.06, -.14, -1), (-1, .30, 0), (.66, .38, 1.05)))      # the other pocket
RAISE = 'upper_chest', (-.27, -.30, 1.30), (.25, -.35, .90), (.3, .9, .1), (-.66, -.12, .96)
PASSED = RAISE, ABOVE, OVER      # only places on the way: the wrist goes past them without taking a pose
KEYS = {'.R': {1: STAND['.R'], RISE[0]: STAND['.R'], RISE[1]: hang(-1), TAKE[0]: hang(-1), TAKE[1] - 14: RAISE, TAKE[1]: MOUTH, OUT[0]: MOUTH, OUT[1]: CHIN, BLOW[1]: CHIN, READY: SIDE, FLICK - 3: SIDE, FLICK + 3: AWAY, FLICK + 9: AWAY, FLICK + 32: ABOVE, FLICK + 50: DEEP, END: DEEP},
        '.L': {1: STAND['.L'], RISE[0]: STAND['.L'], RISE[1]: hang(1), LEAVE + 4: hang(1), LEAVE + 14: hang(1, -.04), LEAVE + 32: OVER, POSE + 6: IN, END: IN}}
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
        aim[f] = Vector(v[:3]), *(wrist(sd, f, v[3:6], v[6:9]) if f > RISE[0] else (Vector(v[3:6]), Vector(v[6:9])))
    # as in build_intro.py: on the way the wrist goes from one pose to the next as seen from the forearm, or it flips over between a hand that hangs and a raised one
    seen = {}; last = None
    for g in at:
        sc.frame_set(g); up(); q = (fore().inverted() @ frame(*aim[g][1:])).to_quaternion(); q = -q if last and q.dot(last) < 0 else q; seen[g] = tuple(q); last = q
    turn = track(seen)
    for a, b in zip(at, at[1:]):
        if pose[a] == pose[b]: [c.hand(sd, f, *aim[f], STEP) for f in range(a, b + 1)]; continue      # it stays there
        for f in range(a + 1, b): sc.frame_set(f); up(); M = fore() @ Quaternion(turn(f)).normalized().to_matrix(); c.hand(sd, f, aim[f][0], M.col[1], M.col[2], STEP)
    for g in at: c.hand(sd, g, *aim[g], STEP)

# 5. the fingers, between the open hand of the rest pose and the fist: first two fingers, last two, thumb
FIST = {f'{n}_{i}{s}': P[f'{n}_{i}{s}'].rotation_quaternion.copy() for s in ('.L', '.R') for n in FINGERS for i in (1, 2, 3)}
LOOSE, TIGHT, TWO_OUT, COCKED = (.42, .42, .30), (1, 1, 1), (.22, .80, .45), (.50, .85, .75)
curl = {'.R': {1: TIGHT, RISE[0]: TIGHT, RISE[1] - 10: LOOSE, TAKE[0]: LOOSE, TAKE[1] - 16: (.14, .80, .30), TAKE[1]: (.14, .80, .30), TAKE[1] + 6: TWO_OUT, BLOW[1]: TWO_OUT, READY: COCKED, FLICK - 2: COCKED, FLICK + 2: (.02, .55, .15), FLICK + 12: (.18, .50, .25), FLICK + 32: (.2, .2, .2), FLICK + 50: (.75, .75, .6), END: (.75, .75, .6)},
        '.L': {1: TIGHT, RISE[0]: TIGHT, RISE[1] - 10: LOOSE, LEAVE + 14: LOOSE, LEAVE + 32: (.2, .2, .2), POSE + 6: (.75, .75, .6), END: (.75, .75, .6)}}
for sd, k in curl.items():
    tr = track(k)
    for f in sorted({*k, *range(1, END + 1, 2), *range(FLICK - 4, FLICK + 6), END}):
        v = tr(f)
        for n in FINGERS:
            for i in (1, 2, 3): b = f'{n}_{i}{sd}'; c._key(b, f, None, Quaternion().slerp(FIST[b], float(v[2] if n == 'thumb' else v[0] if n in ('index', 'middle') else v[1])), STEP)

# 6. the cigarette: on the lips, in the hand, in the air
def box(name, size, at, bone, M, col):
    me = bpy.data.meshes.new(name); x, y, z = (s / 2 for s in size); V = [M @ (Vector(at) + Vector((a * x, b * y, d * z))) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]
    me.from_pydata(V, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); me.materials.append(scene.mat(name, col, .4)); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    if bone: o.parent = rig; g = o.vertex_groups.new(name=bone); g.add(range(8), 1, 'REPLACE'); m = o.modifiers.new('Rig', 'ARMATURE'); m.object = rig
    return o
d = CIG[1]; side = d.orthogonal().normalized(); F = Matrix((side, d, side.cross(d))).transposed().to_4x4(); F.translation = CIG[0]; size = (.0085, CIG[2], .0085); mid = (0, CIG[2] / 2, 0); white = (.90, .89, .86)
lips = REAL or box('Cigarette', size, mid, 'head', F, white); deform = lambda b: P[b].matrix @ B[b].matrix_local.inverted(); SWAP = TAKE[1] + 6
sc.frame_set(SWAP); up(); over = deform('hand.R').inverted() @ deform('head'); to_hand = over @ F      # the same cigarette, lying in the hand as it lay between the lips
def another(name, M, bone=None):
    o = REAL.copy(); o.data = REAL.data.copy(); o.name = name; REAL.users_collection[0].objects.link(o); o.data.transform(M); o.vertex_groups.clear()
    if bone: o.vertex_groups.new(name=bone).add(range(len(o.data.vertices)), 1, 'REPLACE')
    else: o.parent = None; [o.modifiers.remove(m) for m in list(o.modifiers) if m.type == 'ARMATURE']
    return o
in_hand = another('Cigarette_Hand', over, 'hand.R') if REAL else box('Cigarette_Hand', size, mid, 'hand.R', to_hand, white)
loose = another('Cigarette_Thrown', F.inverted()) if REAL else box('Cigarette_Thrown', size, mid, None, Matrix(), white); loose.rotation_mode = 'QUATERNION'
sc.frame_set(FLICK); up(); A = deform('hand.R') @ to_hand; p, q, v = A.to_translation(), A.to_quaternion(), THROW.copy(); flight, lands, dt = [], [], 1 / 240
axis, spin = Vector((.75, .55, .35)).normalized(), 19.      # turning over and over, radians a second
for f in range(FLICK, END + 1):
    flight.append([*p, q.w, q.x, q.y, q.z])
    for _ in range(4):
        v.z -= 9.81 * dt; p = p + v * dt
        if p.z < .005:
            p.z = .005
            if v.z < -.25: lands.append(f + 1); v = Vector((v.x * BOUNCE[1], v.y * BOUNCE[1], -v.z * BOUNCE[0])); spin *= .55; axis = Vector((.3, .2, 1)).normalized()
            else: v.z = 0; v *= .982; spin *= .986      # it rolls out
        q = Quaternion(axis, spin * dt) @ q
        if v.z == 0:      # it lies flat
            d = q @ Vector((0, 1, 0)); q = Quaternion().slerp(d.rotation_difference(Vector((d.x, d.y, 0)).normalized()), .06) @ q
for i, k in enumerate(flight): loose.location, loose.rotation_quaternion = k[:3], k[3:]; loose.keyframe_insert('location', frame=FLICK + i); loose.keyframe_insert('rotation_quaternion', frame=FLICK + i)
SHOW = {lips: (1, SWAP), in_hand: (SWAP, FLICK), loose: (FLICK, END + 1)}
for o, (on, off) in SHOW.items():
    for f, hide in {1: on > 1, on: False, **({off: True} if off <= END else {})}.items(): o.hide_render = o.hide_viewport = hide; o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
c.act['win'] = json.dumps(dict(say='나쁘지 않네.', to_hand=[list(x) for x in over], hand='hand.R', rest=[list(x) for x in F], swap=SWAP, blow=BLOW, line=LINE, flick=FLICK, lands=lands, leave=LEAVE, pose=POSE, end=END, show={o.name: v for o, v in SHOW.items() if o != loose}, tip=list(TIP), cig=list(CIG[0]), held=[list(to_hand @ Vector((0, y, 0))) for y in (0, CIG[2])], size=CIG[2], flight=[[round(x, 4) for x in k] for k in flight])); print('LANDS', lands, [round(x, 2) for x in flight[-1][:3]])

# 7. did the hands and the feet get there
worst = {}
for f in range(1, END + 1):
    sc.frame_set(f); up()
    for s in ('.L', '.R'):
        for a, b in (('ik_hand', 'hand'), ('ik_foot', 'foot')): e = (P[a + s].head - P[b + s].head).length; worst[b + s] = max(worst.get(b + s, (0, 0)), (round(e * 1000, 1), f))
print('REACH off by mm, frame', worst)
opp = scene.opponent(rig); o = Clip(opp, 'Opponent_Guard', mirror=True); scene.guard(o, 1); stance.feet(o, 1); k = bpy.data.collections['Opponent']; k.hide_render = k.hide_viewport = True
scene.finish(out, rig, opp, END, 0, (('선다', RISE[1]), ('담배를 뺀다', TAKE[1]), ('후', BLOW[0]), ('툭', FLICK), ('돌아선다', LEAVE), ('멈춘다', POSE)))
