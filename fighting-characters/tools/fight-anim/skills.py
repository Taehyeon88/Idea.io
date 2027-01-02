"""Torami Rei's attacks as separate skills, and what each one does to the opponent. used by build_combo.py
A lead straight, B reverse punch, C rear low kick, D lead middle kick after a change of feet, E rear high kick, F lead front kick, after the mitt work (combo-pull, combo-a, combo-b, low-fold, mid-whip, high-whip, high-fold, front-fold) in references/극진가라데-스타일.
every skill starts from the stance and returns to it with both feet where they were, so any skill can follow any other.
a combo never changes a skill: it only decides on which frame the next one takes over"""
import math
import scene, stance
from limbs import STEP, arm, bend, go, guard_hand, joint, leg, read_arm, swing_arm, track
from rigkit import SPINE, Clip, euler
from mathutils import Matrix, Vector

# the poses only. how long a skill takes in the game stands in timing.py, which reads the poses at its own speed. HIT: contact. END: stance
A = dict(HIT=7, END=25)
B = dict(HIT=9, END=27)
C = dict(HIT=22, END=53)
D = dict(HIT=20, END=56)
E = dict(HIT=24, END=60)
F = dict(HIT=18, END=48)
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
    go(1); w0 = (g[0] - joint(c, 'upper_arm.L')).normalized(); hit = (aim(c, '.L', h, -.03, 1.185) - joint(c, 'upper_arm.L')).normalized(); flat, tuck = (-.30, 0, -1), Vector((.60, 0, -.76)); way = lambda k: tuple(w0.lerp(hit, k)); side = lambda k: tuple(g[3].lerp(tuck, k))
    swing_arm(c, '.L', g, e, angle={2: 53.5, 3: 56, 4: 62.5, 5: 76, 6: 103, h: 145, h + 2: 165, h + 3: 146, h + 4: 118, h + 5: 96, h + 6: 80, h + 7: 69, h + 9: 57, h + 12: 53}, way={3: way(.08), 4: way(.25), 5: way(.55), 6: way(.85), h: way(1), h + 2: way(1), h + 4: way(.80), h + 6: way(.40), h + 9: way(.10)},
              side={5: side(.35), h: side(1), h + 2: side(1), h + 6: side(.4)}, wrist={3: .60, 5: .15, h: .10, h + 2: .10, h + 5: .10, h + 12: .95}, palm={3: (-.97, 0, -.22), 5: (-.85, 0, -.50), h: flat, h + 2: flat, h + 5: (-.75, 0, -.65), h + 9: (-.97, 0, -.22)})
    arm(c, '.R', {1: r0, h: r0, e: r0}); look(c, {1: 0, h: 1, h + 5: .8, e - 3: 0, e: 0}); close(c, e); return c


