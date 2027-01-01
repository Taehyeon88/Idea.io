"""Torami Rei's attacks as separate skills, and what each one does to the opponent. used by build_combo.py
A lead straight, B reverse punch, C rear low kick, after the mitt work (combo-pull, combo-a, low-fold) in references/극진가라데-스타일.
every skill starts from the stance and returns to it with both feet where they were, so any skill can follow any other.
a combo never changes a skill: it only decides on which frame the next one takes over"""
import math
import scene, stance
from limbs import STEP, arm, bend, go, joint, leg, read_arm, track
from rigkit import SPINE, Clip, euler
from mathutils import Matrix, Vector

# frames at 60 fps. HIT: contact. OUT: the first frame on which another skill may take over. END: stance
A = dict(HIT=7, OUT=9, END=25)
B = dict(HIT=9, OUT=27, END=27)
C = dict(HIT=22, OUT=53, END=53)
X, Y, Z = stance.HIPS; (LX, LY), LYAW = stance.LEAD; (RX, RY), RYAW, HEEL = stance.REAR
KNEE_L, KNEE_R = Vector((.08, -1.1, .55)), Vector((-.50, -.45, .45))
REACH = .512        # shoulder to wrist of an arm that is straight but not locked


def lean(deg, side=0): return Matrix.Rotation(math.radians(deg), 3, 'X') @ Matrix.Rotation(math.radians(side), 3, 'Y')
def turnz(deg): return Matrix.Rotation(math.radians(deg), 3, 'Z')
def every(keys): return range(min(keys), max(keys) + 1)


def body(c, hips, chest):
    """hips {frame: (x, y, z, yaw, lean, side)}, chest {frame: (yaw, lean, side)}. both seen from the stage: lean goes to the opponent however far she is turned.
    yaw > 0 brings the right shoulder forward"""
    P, Q = track(hips), track(chest); rest = c.rig.data.bones['hips'].head_local
    for f in every(hips):
        x, y, z, yaw, fwd, side = P(f); cy, cl, cs = Q(f); H = lean(fwd, side) @ turnz(yaw); U = lean(cl, cs) @ turnz(cy)
        c.turn('hips', f, H, STEP, Vector((x, y, z)) - rest); axis, angle = (H.inverted() @ U).to_quaternion().to_axis_angle()
        for b, w in SPINE: c.turn(b, f, Matrix.Rotation(angle * w, 3, axis), STEP)


def clavicles(c, left, right):
    """{frame: (yaw, side)}"""
    for b, keys in (('clavicle.L', left), ('clavicle.R', right)):
        T = track(keys)
        for f in every(keys): y, s = T(f); c.turn(b, f, euler(y, 0, s), STEP)


def foot(c, sd, keys, knee):
    """{frame: (x, y, yaw, heel, lift)}, knee {frame: where the knee points}"""
    T, K = track(keys), track(knee)
    for f in every(keys): x, y, yaw, heel, lift = T(f); c.foot(sd, f, (x, y), yaw, heel, lift, STEP)
    for f in every(knee): c.pole('leg' + sd, f, K(f), STEP)


def fist(c, sd, keys):
    """{frame: (wrist, knuckles, palm, side the elbow points to)} on the stage"""
    T = [track({f: k[i] for f, k in keys.items()}) for i in range(4)]; a, b = (c.rig.data.bones[n + sd].length for n in ('upper_arm', 'forearm'))
    for f in every(keys):
        w, k, p, e = (Vector(t(f)) for t in T); c.hand(sd, f, w, k, p, STEP); go(f); s = joint(c, 'upper_arm' + sd); d = w - s; r = min(d.length, a + b - .001); d.normalize()
        n = (e - d * e.dot(d)).normalized(); u = (a * a - b * b + r * r) / (2 * r); m = s + d * u + n * math.sqrt(max(0, a * a - u * u)); bend(c, 'arm' + sd, 'forearm' + sd, f, s, m, w, n * .45)


def guard_hand(c, sd, f=1):
    """the hand as it is on this frame, in the form fist() takes"""
    go(f); s, e, w = (joint(c, b + sd) for b in ('upper_arm', 'forearm', 'hand')); M = c.P[c._n('ik_hand' + sd)].matrix; d = (w - s).normalized(); o = e - s
    return w, c._v(M.col[1].to_3d()), c._v(M.col[2].to_3d()), (o - d * o.dot(d)).normalized()


