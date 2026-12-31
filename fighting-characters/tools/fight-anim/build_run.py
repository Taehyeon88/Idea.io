"""blender -b <dummy.blend> -P build_run.py -- <out.blend> <Mixamo Running.fbx> [bounce|bouncy|level|raw]
Torami Rei's run on the spot, one cycle. arms, wrists, the twist of the trunk and the swing of the legs are the Mixamo clip, untouched. the fingers are her own fist, opened and closed as much as the clip's.
only its weight is changed: less time in the air, how the pelvis sinks into every landing, a slight lean and nod. raw: the clip as it came"""
import bpy, math, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import mixamo, scene, stance
from rigkit import Clip, FINGERS
from mathutils import Matrix, Vector, Quaternion

out = scene.target(); src = sys.argv[sys.argv.index('--') + 2]; RAW = 'raw' in sys.argv
sc = bpy.context.scene; rig = bpy.data.objects['Rig']; opp = scene.opponent(rig); B, P = rig.data.bones, rig.pose.bones; up = bpy.context.view_layer.update

# the feel, all at 60 fps
# air: frames both feet are off the floor in one step (the clip has 11). low, high: pelvis height at the bottom and at the top (the clip goes from .831 to .916)
# sink: frames from the landing to the bottom. hard: the drop stops dead, otherwise it swells down and up. nod: degrees the trunk gives in after a landing
FEEL = {'level': dict(air=7, low=.824, high=.866, sink=3, hard=True, nod=3.),
        'bounce': dict(air=8, low=.805, high=.888, sink=5, hard=False, nod=4.5),
        'bouncy': dict(air=9, low=.792, high=.900, sink=6, hard=False, nod=6.)}
feel = FEEL[next((a for a in sys.argv if a in FEEL), 'bounce')]; AIR, LOW, HIGH, JOLT, HARD, NOD = (feel[k] for k in ('air', 'low', 'high', 'sink', 'hard', 'nod'))
V = .073                         # metres per frame
LEAN = 3.                        # degrees, whole body further forward
clip, travel = mixamo.read(src, rig); clip.pop(); N0 = len(clip); print('source', N0, 'frames,', round(travel * 60, 2), 'm/s on her size')
LINEAR = ('LINEAR', 'AUTO'); c = Clip(rig, 'Rei_Run'); BEND = {s: P['shin' + s].rotation_quaternion.copy() for s in ('.L', '.R')}; fist = {n: P[n].rotation_quaternion.copy() for n in (f'{f}_{i}{s}' for f in FINGERS for i in (1, 2, 3) for s in ('.L', '.R'))}
if RAW: V = travel      # her own weight and speed only belong to the changed run
at = lambda u: mixamo.mix(clip[int(u) % N0], clip[(int(u) + 1) % N0], u - int(u))


def pose(e, z=None, lean=0., nod=0.):
    """show one frame, legs straight from the clip"""
    L = mixamo.local(rig, e); X = lambda n, d: unit(B[n]).inverted() @ Matrix.Rotation(math.radians(d), 3, 'X') @ unit(B[n])
    for n, q in L.items(): P[n].rotation_quaternion = q
    P['hips'].rotation_quaternion = (unit(B['hips']).inverted() @ Matrix.Rotation(math.radians(lean), 3, 'X') @ unit(B['hips'])).to_quaternion() @ L['hips'] if lean else L['hips']
    for n, w in (('spine', .5), ('chest', .5), ('neck', -.5), ('head', -.5)):      # the head stays level
        d = nod * w if w > 0 else (nod + lean) * w
        if d: P[n].rotation_quaternion = X(n, d).to_quaternion() @ L[n]
    p = e['at'].copy()
    if z is not None: p.z = z
    P['hips'].location = unit(B['hips']).inverted() @ (p - B['hips'].head_local)
    for s in ('.L', '.R'):
        w = min(1., e['fist' + s] / 3.1)      # 3.1 = closed. the clip opens and closes the hands a little
        for f in FINGERS:
            for i in (1, 2, 3): P[f'{f}_{i}{s}'].rotation_quaternion = Quaternion().slerp(fist[f'{f}_{i}{s}'], w)


