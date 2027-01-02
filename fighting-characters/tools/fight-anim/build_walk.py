"""blender -b <dummy.blend> -P build_walk.py -- <out.blend> [forward|back|show]
Torami Rei's walk: she keeps her stance and only the feet carry her. the foot on the side she goes to steps first, the other one follows. they never pass each other
forward, back: loops on the spot, frame N + 1 equals frame 1. show: stance, some steps forward, stance, some steps back, stance"""
import bpy, math, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene, stance
from rigkit import Clip, euler
from mathutils import Matrix, Vector

out = scene.target(); MODE = next((a for a in sys.argv if a in ('forward', 'back', 'show')), 'forward'); LINEAR = ('LINEAR', 'AUTO'); SIDES = ('.L', '.R')
# the numbers to play with. N: frames from one step to the next, STEP: metres she covers in them
GAIT = {1: dict(N=24, STEP=.54), -1: dict(N=26, STEP=.44)}      # 1 forward, -1 back
LEADS, FOLLOWS = (.04, .46), (.36, .86)      # when the first and the second foot are off the floor, as a share of N
NEAR = .54                                   # how close the feet come. in the stance they stand .68 apart
LOW, DIP, LIFT = .822, .024, .026            # pelvis height while she walks, how much lower when the feet are far apart, how high a foot is carried
LEAN = {1: 3.5, -1: -2.}

soft = lambda x: (lambda x: x * x * (3 - 2 * x))(min(1, max(0, x)))
def ride(t, a, b, p, q, v0, v1): h = b - a; u = (t - a) / h; return p * (1 + 2 * u) * (1 - u) ** 2 + v0 * h * u * (1 - u) ** 2 + q * u * u * (3 - 2 * u) + v1 * h * u * u * (u - 1)
HOME = {'.L': stance.LEAD[0][1], '.R': stance.REAR[0][1]}; MID = (HOME['.L'] + HOME['.R']) / 2; BASE = {'.L': 0, '.R': stance.REAR[2]}


class Walk:
    """feet planned on the real floor, so a planted foot can not slide. y points away from the opponent"""
    def __init__(s, go, cycles, ends=True, at=0., start=0):
        g = GAIT[go]; s.go, s.N, s.D, s.ends, s.at, s.t0, s.K = go, g['N'], g['STEP'], ends, at, start, cycles; s.V = s.D / s.N; s.T = s.N * cycles; s.end = s.T + 8
        s.steps = {k: [] for k in SIDES}; first = '.L' if go > 0 else '.R'
        for n in range(0 if ends else -2, cycles if ends else cycles + 2):
            for k in SIDES:
                a, b = LEADS if k == first else FOLLOWS; to = MID + (-1 if k == '.L' else 1) * NEAR / 2 - go * s.D * (n + 1)
                if ends and n in (0, cycles - 1) and k != first: a -= .10      # the stance is wider than the walk: the second foot hurries, or she would sink into a split
                if ends and n == cycles - 1: to = HOME[k] - go * s.D * cycles      # back into the stance
                s.steps[k].append((n * s.N + a * s.N, n * s.N + b * s.N, to))

    def path(s, t):
        """how far the pelvis has come, in the direction she goes"""
        if not s.ends: return s.V * t
        if t <= 0: return 0.
        a, b = 12, s.T - 12
        return ride(t, 0, a, 0, s.V * a, 0, s.V) if t < a else s.V * t if t < b else ride(t, b, s.end, s.V * b, s.D * s.K, s.V, 0) if t < s.end else s.D * s.K

    def foot(s, k, t):
        """ball, lift, heel. y on the real floor"""
        y = HOME[k]; heel = BASE[k]; lift = 0.
        for a, b, to in s.steps[k]:
            if t >= b: y = to
            elif t > a: p = (t - a) / (b - a); y += (to - y) * soft(p); lift = LIFT * math.sin(math.pi * p) ** 1.3
            # the heel comes up before the foot leaves and is down again when it lands. the one she pushes with more
            push = (17 if k == '.R' else 9) if s.go > 0 else (8 if k == '.R' else 5); rise = max(a - 5, 0) if s.ends else a - 5; heel += push * soft((t - rise) / 6) * (1 - soft((t - a - 2) / (b - a - 2)))
        return y, lift, heel


def frames():
    """(walk or None, its own time, pelvis on the floor, walking 0..1)"""
    if MODE != 'show': w = Walk(1 if MODE == 'forward' else -1, 1, False); return [(w, t, -w.go * w.path(t), 1.) for t in range(w.N + 1)]
    R, at = [], 0.
    for go, hold in ((1, 24), (-1, 24)):
        w = Walk(go, 4, True); R += [(None, 0, at, 0.)] * hold
        for t in range(w.end + 1): R.append((w, t, at - go * w.path(t), soft(t / 9) * (1 - soft((t - w.T + 8) / 16)))); R[-1] = (*R[-1], at)
        at -= go * w.D * w.K
    return R + [(None, 0, at, 0.)] * 30