def skill_b(rig):
    """reverse punch from the chest. the hip turns first, the other hand is torn back to the belt, and nothing stays out there: a fifth of a second later the fist is half way home"""
    c = start(rig, 'Skill_B_Reverse_Punch'); h, e = B['HIT'], B['END']; gr, gl = guard_hand(c, '.R'), guard_hand(c, '.L')
    body(c, {1: STAND_H, 3: (X, -.02, .838, -32, 3, 0), 6: (X, -.080, .808, 4, 6, 0), h - 2: (X, -.110, .794, 22, 8, 0), h + 2: (X, -.132, .784, 26, 9, 0), h + 4: (X, -.129, .786, 25, 9, 0), h + 9: (X, -.062, .820, -6, 5, 0), h + 14: (X, -.012, .844, -31, 2, 0), e: STAND_H},
         {1: STAND_C, 3: (-49, 3, 0), 6: (-14, 10, 0), h - 1: (52, 19, 0), h + 2: (60, 22, 0), h + 4: (58, 21, 0), h + 9: (0, 12, 0), h + 14: (-44, 4, 0), e: STAND_C})
    clavicles(c, {1: (-20, 16), h: (6, 6), h + 4: (6, 6), h + 13: (-18, 15), e: (-20, 16)}, {1: (0, 0), 4: (-4, 0), h: (16, 0), h + 4: (16, 0), h + 11: (2, 0), e: (0, 0)})
    foot(c, '.L', {1: left_foot(), h: left_foot(4), h + 4: left_foot(4), e: left_foot()}, {1: KNEE_L, h: (.14, -1.35, .55), h + 4: (.14, -1.35, .55), h + 14: KNEE_L, e: KNEE_L})
    foot(c, '.R', {1: right_foot(), h - 2: right_foot(20, 24), h + 4: right_foot(22, 27), h + 13: right_foot(2, 3), e: right_foot()}, {1: KNEE_R, h: (-.40, -.80, .35), h + 4: (-.40, -.80, .35), h + 13: KNEE_R, e: KNEE_R})
    go(1); w0 = (gr[0] - joint(c, 'upper_arm.R')).normalized(); hit = (aim(c, '.R', h, -.05, 1.180) - joint(c, 'upper_arm.R')).normalized(); flat, tuck = (.12, 0, -1), Vector((-.60, 0, -.80)); way = lambda k: tuple(w0.lerp(hit, k)); side = lambda k: tuple(gr[3].lerp(tuck, k))
    swing_arm(c, '.R', gr, e, angle={3: 80, 4: 77, 5: 74, 6: 72, 7: 75, 8: 96, h: 139, h + 2: 170, h + 4: 170, h + 5: 152, h + 6: 128, h + 7: 108, h + 8: 95, h + 10: 84, h + 14: 81}, way={3: way(.01), 5: way(.06), 6: way(.16), 7: way(.42), 8: way(.80), h: way(1), h + 4: way(1), h + 6: way(.82), h + 9: way(.32), h + 13: way(.04)},
              side={5: side(.4), h - 1: side(1), h + 6: side(1), h + 12: side(.15)}, wrist={4: .45, 6: .1, h - 1: 0, h + 6: 0, h + 15: .95}, palm={3: (1, 0, 0), 6: (.85, 0, -.50), h: flat, h + 4: flat, h + 8: (.80, 0, -.60), h + 12: (1, .05, 0)}, lift={h - 3: 0, h: 8, h + 4: 8, h + 7: 0})
    # the other hand is torn back to the belt, the elbow leads and the fist turns up
    go(1); l0 = (gl[0] - joint(c, 'upper_arm.L')).normalized(); go(h); belt = (Vector((.215, -.145, 1.025)) - joint(c, 'upper_arm.L')).normalized(); rear = Vector((.25, .95, -.10)); to = lambda k: tuple(l0.lerp(belt, k)); out = lambda k: tuple(gl[3].lerp(rear, k))
    swing_arm(c, '.L', gl, e, angle={3: 54, 5: 60, 7: 74, h: 84, h + 4: 84, h + 7: 76, h + 11: 62, h + 15: 54}, way={3: to(.12), 5: to(.45), 7: to(.85), h: to(1), h + 4: to(1), h + 7: to(.75), h + 11: to(.25), h + 15: to(.02)},
              side={4: out(.25), h - 1: out(1), h + 5: out(1), h + 11: out(.3)}, wrist={3: .6, 6: 0, h + 7: 0, h + 15: .9}, palm={4: (-1, 0, .10), h: (-.45, 0, .90), h + 4: (-.45, 0, .90), h + 10: (-1, 0, .15)})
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


