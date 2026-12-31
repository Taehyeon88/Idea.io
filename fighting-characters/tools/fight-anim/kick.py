"""the middle roundhouse of the rear leg, folded and whipped, after mid-whip in references/극진가라데-스타일.
thrown by the opponent in build_guard.py, and the first draft of Torami Rei's own"""
import stance
from limbs import arm, go, joint, leg, read_arm
from rigkit import Clip, euler
from mathutils import Vector

# frames at 60 fps, measured from the reference: arm up, foot leaves, most folded, contact, end of the push, folded again, foot down, stance
ARM, LIFT, FOLD, HIT, DUG, BACK, DOWN, END = 10, 12, 20, 24, 30, 38, 48, 57


def mid_kick(rig, name='Rei_Mid_Kick', mirror=False, height=0., aim=0., push=0.):
    """height: degrees the leg is aimed above level. aim: degrees it lands to her right, to reach around a guard.
    push: degrees the leg drives on after contact, against a guard that holds"""
    c = Clip(rig, name, mirror=mirror); X, Y, Z = stance.HIPS; stance.idle(c, 1); stance.feet(c, 1)
    # the pelvis goes over the front foot and turns the hip in, the trunk lies back against the leg
    for f, x, y, z, yaw, pitch, side in ((1, X, Y, Z, -34, 2, 0), (ARM, .00, -.055, .832, -42, 5, 0), (15, .035, -.150, .858, 0, 2, 4), (FOLD, .055, -.215, .888, 44, -1, 13), (HIT, .062, -.250, .900, 68, -3, 20),
                                         (DUG, .060, -.262, .896, 72, -3, 18), (BACK, .050, -.215, .884, 44, 0, 9), (DOWN - 3, .025, -.105, .854, -6, 3, 2), (DOWN + 2, .000, -.028, .836, -30, 4, 0), (END, X, Y, Z, -34, 2, 0)): c.hips(f, (x, y, z), yaw, pitch, side)
    T = stance.TURN
    for f, yaw, pitch, side in ((1, T, 0, 0), (ARM, T + 16, 5, 0), (15, T + 6, 0, 3), (FOLD, -26, -9, 9), (HIT, -34, -15, 13), (DUG, -32, -13, 11), (BACK, -20, -4, 5), (DOWN, T, 4, 0), (END, T, 0, 0)): c.torso(f, yaw, pitch, side)
    for f, k in ((1, 0), (ARM, 1), (HIT, 1), (DOWN, .3), (END, 0)): c.turn('clavicle.R', f, euler(8 * k)); c.turn('clavicle.L', f, euler(-20 + 14 * k, 0, 16 - 16 * k))
    # the front foot turns on its ball until the heel looks at the target
    (lx, ly), lyaw = stance.LEAD; (rx, ry), ryaw, heel = stance.REAR
    for f, yaw, h in ((1, lyaw, 0), (ARM, lyaw, 2), (15, 18, 10), (FOLD, 58, 12), (HIT, 84, 10), (DUG, 88, 8), (BACK, 60, 11), (DOWN - 2, 0, 8), (DOWN + 3, lyaw, 0), (END, lyaw, 0)): c.foot('.L', f, (lx, ly), yaw, h)
    for f, at in ((1, (.08, -1.1, .55)), (ARM, (.08, -1.1, .55)), (15, (.55, -1.1, .55)), (FOLD, (1.05, -.95, .55)), (HIT, (1.25, -.55, .55)), (DUG, (1.25, -.50, .55)), (BACK, (1.05, -.95, .55)), (DOWN - 2, (.35, -1.1, .55)), (DOWN + 3, (.08, -1.1, .55)), (END, (.08, -1.1, .55))): c.pole('leg.L', f, at)
    # the kicking leg: the knee first, the shin last, and the shin comes back before the thigh drops
    side = (-.50, -.45, .45); c.foot('.R', ARM - 2, (rx, ry), ryaw, 22); c.pole('leg.R', ARM - 2, side); c.foot('.R', LIFT, (rx, ry), ryaw, 44); c.pole('leg.R', LIFT, side)
    c.foot('.R', DOWN, (rx, ry), ryaw, 30); c.pole('leg.R', DOWN, side); c.foot('.R', DOWN + 5, (rx, ry), ryaw, heel + 2); c.pole('leg.R', END, side); c.foot('.R', END, (rx, ry), ryaw, heel)
    up, out, on = height / 57.3, aim / 57.3, push / 57.3
    leg(c, '.R', {16: ((-.42, -.52, -.74), (.35, -.75, .45), 76), 18: ((-.42, -.80, -.36), (.62, -.35, .62), 55), FOLD: ((-.36, -.92, -.06 + up * .6), (.80, -.10, .58), 47), 22: ((-.24 - out, -.96, .02 + up), (.86, -.05, .50), 82),
                  HIT: ((-.10 - out, -.99, .06 + up), (.90, 0, .42), 174), 27: ((-.07 - out + on * .7, -.99, .06 + up), (.90, 0, .42), 172), DUG: ((-.07 - out + on, -.99, .05 + up), (.88, 0, .46), 169), 34: ((-.12 - out, -.99, .04 + up), (.70, 0, .70), 146),
                  36: ((-.15, -.98, .02 + up), (.50, 0, .85), 122), BACK: ((-.18, -.97, -.04), (.35, -.1, .92), 98), 42: ((-.24, -.84, -.42), (.15, -.45, .85), 84), 45: ((-.24, -.42, -.86), (0, -.85, .40), 104)}, LIFT, DOWN, {LIFT: 10, 18: 45, HIT: 58, DUG: 58, BACK: 40, DOWN: 10})
    c.turn('toes.R', LIFT + 3, euler()); c.turn('toes.R', DOWN - 4, euler())
    # the arm on the kicking side covers the face, then is thrown down behind the hip. the other fist never leaves the jaw
    r0, l0 = read_arm(c, '.R', 1), read_arm(c, '.L', 1); chin = ((.30, -.42, -.86), (-.62, -.30, .72), None, (-.5, .8, .2))
    arm(c, '.R', {1: r0, ARM: ((-.05, -.90, -.10), (.35, -.62, .70), None, (.7, .5, .1)), 15: ((-.30, -.72, -.62), (.20, -.86, -.10), None, (.9, .1, .2)), FOLD: ((-.42, .15, -.90), (-.25, -.35, -.85), None, (.9, -.2, -.1)), HIT: ((-.40, .52, -.76), (-.38, .05, -.92), None, (.9, -.1, -.3)),
                  DUG: ((-.42, .50, -.76), (-.36, -.02, -.92), None, (.9, -.1, -.3)), BACK: ((-.40, .20, -.90), (-.10, -.72, -.45), None, (.9, .2, 0)), DOWN: r0, END: r0})
    arm(c, '.L', {1: l0, ARM: chin, HIT: chin, BACK: chin, DOWN + 2: l0, END: l0})
    look = {1: 0, ARM: .5, 15: 1, FOLD: 1, HIT: 1, DUG: 1, BACK: 1, DOWN - 3: .5, DOWN + 2: 0, END: 0}
    c.gaze(list(look), stance.YAW, {f: stance.BOW - 5 * k for f, k in look.items()}, {f: stance.NECK + 6 * k for f, k in look.items()}); return c