def aim(c, sd, f, x, z):
    """wrist of a straight arm that reaches for a point straight ahead"""
    go(f); s = joint(c, 'upper_arm' + sd); return Vector((x, s.y - math.sqrt(REACH ** 2 - (x - s.x) ** 2 - (z - s.z) ** 2), z))


def look(c, keys):
    """1: the head comes up out of the bowed stance"""
    T = track(keys); k = {f: float(T(f)[0]) for f in every(keys)}
    c.gaze(list(k), stance.YAW, {f: stance.BOW - 5 * v for f, v in k.items()}, {f: stance.NECK + 7 * v for f, v in k.items()})


def start(rig, name): c = Clip(rig, name); stance.idle(c, 1); stance.feet(c, 1); return c
def close(c, end): stance.idle(c, end); stance.feet(c, end)


def seen(R): e = R.to_euler('ZYX'); return math.degrees(e.z), math.degrees(e.x), math.degrees(e.y)
STAND_H, STAND_C = (X, Y, Z, *seen(euler(-34, 2))), seen(euler(-34, 2) @ euler(stance.TURN))       # the stance in the terms of body()
def left_foot(yaw=0, heel=0): return (LX, LY, LYAW + yaw, heel, 0)
def right_foot(yaw=0, heel=0): return (RX, RY, RYAW + yaw, HEEL + heel, 0)


def skill_a(rig):
    """lead straight. no wind-up: the shoulder and the fist leave together, the weight falls onto the front foot, and the fist is pulled back as soon as it has sunk in"""
    c = start(rig, 'Skill_A_Lead_Straight'); h, e = A['HIT'], A['END']; g = guard_hand(c, '.L'); r0 = read_arm(c, '.R', 1)
    body(c, {1: STAND_H, 3: (X, -.03, .840, -36, 3, 0), h - 1: (X, -.105, .812, -46, 6, 0), h + 2: (X, -.120, .806, -48, 6, 0), h + 7: (X, -.060, .826, -40, 4, 0), h + 13: (X, -.010, .845, -35, 2, 0), e: STAND_H},
         {1: STAND_C, 3: (-52, 3, 0), h: (-78, 15, 0), h + 2: (-80, 17, 0), h + 7: (-60, 9, 0), h + 13: (-50, 3, 0), e: STAND_C})
    clavicles(c, {1: (-20, 16), h: (-30, 6), h + 2: (-31, 5), h + 9: (-21, 14), e: (-20, 16)}, {1: (0, 0), h: (-6, 0), h + 9: (-1, 0), e: (0, 0)})
    foot(c, '.L', {1: left_foot(), e: left_foot()}, {1: KNEE_L, h: KNEE_L, e: KNEE_L}); foot(c, '.R', {1: right_foot(), h: right_foot(6, 12), h + 2: right_foot(6, 13), h + 12: right_foot(0, 1), e: right_foot()}, {1: KNEE_R, e: KNEE_R})
    t = aim(c, '.L', h, -.03, 1.185); on = t + Vector((0, -.02, -.003)); half = t.lerp(g[0], .55) + Vector((.02, 0, -.045)); flat = ((-.03, -1, -.02), (-.30, 0, -1), (.55, 0, -.80))
    fist(c, '.L', {1: g, 3: (g[0].lerp(t, .04) + Vector((.015, 0, -.025)), (-.12, -.70, .60), (-1, -.05, -.10), (.75, .10, -.65)), 5: (g[0].lerp(t, .36) + Vector((.005, 0, -.012)), (-.06, -.98, .15), (-.75, 0, -.60), (.65, .05, -.75)), h: (t, *flat), h + 2: (on, *flat),
                   h + 6: (half, (-.10, -.88, .42), (-.85, 0, -.35), (.65, .1, -.75)), h + 11: (g[0] + Vector((.005, -.03, -.012)), (-.15, -.50, .85), (-1, -.08, -.05), g[3]), e - 2: g, e: g})
    arm(c, '.R', {1: r0, h: r0, e: r0}); look(c, {1: 0, h: 1, h + 5: .8, e - 3: 0, e: 0}); close(c, e); return c