# 1. the stance, measured: it gives the fists, the knees and the trunk
sc = bpy.context.scene; rig = bpy.data.objects['Rig']; opp = scene.opponent(rig); P = rig.pose.bones; B = rig.data.bones; up = bpy.context.view_layer.update
t = Clip(rig, 'probe'); stance.idle(t, 1); stance.feet(t, 1); sc.frame_set(1); up(); home = P['upper_chest'].matrix.copy(); KNEE = {}
for s, at in (('.L', (.08, -1.1, .55)), ('.R', (-.50, -.45, .45))): KNEE[s] = Vector(at) - (P['thigh' + s].head + P['foot' + s].head) / 2
rig.animation_data.action = None; bpy.data.actions.remove(t.act)
HANDS = {'.R': ((-.319, -.133, 1.210), (.10, -.62, .78), (1, .1, .1), (-.192, .224, .673)), '.L': ((.005, -.374, 1.200), (-.16, -.40, .90), (-1, -.1, 0), (.521, -.275, .768))}      # as in stance.hands
c = Clip(rig, {'forward': 'Rei_Walk', 'back': 'Rei_Walk_Back', 'show': 'Rei_Walk_Show'}[MODE]); F = frames(); END = len(F); chest = {}; feet = {}

# 2. the pelvis between the feet, the trunk quiet on top of it
for i, (w, t, at, on, *o) in enumerate(F):
    f = i + 1; o = o[0] if o else 0.
    for s in SIDES: y, lift, heel = w.foot(s, t) if w else (HOME[s], 0., BASE[s]); feet[i, s] = (y + (o if w else at)) - at, lift, heel
    wide = (feet[i, '.R'][0] - feet[i, '.L'][0] - NEAR) / .44; z = stance.HIPS[2] + (LOW - DIP * wide - stance.HIPS[2]) * on - .14 * max(0, wide - .93) ** 1.5; y = ((feet[i, '.L'][0] + feet[i, '.R'][0]) / 2 - MID) * .35 * on
    turn = 2.5 * (wide - .5) * on; lean = LEAN[w.go] * on if w else 0.
    c.hips(f, (stance.HIPS[0], stance.HIPS[1] + y, z), -34 + turn, 2 + lean * .4, 0, LINEAR); c.torso(f, stance.TURN - turn, lean * .6 + 1.5 * (wide - .5) * on, 0, LINEAR)
    sc.frame_set(f); up(); chest[i] = P['upper_chest'].matrix @ home.inverted(); feet[i, 'wide'] = wide * on
LAG = 2; loop = MODE != 'show'; before = lambda i: chest[(i - LAG) % (END - 1)] if loop else chest[max(0, i - LAG)]
far = 0.
for i in range(END):
    f = i + 1; now = chest[i]; R = now.to_3x3(); stance.shoulders(c, f, 1.5 * feet[i, 'wide'], LINEAR); sc.frame_set(f); up()
    for s in SIDES:
        at, point, palm, pole = HANDS[s]; c.hand(s, f, (before(i) @ Vector(at)).lerp(now @ Vector(at), .4), R @ Vector(point), R @ Vector(palm), LINEAR); c.pole('arm' + s, f, now @ Vector(pole), LINEAR)
        y, lift, heel = feet[i, s]; c.foot(s, f, ((stance.LEAD if s == '.L' else stance.REAR)[0][0], y), (stance.LEAD if s == '.L' else stance.REAR)[1], heel, lift, LINEAR); up()
        hip, ank = P['thigh' + s].head, P['ik_foot' + s].head; far = max(far, (ank - hip).length / (B['thigh' + s].length + B['shin' + s].length)); c.pole('leg' + s, f, (hip + ank) / 2 + KNEE[s], LINEAR)
c.gaze(range(1, END + 1), stance.YAW, stance.BOW, stance.NECK)
for fc in c.curves():
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
g = GAIT[-1 if MODE == 'back' else 1]; V = g['STEP'] / g['N']
c.act['pace'] = V * 60 * (-1 if MODE == 'back' else 1) if loop else [-(F[min(i + 1, END - 1)][2] - F[max(i - 1, 0)][2]) * 30 for i in range(END)]      # metres per second, below 0 when she goes back. dress_clip.py lets the coat trail when she goes forward
print('LEGS longest reach', round(far, 3), 'speed', round(V, 4), 'm per frame,', END - loop, 'frames')
o = Clip(opp, 'Opponent_Guard', mirror=True); scene.guard(o, 1); stance.feet(o, 1); names = (('앞발', 1), ('뒷발', round(FOLLOWS[0] * g['N']) + 1)) if MODE == 'forward' else (('뒷발', 1), ('앞발', round(FOLLOWS[0] * g['N']) + 1)) if MODE == 'back' else (('대기', 1),)
if loop: scene.finish(out, rig, opp, END - 1, stance.RANGE, names, travel=-V if MODE == 'back' else V)
else: scene.finish(out, rig, opp, END, stance.RANGE, names, travel=V, path=[-x[2] for x in F], gap=.5)
