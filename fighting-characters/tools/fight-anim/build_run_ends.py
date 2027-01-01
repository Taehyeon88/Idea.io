"""blender -b <dummy.blend> -P build_run_ends.py -- <out.blend> start|stop [folder with torami-rei-run-model.blend and torami-rei-idle-model.blend]
how Torami Rei gets into her run and out of it. both are made of the finished stance and the finished run, so they join without a seam:
start: first frame = stance, last frame = first frame of the run, at full speed. stop: the other way round
everything stays on the spot like the run. action['travel'] says how many metres she has covered at every frame"""
import bpy, math, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene, stance
from rigkit import Clip, FINGERS, euler
from mathutils import Matrix, Vector, Quaternion

out = scene.target(); A = sys.argv[sys.argv.index('--') + 2:]; START = 'start' in A
SRC = Path(next((a for a in A if a not in ('start', 'stop') and not a.startswith('--')), Path(__file__).resolve().parents[2] / 'characters/토라미-레이/animation'))
sc = bpy.context.scene; rig = bpy.data.objects['Rig']; opp = scene.opponent(rig); B, P = rig.data.bones, rig.pose.bones
V, N, FLOOR = .073, 37, B['toes.L'].head_local.z      # the run: metres per frame, frames, height of the ball of the foot
LINEAR = ('LINEAR', 'AUTO'); SIDES = ('.L', '.R'); rest = {b.name: b.matrix_local.to_3x3().normalized() for b in B}
soft = lambda x: (lambda x: x * x * (3 - 2 * x))(min(1, max(0, x)))
BODY = ['hips', 'spine', 'chest', 'upper_chest', 'neck', 'head'] + [n + s for s in SIDES for n in ('clavicle', 'upper_arm', 'forearm', 'hand')] + [f'{f}_{i}{s}' for s in SIDES for f in FINGERS for i in (1, 2, 3)]


def curve(*K, a=0., b=0.):
    """a smooth line through (frame, value) points that never swings past them. a, b: how fast it moves at its two ends"""
    x, y = zip(*K); n = len(K); d = [(y[i + 1] - y[i]) / (x[i + 1] - x[i]) for i in range(n - 1)]; m = [a] + [0.] * (n - 2) + [b]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0: p, q = x[i + 1] - x[i], x[i] - x[i - 1]; m[i] = 3 * (p + q) / ((2 * p + q) / d[i - 1] + (p + 2 * q) / d[i])
    def f(t):
        if t <= x[0]: return y[0]
        if t >= x[-1]: return y[-1]
        i = max(k for k in range(n - 1) if x[k] <= t); h = x[i + 1] - x[i]; u = (t - x[i]) / h
        return y[i] * (1 + 2 * u) * (1 - u) ** 2 + m[i] * h * u * (1 - u) ** 2 + y[i + 1] * u * u * (3 - 2 * u) + m[i + 1] * h * u * u * (u - 1)
    return f


# 1. the two finished poses to join: every frame of the run, first frame of the stance
def sample(file, name, frames):
    with bpy.data.libraries.load(str(SRC / file)) as (a, b): b.actions = [n for n in a.actions if n == name]
    act = bpy.data.actions[name]
    if name == 'Rei_Run' and (round(act.frame_range[1]) != N + 1 or abs(act.get('speed', 0) - V * 60) > .001): sys.exit(f'!! {file}: the run is no longer {N} frames at {V * 60:.2f} m/s. set V and N, then go over the plan below: its steps are timed to that run')
    rig.animation_data.action = act; rig.animation_data.action_slot = act.slots[0]; R = []
    for f in frames:
        sc.frame_set(f); bpy.context.view_layer.update(); g = {b.name: P[b.name].matrix.to_3x3().normalized() for b in B}; e = dict(at=P['hips'].head.copy(), q={}, w={n: (g[n] @ rest[n].inverted()).to_quaternion() for n in ('neck', 'head')})
        for n in BODY: p = B[n].parent; up = g[p.name] @ rest[p.name].inverted() if p and p.name != 'root' else Matrix.Identity(3); e['q'][n] = (rest[n].inverted() @ up.inverted() @ g[n]).to_quaternion()
        for s in SIDES:
            t = (g['foot' + s] @ rest['foot' + s].inverted()).to_quaternion(); hip, knee, ank = (P[n + s].head.copy() for n in ('thigh', 'shin', 'foot')); d = ank - hip; k = knee - hip; k = k - d * (k.dot(d) / d.length_squared)
            e[s] = dict(ball=P['toes' + s].head.copy(), turn=t, toe=(t.to_matrix().inverted() @ g['toes' + s] @ rest['toes' + s].inverted()).to_quaternion(), knee=k.normalized() if k.length > .01 else Vector((0, -1, 0)))
        R.append(e)
    rig.animation_data.action = None; bpy.data.actions.remove(act); return R