def skill_b(rig):
    """reverse punch from the chest. the hip turns first, the other hand is torn back to the belt, and nothing stays out there: a fifth of a second later the fist is half way home"""
    c = start(rig, 'Skill_B_Reverse_Punch'); h, e = B['HIT'], B['END']; gr, gl = guard_hand(c, '.R'), guard_hand(c, '.L')
    body(c, {1: STAND_H, 3: (X, -.02, .838, -32, 3, 0), 6: (X, -.080, .808, 4, 6, 0), h - 2: (X, -.110, .794, 22, 8, 0), h + 2: (X, -.132, .784, 26, 9, 0), h + 4: (X, -.129, .786, 25, 9, 0), h + 9: (X, -.062, .820, -6, 5, 0), h + 14: (X, -.012, .844, -31, 2, 0), e: STAND_H},
         {1: STAND_C, 3: (-49, 3, 0), 6: (-14, 10, 0), h - 1: (52, 19, 0), h + 2: (60, 22, 0), h + 4: (58, 21, 0), h + 9: (0, 12, 0), h + 14: (-44, 4, 0), e: STAND_C})
    clavicles(c, {1: (-20, 16), h: (6, 6), h + 4: (6, 6), h + 13: (-18, 15), e: (-20, 16)}, {1: (0, 0), 4: (-4, 0), h: (16, 0), h + 4: (16, 0), h + 11: (2, 0), e: (0, 0)})
    foot(c, '.L', {1: left_foot(), h: left_foot(4), h + 4: left_foot(4), e: left_foot()}, {1: KNEE_L, h: (.14, -1.35, .55), h + 4: (.14, -1.35, .55), h + 14: KNEE_L, e: KNEE_L})
    foot(c, '.R', {1: right_foot(), h - 2: right_foot(20, 24), h + 4: right_foot(22, 27), h + 13: right_foot(2, 3), e: right_foot()}, {1: KNEE_R, h: (-.40, -.80, .35), h + 4: (-.40, -.80, .35), h + 13: KNEE_R, e: KNEE_R})
    t = aim(c, '.R', h, -.05, 1.180); on = t + Vector((0, -.03, -.004)); flat = ((.04, -1, 0), (.12, 0, -1), (-.60, 0, -.80))
    fist(c, '.R', {1: gr, 3: (gr[0] + Vector((.01, .01, -.03)), (.08, -.80, .55), (1, 0, .05), (-.45, .55, -.70)), 6: (gr[0].lerp(t, .22) + Vector((0, 0, -.03)), (.04, -.98, .16), (.95, 0, -.30), (-.60, .35, -.70)), h: (t, *flat), h + 2: (on, *flat), h + 4: (on + Vector((0, .008, 0)), *flat),
                   h + 9: (t.lerp(gr[0], .55) + Vector((-.01, 0, -.045)), (.08, -.90, .40), (.85, 0, -.45), (-.60, .30, -.70)), h + 14: (gr[0] + Vector((.005, -.02, -.015)), (.10, -.68, .72), (1, .08, .05), gr[3]), e - 1: gr, e: gr})
    belt = ((-.08, -1, .08), (-.45, 0, .90), (.35, .90, .05)); hip = Vector((.225, -.165, .965))
    fist(c, '.L', {1: gl, 4: (gl[0].lerp(hip, .30), (-.12, -.75, .55), (-1, 0, .15), (.70, .35, -.50)), h: (hip, *belt), h + 4: (hip + Vector((0, -.005, 0)), *belt), h + 9: (gl[0].lerp(hip, .50) + Vector((.02, 0, -.01)), (-.12, -.80, .50), (-.95, 0, .35), (.70, .40, -.50)), h + 14: (gl[0] + Vector((.01, .01, -.01)), gl[1], gl[2], gl[3]), e - 1: gl, e: gl})
    look(c, {1: 0, h: 1, h + 5: 1, e - 3: 0, e: 0}); close(c, e); return c