def skill_d(rig):
    """middle kick of the lead leg after a change of feet (combo-b, mid-whip). the feet change places under her, the knee comes up first, the shin whips round into the side of the trunk and folds back before the thigh drops.
    the kicking foot comes down in front, where it stood, and the other one goes back: she is in the stance again without a second change"""
    c = start(rig, 'Skill_D_Middle_Kick'); h, e = D['HIT'], D['END']; set_, off, fold, dug, back, down, home = 9, 10, h - 4, h + 5, h + 13, h + 23, h + 31
    body(c, {1: STAND_H, 5: (-.01, -.060, .852, -10, 3, 0), set_: (-.02, -.110, .836, 16, 5, 0), 13: (-.03, -.200, .858, -10, 1, -2), fold: (-.045, -.285, .884, -48, -9, -5), h: (-.05, -.345, .896, -74, -17, -6), dug: (-.05, -.362, .892, -80, -17, -6), back: (-.04, -.280, .880, -62, -8, -4), h + 18: (-.02, -.170, .860, -48, 1, -1), down + 1: (X, -.075, .838, -40, 4, 0), home: (X, -.018, .842, -35, 3, 0), e: STAND_H},
         {1: STAND_C, 5: (-30, 5, 0), set_: (4, 8, 0), 13: (-4, 3, -2), fold: (-24, -18, -5), h: (-44, -36, -6), dug: (-48, -35, -6), back: (-46, -19, -4), down: (-50, 4, 0), home: (-49, 4, 0), e: STAND_C})
    clavicles(c, {1: (-20, 16), set_: (-8, 2), fold: (-4, 7), h: (-4, 9), back: (-6, 8), down: (-17, 14), e: (-20, 16)}, {1: (0, 0), set_: (6, 0), h: (6, 0), down: (2, 0), e: (0, 0)})
    turned = lambda yaw, heel: (-.085, -.330, yaw, heel, 0)
    foot(c, '.R', {1: right_foot(), 3: right_foot(0, 10), 6: (-.115, -.040, -20, 18, .030), set_: turned(8, 3), 13: turned(-16, 9), fold: turned(-54, 12), h: turned(-82, 10), dug: turned(-86, 8), back: turned(-62, 11), down - 2: turned(-44, 12), down + 1: turned(-42, 20), down + 4: (-.110, .010, -40, 20, .026), home: right_foot(0, 2), e: right_foot()},
         {1: KNEE_R, set_: (-.12, -1.25, .55), 13: (-.55, -1.15, .55), fold: (-1.05, -.98, .55), h: (-1.25, -.62, .55), dug: (-1.25, -.58, .55), back: (-1.05, -.98, .55), down: (-.70, -1.0, .50), home: KNEE_R, e: KNEE_R})
    foot(c, '.L', {1: left_foot(), 3: left_foot(4, 8), 6: (.120, -.090, 8, 14, .028), set_: (.125, .165, 30, 24, 0), off: (.125, .165, 30, 32, 0)}, {1: KNEE_L, set_: (.45, -.60, .45), off: (.45, -.60, .45)}); foot(c, '.L', {down: left_foot(0, 2), down + 3: left_foot(), e: left_foot()}, {down: KNEE_L, e: KNEE_L})
    leg(c, '.L', {13: ((.42, -.50, -.75), (-.30, -.78, .45), 84), 15: ((.44, -.76, -.46), (-.50, -.45, .62), 62), fold: ((.42, -.88, -.20), (-.64, -.26, .62), 52), h - 2: ((.36, -.93, .00), (-.84, -.12, .50), 86), h: ((.235, -.97, .075), (-.90, 0, .42), 170), h + 2: ((.175, -.98, .080), (-.90, 0, .42), 171), dug: ((.130, -.98, .075), (-.88, 0, .46), 168),
                  h + 8: ((.150, -.98, .060), (-.72, 0, .68), 142), back: ((.180, -.97, .000), (-.40, -.12, .90), 96), h + 17: ((.170, -.90, -.36), (-.15, -.40, .88), 84), h + 20: ((.140, -.70, -.68), (0, -.72, .66), 100)}, off, down, {off: 10, fold: 45, h: 58, dug: 58, back: 40, down: 5})
    c.turn('toes.L', off + 3, euler(), STEP); c.turn('toes.L', down - 4, euler(), STEP)
    # both arms open with the change of feet, then the one on the kicking side is thrown down past the hip. the other fist stays at the jaw
    r0, l0 = read_arm(c, '.R', 1), read_arm(c, '.L', 1); chin = ((-.34, -.58, -.74), (.60, -.22, .77), None, (.5, .8, .2))
    arm(c, '.L', {1: l0, set_: ((.10, -.92, .02), (-.25, -.72, .62), None, (-.7, .5, .1)), 13: ((.32, -.74, -.56), (-.10, -.90, .05), None, (-.9, .1, .2)), fold: ((.44, -.06, -.88), (.20, -.48, -.85), None, (-.9, -.2, -.1)), h: ((.44, .26, -.86), (.28, -.20, -.93), None, (-.9, -.1, -.3)),
                  dug: ((.44, .24, -.86), (.27, -.26, -.92), None, (-.9, -.1, -.3)), back: ((.40, .00, -.91), (.08, -.76, -.42), None, (-.9, .2, 0)), down + 2: l0, e: l0})
    arm(c, '.R', {1: r0, 6: ((-.62, -.20, -.74), (.05, -.86, .48), None, (.9, .3, .1)), 12: chin, back: chin, down + 4: r0, e: r0}); look(c, {1: 0, set_: .5, 13: 1, back: 1, down + 3: 0, e: 0}); close(c, e); return c


