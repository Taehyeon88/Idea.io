"""blender -b <dummy.blend> -P build_guard.py -- <out.blend>     Torami Rei's standing guard against a middle kick
after guard-mid in references/극진가라데-스타일: both arms are glued to the trunk and the whole body takes the kick as one lump.
it shuts in one snap: arms, shoulders, trunk, pelvis and head start on the same frame and stop on the same frame, already in the finished shape.
unlike the reference the face goes down only a little while the neck goes down a lot"""
import bpy, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import scene, stance, kick
from limbs import arm, go, joint, read_arm
from rigkit import Clip, euler
from mathutils import Vector
from mathutils.bvhtree import BVHTree

out = scene.target(); sc = bpy.context.scene; rig = bpy.data.objects['Rig']; opp = scene.opponent(rig)

# frames of the beats at 60 fps: snap, shut, kick lands, deepest, leg is gone, guard again, opens, stance
HIT = 30; SNAP, SHUT, DEEP, GONE, CALM, OPEN, DONE, END = HIT - 9, HIT - 1, HIT + 4, HIT + 9, HIT + 19, HIT + 24, HIT + 37, HIT + 44
X, Y0, Z0 = stance.HIPS; SINK, CURL = .066, 23
# the arms seen from the chest: elbows before the ribs, fists together under the nose, the trunk folded down between them
LEAD_ARM = ((.13, -.80, -.58), (-.26, .16, .95), (-.20, .22, .95), (-.70, .70, .10))
REAR_ARM = ((-.22, -.81, -.55), (.48, .20, .86), (.26, .24, .93), (.72, .68, .10))


def hips(f, k=1., x=0., y=0., z=0., curl=0.): c.hips(f, (X + x, Y0 + y, Z0 - SINK * k + z), -34, 2 + 7 * k + curl)
def trunk(f, k=1., curl=0.): c.torso(f, stance.TURN, CURL * k + curl)
# the rear shoulder hardly comes forward: further, and the coat on it stands up in corners
def shoulders(f, k=1.): c.turn('clavicle.L', f, euler(-20 - 6 * k, 0, 16 - 24 * k)); c.turn('clavicle.R', f, euler(4 * k, 0, 9 * k))
def snap(f):
    """everything that starts on this frame starts at full speed and brakes into the next key"""
    for fc in c.curves():
        if any(f'"{b}"' in fc.data_path for b in ('hips', 'spine', 'chest', 'upper_chest', 'clavicle.L', 'clavicle.R', 'eye.L', 'eye.R')):
            for k in fc.keyframe_points:
                if abs(k.co.x - f) < .01: k.interpolation, k.easing = 'CUBIC', 'EASE_OUT'


c = Clip(rig, 'Rei_Guard'); stance.idle(c, 1); stance.feet(c, 1)
# one snap into the finished shape
hips(SNAP, 0); trunk(SNAP, 0); shoulders(SNAP, 0); hips(SHUT); trunk(SHUT); shoulders(SHUT)
# the kick does not change the arms any more, it only presses the whole lump down and back, the trunk 3 degrees with it
hips(HIT); trunk(HIT); hips(DEEP, x=-.012, y=.028, z=-.026, curl=1); trunk(DEEP, curl=2); hips(GONE, x=-.012, y=.029, z=-.028, curl=1); trunk(GONE, curl=2)
hips(CALM, y=-.008); trunk(CALM); hips(OPEN); trunk(OPEN); shoulders(OPEN)
# and she lets go in one move too
hips(DONE, 0); trunk(DONE, 0); shoulders(DONE, 0); stance.idle(c, END)
(rx, ry), ryaw, heel = stance.REAR
for f, h in ((SNAP, heel), (SHUT, 9), (HIT, 9), (DEEP, 1), (GONE, 1), (CALM, 8), (OPEN, 9), (DONE, heel), (END, heel)): c.foot('.R', f, (rx, ry), ryaw, h)
stance.feet(c, END); snap(SNAP); snap(HIT)      # before the arms: they are hung on the moving chest
for sd, shape in (('.L', LEAD_ARM), ('.R', REAR_ARM)): at = read_arm(c, sd, 1); arm(c, sd, {SNAP: at, SHUT: shape, OPEN: shape, DONE: at, END: at}, fast=3)
# the neck goes down with the body, the face only 9 degrees further than in the stance: Rei's eyes are drawn on it, they cannot roll up at him on their own
look = {1: 0, SHUT: 1, HIT: 1, DEEP: 1.12, GONE: 1.12, CALM: 1, OPEN: 1, DONE: 0, END: 0, **{f: 1 - (1 - (f - SNAP) / (SHUT - SNAP)) ** 3 for f in range(SNAP, SHUT)}}
for f in (SNAP, SHUT, HIT, OPEN, DONE):
    for e in ('eye.L', 'eye.R'): c.turn(e, f, euler(0, -9 * look[f]))
snap(SNAP)
c.gaze(list(look), stance.YAW, {f: stance.BOW + 9 * k for f, k in look.items()}, {f: stance.NECK + 37 * k for f, k in look.items()})

# the opponent's kick, moved to its place in time. same lead foot as hers, so the leg comes in on her lead arm like in the reference
o = kick.mid_kick(opp, 'Opponent_Mid_Kick', height=5, aim=9, push=1); at = HIT - kick.HIT
for fc in o.curves():
    for k in fc.keyframe_points:
        for p in (k.co, k.handle_left, k.handle_right): p.x += at
    fc.update()


# distance: the ankle is as deep as her elbow, then he stands aside until the shin just presses into the arm
def skin(name, bones=None):
    ob = bpy.data.objects[name]; cut = [m for m in ob.modifiers if m.type in ('MASK', 'SOLIDIFY') and m.show_viewport]      # the character model hides the skin under her clothes
    for m in cut: m.show_viewport = False
    bpy.context.view_layer.update(); e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); M = np.array(e.matrix_world); v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    ids = {g.index for g in ob.vertex_groups if g.name in bones} if bones else None; keep = [i for i, x in enumerate(me.vertices) if ids is None or any(g.group in ids and g.weight > .5 for g in x.groups)]
    faces = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear()
    for m in cut: m.show_viewport = True
    return v, keep, faces


go(HIT); elbow = joint(c, 'forearm.L'); ankle = opp.matrix_world @ opp.pose.bones['foot.R'].head; opp.location.y = elbow.y + .03 - ankle.y; go(HIT)
v, _, faces = skin('Body'); her = BVHTree.FromPolygons([Vector(p) for p in v], faces); w, keep, _ = skin('Opponent_Body', ('shin.R', 'foot.R'))
gaps = [d for i in keep for d in [her.ray_cast(Vector((w[i][0] + 1, w[i][1], w[i][2])), Vector((-1, 0, 0)))[3]] if d]; opp.location.x -= min(gaps) - 1 + .012; go(HIT)
print('elbow', [round(x, 3) for x in elbow], 'ankle', [round(x, 3) for x in opp.matrix_world @ opp.pose.bones['foot.R'].head], 'opponent', [round(x, 3) for x in opp.location])
scene.finish(out, rig, opp, END, opp.location.y, (('막기', SNAP), ('받기', HIT), ('버티기', CALM), ('풀기', OPEN)))