def skill_c(rig):
    """rear low kick. the knee comes up first and higher than the target, the shin whips round and down into the thigh, and folds back before the knee drops"""
    c = start(rig, 'Skill_C_Low_Kick'); h, e = C['HIT'], C['END']; up, off, fold, dug, back, down = 8, 10, h - 4, h + 5, h + 13, h + 21
    body(c, {1: STAND_H, up: (.00, -.055, .832, -40, 4, 0), off + 3: (.03, -.140, .846, -4, 3, 3), fold: (.05, -.220, .868, 38, 1, 9), h: (.060, -.262, .872, 62, 1, 11), dug: (.060, -.272, .868, 67, 1, 10), back: (.048, -.215, .866, 36, 1, 6), down - 3: (.02, -.090, .850, -8, 3, 1), down + 3: (.00, -.020, .840, -31, 3, 0), e: STAND_H},
         {1: STAND_C, up: (-34, 6, 0), off + 3: (-16, 5, 2), fold: (12, 2, 3), h: (27, -2, 2), dug: (33, -1, 2), back: (14, 2, 2), down: (-42, 5, 0), e: STAND_C})
    clavicles(c, {1: (-20, 16), up: (-6, 0), h: (-6, 0), down: (-15, 11), e: (-20, 16)}, {1: (0, 0), up: (8, 0), fold: (4, -7), h: (4, -10), back: (4, -7), down: (2, 0), e: (0, 0)})      # the shoulder of the thrown arm drops, or the coat on it covers her mouth
    # the front foot turns on its ball. low kick: less than a full turn, the knee stays bent
    foot(c, '.L', {1: left_foot(), up: left_foot(0, 1), off + 3: left_foot(26, 9), fold: left_foot(62, 11), h: left_foot(80, 9), dug: left_foot(84, 8), back: left_foot(58, 10), down - 2: left_foot(12, 7), down + 4: left_foot(), e: left_foot()},
         {1: KNEE_L, up: KNEE_L, off + 3: (.55, -1.1, .55), fold: (1.0, -.98, .55), h: (1.20, -.70, .55), dug: (1.20, -.66, .55), back: (1.0, -.98, .55), down - 2: (.35, -1.1, .55), down + 4: KNEE_L, e: KNEE_L})
    foot(c, '.R', {1: right_foot(), up - 2: right_foot(0, 6), off: right_foot(0, 26)}, {1: KNEE_R, off: KNEE_R}); foot(c, '.R', {down: right_foot(0, 14), down + 5: right_foot(0, 2), e: right_foot()}, {down: KNEE_R, e: KNEE_R})
    leg(c, '.R', {off + 3: ((-.44, -.26, -.86), (.22, -.88, .40), 96), off + 5: ((-.48, -.58, -.66), (.36, -.70, .52), 72), fold - 1: ((-.48, -.80, -.36), (.52, -.45, .60), 58), fold: ((-.44, -.89, -.10), (.66, -.22, .62), 54), h - 2: ((-.24, -.96, -.10), (.86, -.14, .46), 88), h: ((.035, -.96, -.27), (.92, .02, .36), 166),
                  h + 2: ((.075, -.95, -.29), (.92, .06, .36), 166), dug: ((.125, -.94, -.30), (.90, .08, .40), 161), h + 9: ((.00, -.97, -.24), (.70, -.12, .70), 128), back: ((-.20, -.95, -.24), (.40, -.20, .88), 96), h + 17: ((-.24, -.80, -.55), (.15, -.55, .80), 88), h + 19: ((-.22, -.46, -.86), (0, -.85, .42), 104)},
        off, down, {off: 10, fold: 45, h: 58, dug: 58, back: 40, down: 10})
    c.turn('toes.R', off + 3, euler(), STEP); c.turn('toes.R', down - 4, euler(), STEP)
    # the arm on the kicking side covers the face, then is thrown down beside the hip, not behind it: there it would cut through the coat. the other fist never leaves the jaw
    r0, l0 = read_arm(c, '.R', 1), read_arm(c, '.L', 1); chin = ((.34, -.58, -.74), (-.60, -.22, .77), None, (-.5, .8, .2))
    arm(c, '.R', {1: r0, up: ((-.05, -.92, -.06), (.35, -.62, .70), None, (.7, .5, .1)), off + 3: ((-.28, -.74, -.60), (.20, -.86, -.10), None, (.9, .1, .2)), fold: ((-.42, -.08, -.90), (-.14, -.50, -.85), None, (.9, -.2, -.1)), h: ((-.42, .10, -.90), (-.16, -.42, -.89), None, (.9, -.1, -.3)),
                  dug: ((-.42, .08, -.90), (-.16, -.46, -.87), None, (.9, -.1, -.3)), back: ((-.40, -.02, -.91), (-.08, -.78, -.40), None, (.9, .2, 0)), down: r0, e: r0})
    arm(c, '.L', {1: l0, up + 2: chin, back: chin, down + 3: l0, e: l0}); look(c, {1: 0, up: .5, off + 4: 1, back: 1, down + 3: 0, e: 0}); close(c, e); return c