def skill_e(rig):
    """high kick of the rear leg (high-whip, high-fold). it leaves like the low kick, the knee climbs to the end still folded, and only then the shin is thrown up at the head. it springs back before the knee drops"""
    c = start(rig, 'Skill_E_High_Kick'); h, e = E['HIT'], E['END']; up, off, mid, fold, dug, back, down = 8, 10, h - 7, h - 4, h + 5, h + 13, h + 28
    body(c, {1: STAND_H, up: (.00, -.060, .828, -42, 5, 0), off + 3: (.02, -.160, .848, -6, 2, 3), mid: (.035, -.250, .876, 26, -5, 6), fold: (.045, -.315, .894, 48, -12, 8), h: (.050, -.370, .910, 76, -20, 8), dug: (.050, -.385, .906, 82, -20, 8), back: (.040, -.310, .890, 56, -11, 5), h + 20: (.02, -.180, .862, 14, 0, 2), down: (.00, -.055, .840, -28, 3, 0), e: STAND_H},
         {1: STAND_C, up: (-34, 8, 0), off + 3: (-20, 3, 1), mid: (-6, -6, 3), fold: (8, -18, 5), h: (30, -34, 6), dug: (35, -33, 6), back: (16, -18, 3), h + 20: (-16, 0, 1), down: (-44, 5, 0), e: STAND_C})
    clavicles(c, {1: (-20, 16), up: (-6, 0), h: (-6, 0), down: (-16, 12), e: (-20, 16)}, {1: (0, 0), up: (8, 0), fold: (4, -7), h: (4, -10), back: (4, -7), down: (2, 0), e: (0, 0)})
    # the front foot turns until the heel looks at him and goes up on its ball
    foot(c, '.L', {1: left_foot(), up: left_foot(0, 2), off + 3: left_foot(28, 10), fold: left_foot(70, 15), h: left_foot(98, 20), dug: left_foot(102, 18), back: left_foot(74, 15), h + 20: left_foot(34, 11), down - 1: left_foot(8, 6), down + 4: left_foot(), e: left_foot()},
         {1: KNEE_L, up: KNEE_L, off + 3: (.55, -1.1, .55), fold: (1.05, -.95, .55), h: (1.25, -.55, .55), dug: (1.25, -.50, .55), back: (1.05, -.95, .55), h + 20: (.60, -1.1, .55), down: KNEE_L, e: KNEE_L})
    foot(c, '.R', {1: right_foot(), up - 2: right_foot(0, 6), off: right_foot(0, 26)}, {1: KNEE_R, off: KNEE_R}); foot(c, '.R', {down: right_foot(0, 14), down + 4: right_foot(0, 2), e: right_foot()}, {down: KNEE_R, e: KNEE_R})
    leg(c, '.R', {off + 3: ((-.40, -.44, -.80), (.24, -.84, .45), 90), off + 5: ((-.44, -.74, -.46), (.44, -.55, .60), 64), mid: ((-.44, -.88, -.10), (.60, -.28, .66), 50), fold: ((-.42, -.86, .28), (.76, -.08, .58), 46), h - 2: ((-.30, -.82, .48), (.88, .02, .44), 88), h: ((-.185, -.765, .615), (.92, .05, .34), 172),
                  h + 2: ((-.145, -.775, .620), (.92, .05, .34), 173), dug: ((-.100, -.780, .620), (.90, .05, .38), 170), h + 8: ((-.115, -.790, .605), (.80, .10, .55), 134), back: ((-.180, -.860, .460), (.45, .30, .80), 78), h + 18: ((-.240, -.950, .080), (.20, -.02, .95), 58), h + 22: ((-.240, -.840, -.480), (.10, -.50, .84), 78), h + 25: ((-.220, -.460, -.860), (0, -.85, .42), 104)},
        off, down, {off: 10, fold: 45, h: 58, dug: 58, back: 42, down: 10})
    c.turn('toes.R', off + 3, euler(), STEP); c.turn('toes.R', down - 4, euler(), STEP)
    r0, l0 = read_arm(c, '.R', 1), read_arm(c, '.L', 1); chin = ((.34, -.58, -.74), (-.60, -.22, .77), None, (-.5, .8, .2))
    arm(c, '.R', {1: r0, up: ((-.05, -.96, .06), (.32, -.66, .68), None, (.7, .5, .1)), off + 3: ((-.28, -.80, -.50), (.16, -.90, .05), None, (.9, .1, .2)), fold: ((-.44, -.02, -.90), (-.20, -.46, -.86), None, (.9, -.2, -.1)), h: ((-.46, .16, -.88), (-.26, -.32, -.91), None, (.9, -.1, -.3)),
                  dug: ((-.46, .14, -.88), (-.25, -.36, -.90), None, (.9, -.1, -.3)), back: ((-.40, -.02, -.91), (-.08, -.78, -.40), None, (.9, .2, 0)), down: r0, e: r0})
    arm(c, '.L', {1: l0, up + 2: chin, back + 4: chin, down + 2: l0, e: l0}); look(c, {1: 0, up: .5, off + 4: 1, back: 1, down + 2: 0, e: 0}); close(c, e); return c


