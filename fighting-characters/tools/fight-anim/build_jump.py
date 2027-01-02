"""blender -b <dummy.blend> -P build_jump.py -- <out.blend>     Torami Rei's jump on the spot: heave, thud
the clock of Street Fighter 6: 4 frames on the floor, 38 in the air, 3 to land. she is free again on frame FREE, what follows is only to be seen and may be cut at any time.
so short a take-off has no room for a wind-up. she is in the crouch at once, and the weight shows in how she falls and sinks.
the guard of her stance is never dropped, the fists are only pressed down by the landing"""
import bpy, math, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene, stance, timing
from rigkit import Clip
from mathutils import Vector, Quaternion

out = scene.target(); sc = bpy.context.scene; rig = bpy.data.objects['Rig']; opp = scene.opponent(rig); B, P = rig.data.bones, rig.pose.bones

# frames of the beats at 60 fps: crouch, off the floor, highest point, thud, free, stopped, start to rise, stance
J = timing.JUMP; GO = 1 + J['off']; LAND = GO + J['air']; FREE = LAND + J['land'] + 1; SIT, TOP, STOP, RISE, END = 3, GO + 21, LAND + 4, LAND + 7, LAND + 23
Z0 = stance.HIPS[2]
# pelvis height, and how it travels to the next one. at the top her feet are as high as the opponent's chest.
# so long in the air she only stays heavy if she jumps high, or she floats like a balloon. she falls in fewer frames than she rises
Z = {1: (Z0, 'SINE', 'EASE_OUT'), SIT: (.700, 'LINEAR', 'AUTO'), GO: (.920, 'QUAD', 'EASE_OUT'), TOP: (2.020, 'QUAD', 'EASE_IN'),
     LAND: (.830, 'QUAD', 'EASE_OUT'), STOP: (.625, 'LINEAR', 'AUTO'), RISE: (.621, 'SINE', 'EASE_IN_OUT'), END: (Z0, 'SINE', 'EASE_IN_OUT')}
SPRING, DAMP, FOLLOW, PRESS = .26, .85, .25, .07       # the landing presses the fists down: how softly, how fast it calms, how much of the lean they share, metres at most

c = Clip(rig, 'Rei_Jump'); X = stance.HIPS[0]
# hips go back and fold, then lead the way up: forward and open before the knees are straight, the ankles last
for f, y, pitch in ((1, 0, 2), (SIT, .060, 20), (GO, -.020, 4), (GO + 3, -.030, 0), (TOP, -.030, 8), (LAND, -.015, 5), (STOP, .010, 10), (RISE, .012, 11), (END, 0, 2)): c.hips(f, (X, y, Z0), -34, pitch)
def tall(f):
    a = max(k for k in Z if k <= f); z, kind, side = Z[a]
    if f == a: return z
    b = min(k for k in Z if k > f); x = (f - a) / (b - a); wave = lambda x: 1 - math.cos(x * math.pi / 2); e = {'SINE': wave, 'QUAD': lambda x: x * x, 'LINEAR': lambda x: x}[kind]
    return z + (Z[b][0] - z) * (e(x) if side in ('EASE_IN', 'AUTO') else 1 - e(1 - x) if side == 'EASE_OUT' else (1 - math.cos(x * math.pi)) / 2)
def pelvis(f): sc.frame_set(f); bpy.context.view_layer.update(); return P['hips'].head.copy()
path = {f: pelvis(f) for f in range(1, END + 1)}; tilt = B['hips'].matrix_local.to_3x3().inverted()
for f, v in path.items(): c._key('hips', f, tilt @ (Vector((v.x, v.y, tall(f))) - B['hips'].head_local), None, ('LINEAR', 'AUTO'))      # the bone is tilted: every frame gets its own place, so height never leaks into depth
for f, pitch in ((1, 0), (SIT, 13), (GO, 2), (GO + 3, -7), (TOP, 7), (LAND - 5, 2), (LAND - 1, 3), (STOP + 1, 15), (RISE + 1, 14), (END - 4, 0), (END, 0)): c.torso(f, stance.TURN, pitch)
for f, lift in ((1, 0), (SIT, -4), (GO + 1, 6), (LAND, 3), (STOP + 1, -8), (RISE, -7), (END, 0)): stance.shoulders(c, f, lift)


def air(sd, f, y, down, heel, yaw):
    """a foot in the air: y on the stage, down is the way from the pelvis to the ball of the foot"""
    sc.frame_set(f); bpy.context.view_layer.update(); x = stance.LEAD[0][0] if sd == '.L' else stance.REAR[0][0]
    c.foot(sd, f, (x, y), yaw, heel, max(0, P['hips'].head.z - down - B['foot' + sd].tail_local.z))


(lx, ly), lyaw = stance.LEAD; (rx, ry), ryaw, rheel = stance.REAR; FLAT = ('LINEAR', 'AUTO')
c.foot('.L', 1, (lx, ly), lyaw); c.foot('.L', SIT, (lx, ly), lyaw, 4, ease=FLAT); c.foot('.L', GO - 1, (lx, ly), lyaw, 26, .004); c.foot('.L', GO, (lx, ly), lyaw, 56, .014)
c.foot('.R', 1, (rx, ry), ryaw, rheel); c.foot('.R', SIT, (rx, ry), ryaw, 28); c.foot('.R', GO - 1, (rx, ry), ryaw, 50, .010); c.foot('.R', GO, (rx, ry), ryaw, 68, .030)
# in the air the legs never rest: they trail, fold up under her until the top and then reach down for the floor
air('.L', GO + 2, -.375, .868, 64, lyaw); air('.R', GO + 2, .288, .862, 76, ryaw); air('.L', GO + 5, -.34, .850, 60, lyaw); air('.R', GO + 5, .30, .835, 74, ryaw)
air('.L', TOP - 6, -.27, .665, 34, lyaw); air('.R', TOP - 4, .24, .640, 62, ryaw); air('.L', TOP + 3, -.27, .650, 30, lyaw); air('.R', TOP + 4, .24, .635, 60, ryaw)
air('.L', LAND - 5, -.35, .775, 12, lyaw); air('.R', LAND - 5, .28, .765, 50, ryaw); air('.L', LAND - 2, -.39, .800, 4, lyaw); air('.R', LAND - 2, .28, .795, 46, ryaw)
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
look = {1: 15, SIT: 9, GO: 11, TOP: 24, LAND: 17, STOP + 1: 13, RISE: 13, END: 15}; c.gaze(list(look), stance.YAW, look, {f: stance.NECK for f in look})

o = Clip(opp, 'Opponent_Guard', mirror=True)
for f in (1, END): scene.guard(o, f); stance.feet(o, f)
o.gaze([1, END], 0, 6)
scene.finish(out, rig, opp, END, stance.RANGE, (('앉기', 1), ('뜨기', GO), ('떨어지기', TOP), ('착지', LAND), ('조작 가능', FREE), ('일어나기', RISE)))
timing.note(out, ['-' if f == 1 else 'S' if f <= GO else 'A' if f <= LAND else 'R' if f < FREE else 'F' for f in range(1, END + 1)])