unit = lambda b: b.matrix_local.to_3x3().normalized()
FULL = B['thigh.L'].length + B['shin.L'].length
def ik(on):
    for s in ('.L', '.R'): P['ik_hand' + s]['IK'] = 0.; P['ik_foot' + s]['IK'] = float(on)
def reachable(t, hip):
    """the knee never locks straight, so it cannot snap. behind her the heel comes up for a longer push, in front the foot is pulled in"""
    soft = lambda r: r if r < .955 else .955 + .03 * (1 - math.exp((.955 - r) / .03)); r = (t['ankle'] - hip).length / FULL; goal = soft(r)
    if r - goal < 1e-4: return
    if t['ankle'].y > hip.y:
        arm = t['ankle'] - t['ball']; lo, hi = 0., math.radians(50)
        for _ in range(20):
            m = (lo + hi) / 2; far = (t['ball'] + Matrix.Rotation(m, 3, 'X') @ arm - hip).length / FULL > goal; lo, hi = (m, hi) if far else (lo, m)
        R = Matrix.Rotation(hi, 3, 'X'); t['ankle'] = t['ball'] + R @ arm; t['turn'] = R @ t['turn']; r = (t['ankle'] - hip).length / FULL
    if r > goal + 1e-3: t['ankle'] = hip + (t['ankle'] - hip) * (goal / r)
def key(f):
    for n in list(mixamo.NAMES) + list(fist): c._key(n, f, None, P[n].rotation_quaternion.copy(), LINEAR)
    c._key('hips', f, P['hips'].location.copy(), None, LINEAR)


# 1. where the feet touch in the clip
act = rig.animation_data.action; rig.animation_data.action = None; ik(0); FLOOR, HEEL = B['toes.L'].head_local.z, B['foot.L'].head_local.z - .003
def feet(): up(); return {s: dict(ball=P['toes' + s].head.copy(), ankle=P['foot' + s].head.copy(), knee=P['shin' + s].head.copy(), hip=P['thigh' + s].head.copy(), turn=unit3(P['foot' + s].matrix) @ unit(B['foot' + s]).inverted()) for s in ('.L', '.R')}
unit3 = lambda M: M.to_3x3().normalized(); track = []
for e in clip: pose(e); track.append(feet())
down = {s: [t[s]['ball'].z < FLOOR + .020 and t[s]['ankle'].z < .20 for t in track] for s in ('.L', '.R')}
for s in down:
    if not any(down[s][i] and not down[s][i - 1] and down[s][(i + 1) % N0] for i in range(N0)): raise SystemExit(f'{src}: foot {s} never lands for two frames in a row. is this a run on the spot?')
hit0 = {s: next(i for i in range(N0) if down[s][i] and not down[s][i - 1] and down[s][(i + 1) % N0]) for s in down}; stay = {s: next(k for k in range(1, N0) if not down[s][(hit0[s] + k) % N0]) for s in down}
print('landings', hit0, 'frames on the floor', stay, 'in the air', N0 - sum(stay.values()), 'of', N0)

# 2. keep the ground time, shorten the flight. the same time map drives the whole body, so arms and legs stay together
first = min(hit0, key=hit0.get); second = '.L' if first == '.R' else '.R'; marks = [(0, hit0[first])]
if RAW: speed = [1.] * N0
else:
    a, b = hit0[first], hit0[second]; gaps = (b - a - stay[first], a + N0 - b - stay[second])
    speed = [1.] * stay[first] + [gaps[0] / AIR] * AIR + [1.] * stay[second] + [gaps[1] / AIR] * AIR
    for _ in range(2): speed = [(speed[i - 1] + 2 * speed[i] + speed[(i + 1) % len(speed)]) / 4 for i in range(len(speed))]
N = len(speed); time = [hit0[first] + sum(speed[:i]) for i in range(N)]; land = {first: 0, second: (hit0[second] - hit0[first]) % N0 if RAW else stay[first] + AIR}
frames = [at(u % N0) for u in time]


