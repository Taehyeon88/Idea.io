"""blender -b <dummy.blend> -P build_punch.py -- <out.blend>     stage + Torami Rei's reverse punch"""
import bpy, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene
from stance import idle, feet as idle_feet, BOW
from rigkit import Clip, euler
from mathutils import Vector

out = scene.target(); sc = bpy.context.scene; rig = bpy.data.objects['Rig']; opp = scene.opponent(rig)

# frames of the beats. slow ready, sudden burst, long stillness
START, COIL, GO, HIT, SINK, HOLD, BACK, END = 8, 34, 40, 47, 53, 88, 118, 128
IN, OUT, SOFT = ('CUBIC', 'EASE_IN'), ('CUBIC', 'EASE_OUT'), ('SINE', 'EASE_IN_OUT')


def rei():
    c = Clip(rig, 'Rei_Punch'); idle(c, 1); idle_feet(c, 1); idle(c, START, -.004); idle_feet(c, START)
    # coil: sink onto the back leg, rear fist to the hip, lead hand measures the distance
    c.hips(COIL, (-.03, .055, .800), -50, 2); c.torso(COIL, -14, 4); c.hips(GO - 2, (-.03, .065, .792), -53, 2, ease=IN); c.torso(GO, -16, 4, ease=IN)
    for f, e in ((COIL, None), (GO + 1, IN)):
        c.hand('.R', f, (-.265, .02, .965), (.02, -1, -.24), (.45, 0, .9), e); c.pole('arm.R', f, (-.42, .85, 1.02), e)
        c.turn('clavicle.R', f, euler(-8), e); c.turn('clavicle.L', f, euler(0), e)
    for f, e in ((COIL, None), (GO - 1, IN)): c.hand('.L', f, (.03, -.565, 1.135), (-.14, -1, .24), (-.75, 0, -.65), e); c.pole('arm.L', f, (.45, -.35, .60), e)
    # lead foot steps in and lands before the fist arrives; the rear foot drives
    idle_feet(c, COIL); c.foot('.L', GO - 2, (.12, -.46), -8, ease=SOFT); c.foot('.L', GO + 2, (.125, -.64), -8, lift=.035); c.foot('.L', HIT - 2, (.13, -.76), -8); c.foot('.L', HOLD, (.13, -.76), -8)
    c.pole('leg.L', GO - 2, (.08, -1.1, .55)); c.pole('leg.L', HIT - 2, (.16, -1.45, .55)); c.pole('leg.L', HOLD, (.16, -1.45, .55))
    c.foot('.R', GO - 2, (-.13, .29), -38, 16, ease=SOFT); c.foot('.R', HIT - 2, (-.14, .095), -20, 32); c.foot('.R', HOLD, (-.14, .095), -20, 32)
    c.pole('leg.R', GO - 2, (-.50, -.45, .45)); c.pole('leg.R', HIT, (-.42, -.75, .30)); c.pole('leg.R', HOLD, (-.42, -.75, .30))
    # impact: pelvis arrives first, then the trunk, then the fist. after contact it digs one inch deeper and stops
    for f, d in ((HIT - 2, 0), (SINK, .03), (HOLD, .035)): c.hips(f, (-.01, -.33 - d, .755 - d * .4), 12, 5, ease=OUT if d == 0 else SOFT)
    for f, d in ((HIT - 1, 0), (SINK, 2), (HOLD, 2)): c.torso(f, 22 + d, 6 + d)
    for f, y in ((HIT, 0), (SINK, .035), (HOLD, .04)):
        c.hand('.R', f, (-.07, -1.055 - y, 1.175), (.06, -1, .07), (.12, 0, -1)); c.pole('arm.R', f, (-.62, -.62, .85)); c.turn('clavicle.R', f, euler(16)); c.turn('clavicle.L', f, euler(8))
    for f in (HIT - 1, HOLD): c.hand('.L', f, (.215, -.31, .93), (-.10, -1, .05), (-.4, 0, .9)); c.pole('arm.L', f, (.45, .55, 1.0))
    # recovery: unhurried, the weight comes back before the hands
    c.foot('.L', HOLD + 5, (.13, -.76), -8); c.foot('.L', HOLD + 14, (.125, -.60), -8, lift=.03); c.foot('.L', HOLD + 22, (.12, -.46), -8)
    c.pole('leg.L', HOLD + 22, (.08, -1.1, .55)); c.foot('.R', HOLD + 18, (-.13, .29), -38, 16); c.pole('leg.R', HOLD + 18, (-.50, -.45, .45))
    c.hand('.R', HOLD + 13, (-.225, -.52, 1.13), (.06, -.85, .45), (.8, 0, -.5)); c.pole('arm.R', HOLD + 13, (-.55, .05, .60))
    c.hand('.L', HOLD + 14, (.13, -.42, 1.07), (-.08, -.8, .5), (-.9, 0, .3)); c.pole('arm.L', HOLD + 14, (.46, .0, .62))
    idle(c, BACK, -.004); idle_feet(c, BACK); idle(c, END); idle_feet(c, END)
    fr = [1, START, COIL, GO, GO + 2, GO + 4, HIT - 1, SINK, HOLD, HOLD + 10, HOLD + 20, BACK, END]; low = {1, START, BACK, END}
    c.gaze(fr, -6, {f: BOW if f in low else 10 for f in fr}); return c


def reaction():
    """opponent folds over the fist instead of flying away"""
    c = Clip(opp, 'Opponent_Hit_Body', mirror=True)
    guard = lambda f, dz=0: scene.guard(c, f, dz)
    guard(1); idle_feet(c, 1); guard(START, -.004); guard(HIT, 0); idle_feet(c, HIT)
    for f, k in ((HIT + 3, .55), (SINK + 5, 1), (HOLD - 6, .9)):
        c.hips(f, (-.01, -.03 + .15 * k, .845 - .055 * k), -34 + 6 * k, 2 + 12 * k); c.torso(f, -8 + 8 * k, 3 + 34 * k)
        c.hand('.R', f, (-.14 - .06 * k, -.20 - .03 * k, 1.32 - .38 * k), (.2 + .4 * k, -.7, .7 - .7 * k), (1, .3, -.2 * k)); c.hand('.L', f, (.15, -.36 + .06 * k, 1.36 - .20 * k), (-.15, -.6, .7), (-1, -.1, 0))
    c.foot('.R', HIT + 2, (-.13, .29), -38, 16); c.foot('.R', SINK + 3, (-.14, .38), -38, 10); c.foot('.R', HOLD + 4, (-.14, .38), -38, 10); c.foot('.R', HOLD + 20, (-.13, .29), -38, 16)
    guard(BACK, -.004); guard(END); idle_feet(c, END)
    fr = [1, HIT, HIT + 3, SINK + 5, HOLD - 6, HOLD + 10, BACK, END]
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
scene.finish(out, rig, opp, END, distance, (('준비', START), ('폭발', GO), ('타격', HIT), ('멈춤', SINK), ('복귀', HOLD), ('대기', BACK)))
