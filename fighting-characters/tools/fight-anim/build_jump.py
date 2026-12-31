"""blender -b <dummy.blend> -P build_jump.py -- <out.blend>     Torami Rei's jump on the spot: heave, thud
a heavy body: she sits back into her hips, strains for a moment, bursts up just high enough and drops like a weight.
the guard of her stance is never dropped, the fists are only pressed down by the landing"""
import bpy, math, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene, stance
from rigkit import Clip
from mathutils import Vector, Quaternion

out = scene.target(); sc = bpy.context.scene; rig = bpy.data.objects['Rig']; opp = scene.opponent(rig); B, P = rig.data.bones, rig.pose.bones

# frames of the beats at 60 fps: sit back, strain, burst, off the floor, highest point, thud, stopped, start to rise, stance
SIT, HOLD, FIRE, GO, TOP, LAND, STOP, RISE, END = 10, 14, 17, 21, 34, 44, 48, 52, 70
Z0 = stance.HIPS[2]
# pelvis height, and how it travels to the next one. at the top her feet are as high as the opponent's pelvis (.85).
# so high a jump only stays heavy if it is quick: under .4 seconds in the air, or she floats like a balloon
Z = {1: (Z0, 'SINE', 'EASE_IN_OUT'), SIT: (.622, 'SINE', 'EASE_OUT'), HOLD: (.602, 'QUAD', 'EASE_IN'), GO: (.965, 'QUAD', 'EASE_OUT'), TOP: (1.650, 'QUAD', 'EASE_IN'),
     LAND: (.830, 'QUAD', 'EASE_OUT'), STOP: (.625, 'LINEAR', 'AUTO'), RISE: (.621, 'SINE', 'EASE_IN_OUT'), END: (Z0, 'SINE', 'EASE_IN_OUT')}
SPRING, DAMP, FOLLOW, PRESS = .26, .85, .25, .07       # the landing presses the fists down: how softly, how fast it calms, how much of the lean they share, metres at most

c = Clip(rig, 'Rei_Jump'); X = stance.HIPS[0]
# hips go back and fold, then lead the way up: forward and open before the knees are straight, the ankles last
for f, y, pitch in ((1, 0, 2), (SIT, .070, 22), (HOLD, .080, 25), (FIRE + 1, .010, 13), (GO, -.030, 1), (TOP, -.030, 5), (LAND, -.015, 5), (STOP, .010, 10), (RISE, .012, 11), (END, 0, 2)): c.hips(f, (X, y, Z0), -34, pitch)
def tall(f):
    a = max(k for k in Z if k <= f); z, kind, side = Z[a]
    if f == a: return z
    b = min(k for k in Z if k > f); x = (f - a) / (b - a); wave = lambda x: 1 - math.cos(x * math.pi / 2); e = {'SINE': wave, 'QUAD': lambda x: x * x, 'LINEAR': lambda x: x}[kind]
    return z + (Z[b][0] - z) * (e(x) if side in ('EASE_IN', 'AUTO') else 1 - e(1 - x) if side == 'EASE_OUT' else (1 - math.cos(x * math.pi)) / 2)
def pelvis(f): sc.frame_set(f); bpy.context.view_layer.update(); return P['hips'].head.copy()
path = {f: pelvis(f) for f in range(1, END + 1)}; tilt = B['hips'].matrix_local.to_3x3().inverted()
for f, v in path.items(): c._key('hips', f, tilt @ (Vector((v.x, v.y, tall(f))) - B['hips'].head_local), None, ('LINEAR', 'AUTO'))      # the bone is tilted: every frame gets its own place, so height never leaks into depth
for f, pitch in ((1, 0), (SIT + 1, 14), (HOLD, 16), (FIRE + 2, 6), (GO + 1, -7), (TOP, 0), (LAND - 1, 3), (STOP + 1, 15), (RISE + 1, 14), (END - 4, 0), (END, 0)): c.torso(f, stance.TURN, pitch)
for f, lift in ((1, 0), (HOLD, -5), (GO, 6), (LAND, 3), (STOP + 1, -8), (RISE, -7), (END, 0)): stance.shoulders(c, f, lift)


def air(sd, f, y, down, heel, yaw):
    """a foot in the air: y on the stage, down is the way from the pelvis to the ball of the foot"""
    sc.frame_set(f); bpy.context.view_layer.update(); x = stance.LEAD[0][0] if sd == '.L' else stance.REAR[0][0]
    c.foot(sd, f, (x, y), yaw, heel, max(0, P['hips'].head.z - down - B['foot' + sd].tail_local.z))


