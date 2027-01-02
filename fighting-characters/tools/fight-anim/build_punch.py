"""blender -b <dummy.blend> -P build_punch.py -- <out.blend>     stage + Torami Rei's reverse punch"""
import bpy, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene
from stance import idle, hands, shoulders, feet as idle_feet, BOW, NECK, YAW, LEAD, REAR, HIPS, TURN
from rigkit import Clip, euler
from limbs import arm_at, go, guard_hand, joint, swing_arm
from mathutils import Vector

out = scene.target(); sc = bpy.context.scene; rig = bpy.data.objects['Rig']; opp = scene.opponent(rig)

# frames of the beats at 60 fps. an attack stays under one second, so the weight comes from contrast, not from length:
# a deep coil, a burst, one beat of stillness, one pull back
COIL, GO, HIT, SINK, HOLD, BACK, END = 10, 13, 19, 22, 27, 44, 50
back = lambda t: HOLD + round(t * (BACK - HOLD))      # a moment of the recovery, 0 = still extended, 1 = in guard
IN, OUT, SOFT = ('CUBIC', 'EASE_IN'), ('CUBIC', 'EASE_OUT'), ('SINE', 'EASE_IN_OUT')


def rei():
    c = Clip(rig, 'Rei_Punch'); idle(c, 1); idle_feet(c, 1)
    # coil: sink onto the back leg, rear fist to the hip, lead hand measures the distance
    c.hips(COIL, (-.03, .055, .800), -50, 2); c.torso(COIL, -14, 4); c.hips(GO - 2, (-.03, .065, .792), -53, 2, ease=IN); c.torso(GO, -16, 4, ease=IN)
    for f, e in ((COIL, None), (GO + 1, IN)):
        c.hand('.R', f, (-.265, .02, .965), (.02, -1, -.24), (.45, 0, .9), e); c.pole('arm.R', f, (-.42, .85, 1.02), e)
        c.turn('clavicle.R', f, euler(-8), e); c.turn('clavicle.L', f, euler(0), e)
    for f, e in ((COIL, None), (GO - 1, IN)): c.hand('.L', f, (.03, -.565, 1.135), (-.14, -1, .24), (-.75, 0, -.65), e); c.pole('arm.L', f, (.45, -.35, .60), e)
    # lead foot steps in and lands before the fist arrives; the rear foot drives
    idle_feet(c, COIL); c.foot('.L', GO - 2, *LEAD, ease=('SINE', 'EASE_IN')); c.foot('.L', GO + 2, (.125, -.64), -8, lift=.035); c.foot('.L', HIT - 2, (.13, -.76), -8); c.foot('.L', HOLD, (.13, -.76), -8)
    c.pole('leg.L', GO - 2, (.08, -1.1, .55)); c.pole('leg.L', HIT - 2, (.16, -1.45, .55)); c.pole('leg.L', HOLD, (.16, -1.45, .55))
    c.foot('.R', GO - 2, *REAR, ease=SOFT); c.foot('.R', HIT - 2, (-.14, .095), -20, 32); c.foot('.R', HOLD, (-.14, .095), -20, 32)
    c.pole('leg.R', GO - 2, (-.50, -.45, .45)); c.pole('leg.R', HIT, (-.42, -.75, .30)); c.pole('leg.R', HOLD, (-.42, -.75, .30))
    # impact: pelvis arrives first, then the trunk, then the fist. after contact it digs one inch deeper and stops
    for f, d in ((HIT - 2, 0), (SINK, .03), (HOLD, .035)): c.hips(f, (-.01, -.33 - d, .755 - d * .4), 12, 5, ease=OUT if d == 0 else SOFT)
    for f, d in ((HIT - 1, 0), (SINK, 2), (HOLD, 2)): c.torso(f, 22 + d, 6 + d)
    for f, y in ((HIT, 0), (SINK, .035), (HOLD, .04)):
        c.hand('.R', f, (-.07, -1.055 - y, 1.175), (.06, -1, .07), (.12, 0, -1)); c.pole('arm.R', f, (-.62, -.62, .85)); c.turn('clavicle.R', f, euler(16)); c.turn('clavicle.L', f, euler(8))
    for f in (HIT - 1, HOLD): c.hand('.L', f, (.215, -.31, .93), (-.10, -1, .05), (-.4, 0, .9)); c.pole('arm.L', f, (.45, .55, 1.0))
    # recovery: one unbroken pull. the rear foot takes the weight, the pelvis, the trunk and the hands follow, each arriving a little later.
    # hands and feet pass through their middle keys without stopping
    c.foot('.R', back(.08), (-.14, .095), -20, 32); c.foot('.R', back(.54), *REAR); c.pole('leg.R', back(.54), (-.50, -.45, .45))
    c.foot('.L', back(.25), (.13, -.76), -8); c.foot('.L', back(.5), (.125, -.59), -11, lift=.03); c.foot('.L', back(.77), *LEAD); c.pole('leg.L', back(.77), (.08, -1.1, .55))
    c.hips(back(.85), (HIPS[0], HIPS[1], HIPS[2] - .008), -34, 2); c.torso(back(.93), TURN, 0); shoulders(c, BACK)
    c.hand('.R', back(.42), (-.215, -.56, 1.125), (.07, -.85, .45), (.8, 0, -.5)); c.pole('arm.R', back(.42), (-.55, .0, .62))
    c.hand('.L', back(.42), (.135, -.40, 1.06), (-.12, -.75, .55), (-.9, 0, .3)); c.pole('arm.L', back(.42), (.42, -.15, .50))
    hands(c, BACK, -.006); idle_feet(c, BACK); idle(c, END); idle_feet(c, END)
    # both arms again by their elbows: the keys above give the poses, and in between the fist follows the forearm
    gr, gl = guard_hand(c, '.R'), guard_hand(c, '.L'); hip, hit, lead, belt = arm_at(c, '.R', COIL), arm_at(c, '.R', HIT), arm_at(c, '.L', COIL), arm_at(c, '.L', HOLD); go(1); wr, wl = ((g[0] - joint(c, 'upper_arm' + s)).normalized() for g, s in ((gr, '.R'), (gl, '.L')))
    mix = lambda a, b, k: tuple(Vector(a).lerp(Vector(b), k)); flat, tuck, rear = (.12, 0, -1), (-.60, 0, -.80), (.25, .95, -.10)
    swing_arm(c, '.R', gr, END, angle={4: 81, 7: 91, COIL: 102, GO: 100, GO + 1: 95, GO + 2: 84, GO + 3: 69, GO + 4: 61, HIT - 1: 90, HIT: 145, HIT + 1: 162, SINK: 170, HOLD: 170, back(.1): 158, back(.25): 120, back(.4): 94, back(.55): 86, back(.8): 83},
              way={4: mix(wr, hip[1], .25), 7: mix(wr, hip[1], .75), COIL: hip[1], GO: hip[1], GO + 2: mix(hip[1], hit[1], .06), GO + 3: mix(hip[1], hit[1], .16), GO + 4: mix(hip[1], hit[1], .40), HIT - 1: mix(hip[1], hit[1], .80), HIT: hit[1], HOLD: hit[1], back(.25): mix(hit[1], wr, .18), back(.55): mix(hit[1], wr, .68), back(.85): mix(hit[1], wr, .97)},
              side={4: mix(gr[3], hip[2], .2), COIL: hip[2], GO: hip[2], GO + 3: mix(hip[2], tuck, .55), HIT - 1: tuck, back(.3): tuck, back(.7): mix(tuck, gr[3], .85)}, wrist={4: .6, COIL: 0, back(.5): 0, BACK: 1}, palm={4: mix(gr[2], hip[3], .2), COIL: hip[3], GO: hip[3], GO + 3: (.95, 0, .10), HIT: flat, HOLD: flat, back(.3): (.75, 0, -.65), back(.55): (1, .05, 0)}, lift={HIT - 3: 0, HIT: 8, HOLD: 8, back(.35): 0})
    swing_arm(c, '.L', gl, END, angle={4: 67, 7: 100, COIL: 128, GO: 124, GO + 2: 96, GO + 4: 78, HIT - 1: 80, HIT + 1: 84, HOLD: 84, back(.2): 78, back(.5): 66, back(.8): 56, BACK: 52.8},
              way={4: mix(wl, lead[1], .35), 7: mix(wl, lead[1], .8), COIL: lead[1], GO: lead[1], GO + 3: mix(lead[1], belt[1], .60), GO + 4: mix(lead[1], belt[1], .92), HIT: belt[1], HOLD: belt[1], back(.25): mix(belt[1], wl, .25), back(.6): mix(belt[1], wl, .8), back(.9): mix(belt[1], wl, 1)},
              side={COIL: lead[2], GO: lead[2], GO + 2: mix(lead[2], rear, .45), GO + 4: rear, HOLD: rear, back(.5): mix(rear, gl[3], .6), back(.9): gl[3]}, wrist={4: .7, COIL: .1, GO + 2: 0, back(.35): 0, BACK: 1}, palm={COIL: lead[3], GO: lead[3], GO + 3: (-1, 0, .2), HIT: (-.45, 0, .9), HOLD: (-.45, 0, .9), back(.45): (-1, 0, .15)})
    fr = [1, COIL, GO, GO + 2, GO + 4, HIT - 1, SINK, HOLD, back(.2), back(.4), back(.6), BACK, END]; low = {1, BACK, END}
    c.gaze(fr, YAW, {f: BOW if f in low else 10 for f in fr}, {f: NECK for f in low}); return c