def height(i):
    """hard: level run, a short drop stops dead on each landing. soft: the body swells down into the leg and is pushed up again"""
    soft = lambda x: x * x * (3 - 2 * x); fall = (lambda x: x * x) if HARD else soft
    for s in ('.L', '.R'):
        d = (i - land[s]) % N; n = (land['.L' if s == '.R' else '.R'] - land[s]) % N; top = stay[s] + (2 if HARD else 3); hold = 2 if HARD else 0
        if d >= n: continue
        if d < JOLT or d >= top: x = ((d if d >= top else d + n) - top) / (JOLT + n - top); return HIGH + (LOW - HIGH) * fall(x)
        if d < JOLT + hold: return LOW + .0015 * (d - JOLT)
        return LOW + .0015 * hold + (HIGH - LOW - .0015 * hold) * soft((d - JOLT - hold) / (top - JOLT - hold))


def nod(i):
    v = 0.
    for s in ('.L', '.R'): d = (i - land[s]) % N - 1; v += NOD * (math.sin(min(d / 4, 1) * math.pi / 2) if d < 4 else math.cos(min((d - 4) / 7, 1) * math.pi / 2)) if 0 <= d < 11 else 0
    return v


# 3. new pelvis, the same feet
plan = []
for i, e in enumerate(frames): pose(e); plan.append(feet())
if not RAW:
    for s in ('.L', '.R'):      # a planted foot moves back with the floor, exactly as fast as she travels
        idx = [(land[s] + d) % N for d in range(stay[s])]; mid = sum(plan[i][s]['ball'].y for i in idx) / len(idx); x = sum(plan[i][s]['ball'].x for i in idx) / len(idx)
        for d in range(-4, stay[s] + 5):
            i = (land[s] + d) % N; t = plan[i][s]; want = Vector((x, mid + V * (d - (stay[s] - 1) / 2), FLOOR)); w = 1. if 0 <= d < stay[s] else max(0., 1 - (-d if d < 0 else d - stay[s] + 1) / 5); w = w * w * (3 - 2 * w)
            m = (want - t['ball']) * w
            if not 0 <= d < stay[s]: m.z = max(m.z, FLOOR - t['ball'].z) if t['ball'].z < FLOOR else m.z * w
            t['ball'] += m; t['ankle'] += m
        for t in (x[s] for x in plan): t['ankle'].z += max(0., HEEL - t['ankle'].z)      # with the toes up she lands on the heel, not through the floor
rig.animation_data.action = act; rig.animation_data.action_slot = act.slots[0]
for i in range(N + 1):
    j = i % N; f = i + 1; ik(0 if RAW else 1)
    if f == 1:
        for q in ('ik_hand.L', 'ik_hand.R', 'ik_foot.L', 'ik_foot.R'): P[q].keyframe_insert('["IK"]', frame=1)
    pose(frames[j], None if RAW else height(j), 0 if RAW else LEAN, 0 if RAW else nod(j)); key(f)
    if RAW: continue
    sc.frame_set(f); up(); [c._key('shin' + s, f, None, BEND[s].copy(), LINEAR) for s in BEND]      # a bent start tells the IK which way the knee folds
    for s in ('.L', '.R'):
        t = plan[j][s]; bone = B['ik_foot' + s]; reachable(t, P['thigh' + s].head.copy())
        c.place('ik_foot' + s, f, t['turn'] @ bone.matrix_local.to_3x3(), t['ankle'], LINEAR)
        d = t['ankle'] - t['hip']; k = t['knee'] - t['hip']; k = k - d * (k.dot(d) / d.length_squared); k = k.normalized() if k.length > .02 else Vector((0, -1, 0))      # the knee keeps the clip's direction
        c.pole('leg' + s, f, (P['thigh' + s].head + t['ankle']) / 2 + (k + Vector((0, -.35, 0))).normalized() * .9, LINEAR)
o = Clip(opp, 'Opponent_Guard', mirror=True); scene.guard(o, 1); stance.feet(o, 1)
c.act['speed'] = V * 60      # metres per second, so the coat and hair stream back when a full model is dressed
print('cycle', N, 'frames, landings', land, 'step', round(V * N / 2, 2), 'm')
scene.finish(out, rig, opp, N, stance.RANGE, sorted(((('오른발' if s == '.R' else '왼발'), f + 1) for s, f in land.items()), key=lambda x: x[1]), travel=V)