(lx, ly), lyaw = stance.LEAD; (rx, ry), ryaw, rheel = stance.REAR; FLAT = ('LINEAR', 'AUTO')
# the soles press the floor while she strains, the heels come up last
c.foot('.L', 1, (lx, ly), lyaw); c.foot('.L', FIRE, (lx, ly), lyaw, ease=FLAT); c.foot('.L', GO - 2, (lx, ly), lyaw, 22); c.foot('.L', GO - 1, (lx, ly), lyaw, 40, .008); c.foot('.L', GO, (lx, ly), lyaw, 58, .014)
c.foot('.R', 1, (rx, ry), ryaw, rheel); c.foot('.R', SIT, (rx, ry), ryaw, 24); c.foot('.R', FIRE, (rx, ry), ryaw, 26); c.foot('.R', GO - 2, (rx, ry), ryaw, 46); c.foot('.R', GO - 1, (rx, ry), ryaw, 58, .014); c.foot('.R', GO, (rx, ry), ryaw, 70, .030)
# in the air the legs never rest: they trail, give a little at the top and at once reach down
air('.L', GO + 2, -.375, .868, 64, lyaw); air('.R', GO + 2, .288, .862, 76, ryaw); air('.L', GO + 4, -.33, .870, 62, lyaw); air('.R', GO + 4, .29, .855, 74, ryaw); air('.L', TOP - 1, -.30, .735, 28, lyaw); air('.R', TOP, .26, .715, 58, ryaw)
air('.L', LAND - 4, -.36, .775, 12, lyaw); air('.R', LAND - 4, .28, .765, 50, ryaw); air('.L', LAND - 2, -.39, .800, 4, lyaw); air('.R', LAND - 2, .28, .795, 46, ryaw)
c.foot('.L', LAND, (lx, ly), lyaw, -4, .008, FLAT); c.foot('.L', LAND + 1, (lx, ly), lyaw); c.foot('.L', END, (lx, ly), lyaw)
c.foot('.R', LAND, (rx, ry), ryaw, 40, .004); c.foot('.R', LAND + 2, (rx, ry), ryaw, 30, .007); c.foot('.R', STOP, (rx, ry), ryaw, 24); c.foot('.R', RISE, (rx, ry), ryaw, 24); c.foot('.R', END, (rx, ry), ryaw, rheel)
for f, (z, *_) in Z.items(): c.pole('leg.L', f, (.08, -1.1, .55 + z - Z0)); c.pole('leg.R', f, (-.50, -.45 - (.25 if z < .7 or f == TOP else 0), .45 + z - Z0))


# fists: the stance as it is, hung on the chest
def chest(f): sc.frame_set(f); bpy.context.view_layer.update(); b = P['upper_chest']; return b.head.copy(), (b.matrix.to_3x3() @ b.bone.matrix_local.to_3x3().inverted()).to_quaternion()
track = {f: chest(f) for f in range(1, END + 1)}; at0, q0 = track[1]; stance.hands(c, 1); sc.frame_set(1); bpy.context.view_layer.update()
grip = {n: P[n].matrix.copy() for n in ('ik_hand.L', 'ik_hand.R', 'pole_arm.L', 'pole_arm.R')}; give = speed = 0.; hang = {f: 0. for f in track}
for f in range(LAND, END): speed += -SPRING * give - DAMP * speed - (track[f + 1][0].z - 2 * track[f][0].z + track[f - 1][0].z); give += speed; hang[f] = -PRESS * math.tanh(max(0, -give) / PRESS) * min(1, (END - f) / 8); hang[f] = max(hang[f], hang[f - 1] - .022)      # pressed down over a few frames, never in one
print('fists pressed down on landing, cm', round(min(hang.values()) * 100, 1), 'at', min(hang, key=hang.get))
for f, (at, q) in track.items():
    r = Quaternion().slerp(q @ q0.inverted(), FOLLOW).to_matrix()
    for n, M in grip.items():
        p = at + r @ (M.translation - at0) + Vector((0, 0, hang[f] * (1 if n.startswith('ik') else .4)))
        if n.startswith('ik'): c.place(n, f, r @ M.to_3x3(), p)
        else: c.pole(n[5:], f, p)
look = {1: 15, SIT: 8, HOLD: 7, FIRE + 1: 9, GO: 12, TOP: 19, LAND: 17, STOP + 1: 13, RISE: 13, END: 15}; c.gaze(list(look), stance.YAW, look, {f: stance.NECK for f in look})

o = Clip(opp, 'Opponent_Guard', mirror=True)
for f in (1, END): scene.guard(o, f); stance.feet(o, f)
o.gaze([1, END], 0, 6)
scene.finish(out, rig, opp, END, stance.RANGE, (('앉기', 1), ('버티기', SIT), ('박차기', HOLD), ('뜨기', GO), ('떨어지기', TOP), ('착지', LAND), ('일어나기', RISE)))