def reaction():
    """opponent folds over the fist instead of flying away"""
    c = Clip(opp, 'Opponent_Hit_Body', mirror=True)
    guard = lambda f, dz=0: scene.guard(c, f, dz)
    guard(1); idle_feet(c, 1); guard(HIT, 0); idle_feet(c, HIT)
    for f, k in ((HIT + 2, .55), (HIT + 6, 1), (back(.12), .9)):
        c.hips(f, (-.01, -.03 + .15 * k, .845 - .055 * k), -34 + 6 * k, 2 + 12 * k); c.torso(f, -8 + 8 * k, 3 + 34 * k)
        c.hand('.R', f, (-.14 - .06 * k, -.20 - .03 * k, 1.32 - .38 * k), (.2 + .4 * k, -.7, .7 - .7 * k), (1, .3, -.2 * k)); c.hand('.L', f, (.15, -.36 + .06 * k, 1.36 - .20 * k), (-.15, -.6, .7), (-1, -.1, 0))
    c.foot('.R', HIT + 1, (-.13, .29), -38, 16); c.foot('.R', SINK + 3, (-.14, .38), -38, 10); c.foot('.R', back(.23), (-.14, .38), -38, 10); c.foot('.R', back(.7), (-.13, .29), -38, 16)
    guard(BACK, -.004); guard(END); idle_feet(c, END)
    fr = [1, HIT, HIT + 2, HIT + 6, back(.12), back(.54), BACK, END]
    c.gaze(fr, 0, dict(zip(fr, (4, 4, 20, 30, 26, 14, 4, 4)))); return c


rei(); reaction()
# distance: at contact the knuckles are 2 cm into the trunk
sc.frame_set(HIT); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
tip = max((rig.pose.bones[f + '_2.R'].head for f in ('index', 'middle')), key=lambda v: -v.y).copy(); tip.y -= .012
b = bpy.data.objects['Opponent_Body'].evaluated_get(dg); inv = b.matrix_world.inverted()
hit, loc, *_ = b.ray_cast(inv @ Vector((tip.x, 3, tip.z)), inv.to_3x3() @ Vector((0, -1, 0)))
assert hit, 'fist misses the opponent'
distance = tip.y - (b.matrix_world @ loc).y + .02
print('fist tip', [round(x, 3) for x in tip], 'opponent y', round(distance, 3))
scene.finish(out, rig, opp, END, distance, (('준비', 1), ('폭발', GO), ('타격', HIT), ('멈춤', SINK), ('복귀', HOLD), ('대기', BACK)))