# ---- the opponent. a reaction starts on the frame of contact. he stands the other way round, so his front stays open to the camera ----

def struck(rig, name, end, hips, chest, nod, lead=None, rear=None, knee=None, arms=None):
    """arms {frame: {side: shape}}. an empty shape holds the guard until that frame"""
    c = Clip(rig, name, mirror=True); scene.guard(c, 1); stance.feet(c, 1); body(c, {1: STAND_H, **hips, end: STAND_H}, {1: STAND_C, **chest, end: STAND_C})
    clavicles(c, {1: (-20, 16), end: (-20, 16)}, {1: (0, 0), end: (0, 0)}); foot(c, '.L', {1: left_foot(), **(lead or {}), end: left_foot()}, {1: KNEE_L, **(knee or {}), end: KNEE_L})
    foot(c, '.R', {1: right_foot(), **(rear or {}), end: right_foot()}, {1: KNEE_R, end: KNEE_R}); arms = arms or {}
    for sd in ('.L', '.R'): r = read_arm(c, sd, 1); arm(c, sd, {1: r, **{f: k.get(sd, r) for f, k in arms.items()}, end: r})
    T = track({1: 4, **nod, end: 4}); c.gaze(range(1, end + 1), 0, {f: float(T(f)[0]) for f in range(1, end + 1)}); scene.guard(c, end); stance.feet(c, end); return c


def struck_a(rig):
    """chest knocked in, the head follows late"""
    return struck(rig, 'Hit_by_A', 30, {3: (X, .055, .838, -31, 3, 0), 6: (X, .090, .830, -30, 4, 0), 18: (X, .030, .843, -33, 2, 0)}, {3: (-40, 6, 0), 6: (-38, 12, 0), 18: (-46, 5, 0)}, {3: 6, 7: 19, 20: 8}, rear={5: right_foot(0, -9), 20: right_foot(0, -2)})


def struck_b(rig):
    """folds over the fist, the rear foot has to catch him"""
    back = lambda k, heel=0: (RX, RY + .10 * k, RYAW, HEEL + heel, 0)
    return struck(rig, 'Hit_by_B', 44, {3: (X, .085, .828, -26, 5, 0), 7: (X, .170, .798, -22, 8, 0), 16: (X, .150, .802, -25, 7, 0), 28: (X, .030, .840, -33, 3, 0)}, {3: (-30, 16, 0), 7: (-18, 31, 0), 16: (-24, 25, 0), 28: (-45, 6, 0)}, {3: 10, 8: 30, 18: 24, 34: 7},
                  rear={3: (RX, RY + .03, RYAW, HEEL + 4, .012), 7: back(1, -12), 24: back(1, -10), 29: (RX, RY + .05, RYAW, HEEL + 2, .015), 34: back(0)})


def struck_c(rig):
    """the front leg is kicked out from the inside and gives way, the body drops over it and the lead hand falls to the thigh"""
    low = ((.62, -.42, -.66), (.02, -.72, -.69), None, (-.6, .2, -.5))
    return struck(rig, 'Hit_by_C', 74, {3: (.00, .01, .815, -36, 5, 2), 8: (.02, .00, .735, -42, 9, 6), 14: (.03, .00, .700, -44, 10, 7), 30: (.03, .00, .712, -43, 10, 6), 56: (.00, .00, .838, -35, 3, 1)},
                  {3: (-46, 12, 3), 8: (-42, 30, 9), 14: (-40, 36, 11), 30: (-41, 32, 9), 56: (-47, 5, 1)}, {3: 8, 9: 26, 16: 32, 32: 26, 58: 6},
                  lead={3: (LX + .06, LY + .01, LYAW + 8, 6, .010), 7: (LX + .15, LY + .03, LYAW + 20, 14, .012), 11: (LX + .15, LY + .03, LYAW + 22, 16, 0), 38: (LX + .15, LY + .03, LYAW + 20, 12, 0), 45: (LX + .07, LY + .015, LYAW + 8, 6, .02), 52: left_foot()},
                  knee={5: (.45, -1.05, .50), 14: (.62, -.98, .42), 34: (.55, -1.0, .45), 54: KNEE_L}, arms={8: {}, 22: {'.L': low}, 34: {'.L': low}})


SKILLS = {'A': (skill_a, struck_a, A), 'B': (skill_b, struck_b, B), 'C': (skill_c, struck_c, C)}