def near(a, b): return b if a.dot(b) >= 0 else -b
def blend(a, b, w):
    """a whole pose between two poses"""
    m = lambda x, y: x.slerp(near(x, y), w)
    return dict(at=a['at'].lerp(b['at'], w), q={n: m(q, b['q'][n]) for n, q in a['q'].items()}, w={n: m(q, b['w'][n]) for n, q in a['w'].items()}, **{s: mixfoot(a[s], b[s], w) for s in SIDES})
def mixfoot(a, b, w): return dict(ball=a['ball'].lerp(b['ball'], w), turn=a['turn'].slerp(near(a['turn'], b['turn']), w), toe=a['toe'].slerp(near(a['toe'], b['toe']), w), knee=(a['knee'].lerp(b['knee'], w)).normalized())


run = sample('torami-rei-run-model.blend', 'Rei_Run', range(1, N + 1)); S = sample('torami-rei-idle-model.blend', 'Rei_Idle', [1])[0]
def at(u): u %= N; i = int(u); return blend(run[i], run[(i + 1) % N], u - i)
FALL = (at(1)['at'].z - at(-1)['at'].z) / 2      # how fast the hips sink where the run is joined


def sole(s, y, yaw, heel=0., x=None):
    """a foot on the floor. heel: degrees it is raised over the ball. y is on the stage"""
    b = B['foot' + s]; d = b.tail_local - b.head_local; d.z = 0; ax = Vector((0, 0, 1)).cross(d.normalized())
    return dict(ball=Vector((S[s]['ball'].x if x is None else x, y, FLOOR)), turn=(Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(math.radians(heel), 3, ax)).to_quaternion(), toe=Matrix.Rotation(math.radians(-heel), 3, ax).to_quaternion())


def swing(s, i, a, b, ua, ub, A_, B_, lift=1., rate=(None, None)):
    """a foot in the air from frame a to b: the run's own swing (its frames ua to ub), bent to leave from A_ and to arrive at B_. rate: speed of the run's clock at both ends"""
    x = (i - a) / (b - a); k = (ub - ua) / (b - a); e = at(curve((a, ua), (b, ub), a=rate[0] or k, b=rate[1] or k)(i))[s]; r0, r1 = at(ua)[s], at(ub)[s]; w0, w1 = 1 - soft(x / .7), soft((x - .3) / .7); f = dict(e); low = FLOOR + (e['ball'].z - FLOOR) * lift
    f['ball'] = Vector((e['ball'].x, e['ball'].y, low)) + (A_['ball'] - Vector((r0['ball'].x, r0['ball'].y, FLOOR + (r0['ball'].z - FLOOR) * lift))) * w0 + (B_['ball'] - Vector((r1['ball'].x, r1['ball'].y, FLOOR + (r1['ball'].z - FLOOR) * lift))) * w1
    for k in ('turn', 'toe'):
        q = e[k]
        for t, r, w in ((A_[k], r0[k], w0), (B_[k], r1[k], w1)): d = t @ r.inverted(); q = Quaternion().slerp(near(Quaternion(), d), w) @ q
        f[k] = q
    f['ball'].z = max(f['ball'].z, FLOOR); return f