def skill_f(rig):
    """front kick of the lead leg (front-fold). the rear foot is drawn in and takes the weight, the heel is folded up to the seat, the knee rises, and the ball of the foot is pushed straight out. it folds again with the thigh still up.
    the arms stay at the guard: no swing, a push to keep him away"""
    c = start(rig, 'Skill_F_Front_Kick'); h, e = F['HIT'], F['END']; in_, off, fold, dug, back, down, home = 7, 8, h - 5, h + 4, h + 12, h + 22, h + 24
    body(c, {1: STAND_H, 4: (-.01, -.020, .836, -34, 3, 0), in_: (-.02, -.070, .842, -34, 2, 0), 10: (-.03, -.120, .858, -36, -5, 0), fold: (-.035, -.165, .872, -38, -12, 0), h: (-.04, -.240, .882, -46, -22, 0), dug: (-.04, -.268, .878, -48, -21, 0), back: (-.035, -.175, .868, -40, -10, 0), h + 18: (-.02, -.105, .850, -36, 0, 0), h + 25: (X, -.030, .841, -34, 3, 0), e: STAND_H},
         {1: STAND_C, in_: (-44, 4, 0), 10: (-42, -6, 0), fold: (-42, -18, 0), h: (-50, -33, 0), dug: (-52, -32, 0), back: (-44, -17, 0), h + 18: (-46, -1, 0), h + 25: (-48, 3, 0), e: STAND_C})
    clavicles(c, {1: (-20, 16), fold: (-14, 12), h: (-16, 12), back: (-15, 13), e: (-20, 16)}, {1: (0, 0), fold: (4, 0), h: (5, 0), back: (4, 0), e: (0, 0)})
    under = lambda yaw, heel: (-.100, -.050, yaw, heel, 0)
    foot(c, '.R', {1: right_foot(), 2: right_foot(0, 6), 5: (-.110, .090, -38, 20, .018), in_: under(-40, 8), fold: under(-50, 9), h: under(-62, 13), dug: under(-63, 10), back: under(-54, 9), h + 17: under(-50, 18), h + 21: (-.115, .130, -42, 20, .020), home: right_foot(0, 2), e: right_foot()},
         {1: KNEE_R, in_: (-.62, -.85, .45), h: (-.80, -.90, .45), dug: (-.80, -.90, .45), back: (-.70, -.88, .45), home: KNEE_R, e: KNEE_R})
    foot(c, '.L', {1: left_foot(), 4: left_foot(0, 3), off: left_foot(0, 24)}, {1: KNEE_L, off: KNEE_L}); foot(c, '.L', {down: left_foot(0, 2), down + 3: left_foot(), e: left_foot()}, {down: KNEE_L, e: KNEE_L})
    to = lambda x, y, z, knee: ((x, y, z), (0, z, -y), knee)
    leg(c, '.L', {10: to(.11, -.66, -.74, 84), 12: to(.10, -.93, -.35, 56), fold: to(.10, -.99, .10, 48), h - 3: to(.08, -.94, .34, 62), h - 1: to(.06, -.94, .34, 118), h: to(.045, -.960, .285, 166), h + 2: to(.045, -.972, .232, 174), dug: to(.045, -.972, .228, 170), h + 7: to(.050, -.950, .310, 116), h + 10: to(.060, -.955, .270, 82),
                  h + 14: to(.080, -.990, .060, 72), h + 17: to(.100, -.870, -.480, 82), h + 20: to(.110, -.680, -.720, 104)}, off, down, {off: 8, fold: 35, h: 42, dug: 42, back: 35, down: 4})
    b = c.rig.data.bones['foot.L']; d = b.tail_local - b.head_local; d.z = 0; ax = Vector((0, 0, 1)).cross(d.normalized())      # the toes are pulled back, the ball lands
    for f, deg in ((off + 3, 10), (fold, 30), (dug, 34), (h + 10, 15), (down - 3, 0)): c.turn('toes.L', f, Matrix.Rotation(math.radians(-deg), 3, ax), STEP)
    r0, l0 = read_arm(c, '.R', 1), read_arm(c, '.L', 1); near = ((.28, -.45, -.85), (-.14, -.84, .52), None, (-.9, .1, .2)); chin = ((-.34, -.62, -.70), (.48, -.26, .84), None, (.7, .6, .2))
    arm(c, '.L', {1: l0, fold: near, back: near, down + 2: l0, e: l0}); arm(c, '.R', {1: r0, fold: chin, back: chin, down + 2: r0, e: r0}); look(c, {1: 0, in_: .4, fold: 1, back: 1, down + 2: 0, e: 0}); close(c, e); return c


# ---- the opponent. a reaction starts on the frame of contact. he stands the other way round, so his front stays open to the camera ----

def struck(rig, name, end, hips, chest, nod, lead=None, rear=None, knee=None, arms=None, move=0.):
    """arms {frame: {side: shape}}. an empty shape holds the guard until that frame. move: how far behind his place he is left standing"""
    there = lambda t: (t[0], t[1] + move, *t[2:])
    c = Clip(rig, name, mirror=True); scene.guard(c, 1); stance.feet(c, 1); body(c, {1: STAND_H, **hips, end: there(STAND_H)}, {1: STAND_C, **chest, end: STAND_C})
    clavicles(c, {1: (-20, 16), end: (-20, 16)}, {1: (0, 0), end: (0, 0)}); foot(c, '.L', {1: left_foot(), **(lead or {}), end: there(left_foot())}, {1: KNEE_L, **(knee or {}), end: KNEE_L})
    foot(c, '.R', {1: right_foot(), **(rear or {}), end: there(right_foot())}, {1: KNEE_R, end: KNEE_R}); arms = arms or {}
    for sd in ('.L', '.R'): r = read_arm(c, sd, 1); arm(c, sd, {1: r, **{f: k.get(sd, r) for f, k in arms.items()}, end: r})
    T = track({1: 4, **nod, end: 4}); c.gaze(range(1, end + 1), 0, {f: float(T(f)[0]) for f in range(1, end + 1)})
    if not move: scene.guard(c, end); stance.feet(c, end)
    return c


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