# 2. the plan. i counts from 0
LEAD, REAR = S['.L']['ball'].y, S['.R']['ball'].y; YL, YR = stance.LEAD[1], stance.REAR[1]
if START:
    # sink over the lead leg, drive off it, first step with the rear leg, second step already at full speed
    PUSH, STEP, OFF, END = 15, 30, 28, 49      # rear foot leaves, rear foot lands, lead foot leaves, lead foot lands: the run begins
    LAST = END - 9; W = N - 9                  # from here on the feet do what they do in the run. W: the run's clock at that moment
    v = curve((0, 0), (5, .001), (10, .012), (18, .040), (28, .062), (38, V), (END, V))
    path = [0.]
    for i in range(END): path.append(path[-1] + (v(i) + v(i + 1)) / 2)
    FIRST = at(W)['.R']['ball'].y - (path[LAST] - path[STEP])      # so that it leaves the floor where the run does
    high = curve((0, S['at'].z), (8, .762), (PUSH, .800), (24, .850), (STEP, .836), (STEP + 5, .800), (LAST, at(W)['at'].z), (LAST + 4, at(W + 4)['at'].z), (END, at(0)['at'].z), b=FALL)
    beat = curve((0, 9.5), (9, 10), (STEP - 3, 18), (LAST, W), (END, N), b=1); mine = curve((3, 0), (22, 1)); low = curve((3, 0), (22, 1)); lean = curve((0, 0), (8, 14), (18, 21), (32, 9), (END - 4, 0))
    out_y = curve((0, 0), (9, -.055), (18, -.06), (36, 0))      # the pelvis goes ahead of its place before the feet do
    def foot(s, i):
        if s == '.L':
            if i <= OFF: return dict(sole(s, LEAD + path[i], YL, 50 * soft((i - 13) / (OFF - 13)) ** 1.2), knee=S[s]['knee'].lerp(at(9)[s]['knee'], soft(i / OFF)).normalized())
            return swing(s, i, OFF, END, 10.5, 37, foot(s, OFF), at(37)[s], .85, (None, 1))
        if i <= PUSH: return dict(sole(s, REAR + path[i], YR + 18 * soft(i / PUSH), 16 + 46 * soft((i - 4) / (PUSH - 4))), knee=S[s]['knee'])
        land = dict(at(19.5)[s]); land['ball'] = Vector((land['ball'].x, FIRST, FLOOR))
        if i < STEP: return swing(s, i, PUSH, STEP, 31, 56.5, foot(s, PUSH), land, .62)
        if i <= LAST: r = at(curve((STEP, 19.5), (LAST, W), a=(W - 19.5) / (LAST - STEP), b=1)(i))[s]; return dict(r, ball=Vector((land['ball'].x, FIRST + path[i] - path[STEP], FLOOR)))
        return catch(s, i, foot(s, LAST))
    def catch(s, i, a):
        """the last frames of a foot that already moves as in the run: what is left of the difference fades out"""
        r0, r = at(W)[s], at(W + i - LAST)[s]; w = 1 - soft((i - LAST) / (END - LAST - 1)); return dict(r, ball=r['ball'] + (a['ball'] - r0['ball']) * w, turn=Quaternion().slerp(near(Quaternion(), a['turn'] @ r0['turn'].inverted()), w) @ r['turn'])
    marks = (('가라앉기', 1), ('밀기', 9), ('첫 걸음', STEP + 1), ('달리기', END + 1))
else:
    # the lead foot lands as in the run, the rear foot lands turned out and brakes, the lead foot stamps down in front, one short give of the knees and she stands
    OFF, STEP, STAMP, HALT, END = 11, 17, 33, 45, 48      # lead foot leaves, rear foot lands, lead foot lands, no more travel, stance
    v = lambda i: V * max(0, 1 - max(0, i - 1) / (HALT - 1)) ** 1.02
    path = [0.]
    for i in range(END): path.append(path[-1] + (v(i) + v(i + 1)) / 2)
    brake = REAR - (path[-1] - path[STEP])      # where the rear foot has to land so that it ends in its place
    high = curve((0, at(0)['at'].z), (5, at(5)['at'].z), (12, .850), (STEP, .826), (STEP + 7, .770), (30, .796), (STAMP, .786), (STAMP + 4, .760), (STAMP + 10, .828), (END, S['at'].z), a=FALL)
    beat = curve((0, 0), (STEP, 18), (27, 20), (STAMP + 31, 20.5), a=1); mine = curve((9, 1), (STAMP + 2, 0)); low = curve((10, 1), (STAMP, 0)); lean = curve((0, 0), (8, -5), (STEP + 5, -22), (29, -17), (STAMP + 6, 5), (END, 0))
    out_y = curve((0, 0), (STEP, .02), (26, .06), (STAMP + 6, -.018), (END, 0))
    def foot(s, i):
        if s == '.R':
            land = dict(sole(s, brake, YR, 4), knee=S[s]['knee'])
            if i < STEP: return swing(s, i, 0, STEP, 0, 19.5, at(0)[s], land, rate=(1, None))
            return dict(sole(s, brake + path[i] - path[STEP], YR, 4 * (1 - soft((i - STEP) / 3)) + 30 * soft((i - 24) / (STAMP + 5 - 24)) - 14 * soft((i - STAMP - 5) / 9)), knee=at(20)[s]['knee'].lerp(S[s]['knee'], soft((i - STEP) / 12)).normalized())
        if i <= OFF: r = at(curve((0, 0), (OFF, 10), a=1)(i))[s]; return dict(r, ball=Vector((r['ball'].x, at(0)[s]['ball'].y + path[i], FLOOR + (at(0)[s]['ball'].z - FLOOR) * (1 - soft(i / 2)))))
        y = LEAD - (path[-1] - path[STAMP]); land = dict(sole(s, y, YL, -13), knee=S[s]['knee'])      # heel first
        if i < STAMP: return swing(s, i, OFF, STAMP, 10, 36, foot(s, OFF), land, .85)
        return dict(sole(s, y + path[i] - path[STAMP], YL, -13 * (1 - soft((i - STAMP) / 3))), knee=S[s]['knee'])
    marks = (('달리기', 1), ('버티기', STEP + 1), ('쿵', STAMP + 1), ('대기', END + 1))