def struck_d(rig):
    """folded sideways over the shin and driven back two short steps, then he shuffles in again"""
    return struck(rig, 'Hit_by_D', 74, {3: (X - .03, .090, .832, -28, 4, 2), 8: (X - .07, .235, .800, -22, 8, 5), 15: (X - .08, .330, .792, -22, 9, 5), 30: (X - .07, .335, .806, -26, 7, 3), 46: (X - .03, .190, .834, -32, 4, 1), 62: (X, .030, .844, -34, 3, 0)},
                  {3: (-34, 12, 5), 8: (-22, 30, 12), 15: (-22, 34, 13), 30: (-32, 22, 8), 46: (-44, 8, 2), 62: (-48, 3, 0)}, {3: 8, 9: 26, 16: 30, 32: 20, 58: 6},
                  rear={3: (RX, RY + .05, RYAW, HEEL + 4, .020), 7: (RX, RY + .27, RYAW, HEEL - 8, 0), 15: (RX, RY + .30, RYAW, HEEL - 11, 0), 34: (RX, RY + .30, RYAW, HEEL - 4, 0), 50: (RX, RY + .30, RYAW, HEEL + 4, 0), 55: (RX, RY + .15, RYAW, HEEL + 2, .020), 61: right_foot()},
                  lead={5: left_foot(0, 2), 9: (LX, LY + .08, LYAW, 0, .018), 14: (LX, LY + .20, LYAW, 2, 0), 38: (LX, LY + .20, LYAW, 4, 0), 43: (LX, LY + .10, LYAW, 2, .020), 48: left_foot()})


def struck_f(rig):
    """doubled over the foot and pushed away on his heels. he stays where he comes to a stand"""
    far = .55; r = lambda y, heel=0, lift=0: (RX, RY + y, RYAW, HEEL + heel, lift); l = lambda y, heel=0, lift=0: (LX, LY + y, LYAW, heel, lift)
    return struck(rig, 'Hit_by_F', 60, {3: (X, .100, .832, -30, 5, 0), 8: (X, .290, .800, -24, 10, 0), 14: (X, .455, .792, -24, 11, 0), 22: (X, .580, .802, -27, 8, 0), 32: (X, .605, .822, -31, 5, 0), 46: (X, .565, .842, -34, 3, 0)},
                  {3: (-38, 16, 0), 8: (-26, 40, 0), 14: (-26, 44, 0), 22: (-32, 32, 0), 32: (-42, 14, 0), 46: (-47, 4, 0)}, {3: 10, 8: 32, 16: 36, 26: 22, 46: 6},
                  rear={3: r(.07, 2, .020), 7: r(.33, -9), 13: r(.34, -6), 17: r(.52, -4, .020), 21: r(.66, -11), 36: r(.66, -4), 41: r(.60, 0, .016), 46: r(far)}, lead={6: l(0, 3), 10: l(.14, 0, .016), 15: l(.30, 2), 20: l(.30, 5), 24: l(.46, 2, .018), 29: l(far)}, move=far)


SKILLS = {'A': (skill_a, struck_a, A), 'B': (skill_b, struck_b, B), 'C': (skill_c, struck_c, C), 'D': (skill_d, struck_d, D), 'E': (skill_e, struck_b, E), 'F': (skill_f, struck_f, F)}      # E knocks down. there is no fall for a person yet, only for the bag (bag.py, fly)