# 3. put it together frame by frame
rig.animation_data.action = None; c = Clip(rig, 'Rei_Run_Start' if START else 'Rei_Run_Stop')
for s in SIDES: P['ik_hand' + s]['IK'] = 0.; P['ik_hand' + s].keyframe_insert('["IK"]', frame=1)
FULL = B['thigh.L'].length + B['shin.L'].length; worst = 0.
for i in range(END + 1):
    r = at(beat(i)); w = mine(i); e = blend(S, r, w); hipw = low(i); f = i + 1; exact = i in (0, END)      # the ends are the finished poses themselves
    hq = S['q']['hips'].slerp(near(S['q']['hips'], r['q']['hips']), hipw); p = Vector((e['at'].x, S['at'].y + (r['at'].y - S['at'].y) * hipw + out_y(i), high(i)))
    tilt = lean(i); G = {}
    def world(n, q): u = B[n].parent; g = (G[u.name] if u and u.name in G else Matrix.Identity(3)) @ rest[n] @ q.to_matrix() @ rest[n].inverted(); G[n] = g; return q
    R = Matrix.Rotation(math.radians(tilt * .45), 3, 'X'); hq = (rest['hips'].inverted() @ R @ rest['hips'] @ hq.to_matrix()).to_quaternion(); world('hips', hq); Q = {'hips': hq}
    for n, k in (('spine', .2), ('chest', .2), ('upper_chest', .15)): X = rest[n].inverted() @ G[B[n].parent.name].inverted() @ Matrix.Rotation(math.radians(tilt * k), 3, 'X') @ G[B[n].parent.name] @ rest[n]; Q[n] = world(n, (X @ e['q'][n].to_matrix()).to_quaternion())
    for n in ('neck', 'head'):      # the eyes stay on the opponent whatever the trunk does
        t = e['w'][n].to_matrix(); u = G[B[n].parent.name]
        if n == 'neck': t = Matrix.Rotation(math.radians(tilt * .3), 3, 'X') @ t
        Q[n] = world(n, (rest[n].inverted() @ u.inverted() @ t @ rest[n]).to_quaternion())
    for n in BODY[6:]: Q[n] = e['q'][n]
    for n, q in Q.items(): c._key(n, f, rest['hips'].inverted() @ (p - B['hips'].head_local) if n == 'hips' else None, q, LINEAR)
    H = G['hips']; joint = {s: p + H @ (B['thigh' + s].head_local - B['hips'].head_local) for s in SIDES}
    for s in SIDES:
        t = foot(s, i); T = t['turn'].to_matrix(); arm = B['foot' + s].head_local - B['toes' + s].head_local; ank = t['ball'] + T @ arm; far = (ank - joint[s]).length / FULL
        if far > .985 and not exact:      # never quite straight: a foot behind her goes up on its toes, one in front is drawn in
            worst = max(worst, far)
            if ank.y > joint[s].y and t['ball'].z < FLOOR + .02:
                for d in range(1, 60):
                    T2 = Matrix.Rotation(math.radians(d), 3, 'X') @ T; ank = t['ball'] + T2 @ arm
                    if (ank - joint[s]).length / FULL <= .985: break
                T = T2; t['toe'] = (T2.inverted() @ T @ Matrix.Rotation(math.radians(-d), 3, 'X')).to_quaternion() @ t['toe']
            else: ank = joint[s] + (ank - joint[s]) * (.985 / far)
        c.place('ik_foot' + s, f, T @ rest['ik_foot' + s], ank, LINEAR); c._key('toes' + s, f, None, (rest['toes' + s].inverted() @ t['toe'].to_matrix() @ rest['toes' + s]).to_quaternion(), LINEAR)
        d = ank - joint[s]; k = t['knee'] - d * (t['knee'].dot(d) / d.length_squared); c.pole('leg' + s, f, joint[s] + d * .5 + k.normalized() * .9, LINEAR)
print('longest reach', round(worst, 3), 'of the leg. metres covered', round(path[-1], 3), 'in', END, 'frames')
c.act['travel'] = path; c.act['stride'] = V * N; c.act['from'], c.act['to'] = ('Idle', 'Run') if START else ('Run', 'Idle')      # what the coat and hair need to know
o = Clip(opp, 'Opponent_Guard', mirror=True); scene.guard(o, 1); stance.feet(o, 1)
scene.finish(out, rig, opp, END + 1, stance.RANGE, marks, travel=V, path=[x - path[-1] for x in path] if START else path, gap=V * N / 4)
