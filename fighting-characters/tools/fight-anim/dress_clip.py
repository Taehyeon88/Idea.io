"""blender -b <clip.blend> -P dress_clip.py -- [loop] [hem] [sleeves] [kick] [floor] [stand]     finish a clip built on a full character model
bakes coat, hair and sash follow-through, turns the opponent back into a plain grey dummy, keeps the palette colours exact.
hem: for clips that point the toes. the trouser hem hangs from the shin instead of being dragged down by the foot
sleeves: for clips that turn the shoulders far. the empty sleeves stay on the coat, or the white piping drawn across both is torn
kick: for kicks. the far sleeve stays outside when the turning hips press the coat through it
floor: for clips that stand up so far that the hem dips into the floor. where it does not, leave this out: the coat folds more
stand: for clips in which she stands upright with her arms down. the end of the coat hangs out behind her as in the stance instead of rolling in
a clip that ends in the stance but starts elsewhere names the clip that follows in act['to'] alone
a clip between two others names them in act['from'] and act['to']: their finished files must lie in the same folder
run it again after editing body keys"""
import bpy, json, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path[:0] = [str(Path(__file__).resolve().parents[2] / '.claude/skills/character-3d-model/scripts'), str(Path(__file__).resolve().parent)]
import joints, stance, swing
sc = bpy.context.scene; rig = bpy.data.objects['Rig']; opp = bpy.data.objects['Opponent_Rig']; act = rig.animation_data.action
if 'win' in act: act['win'] = json.dumps({k: v for k, v in json.loads(act['win']).items() if k not in ('calm', 'turn')})      # finish_win.py has to run again after this
KEEP = ('Body', 'Eye.L', 'Eye.R', 'Face_Lines', 'Face_Lids', 'Hair_Cap', 'Hair_Locks')
for o in list(opp.children):
    if o.name.removeprefix('Opponent_') not in KEEP: bpy.data.objects.remove(o); continue
    for n in ('Covered', 'Outline'):
        if n in o.modifiers: o.modifiers.remove(o.modifiers[n])
joints.let_go(rig, stance.HEM if 'hem' in sys.argv else None)
import drape; drape.show('side')      # the parts fitted to the keypose
ms = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_viewport]
for o in ms: o.hide_viewport = True
def pose(f): sc.frame_set(f); bpy.context.view_layer.update(); return [rig.pose.bones[b].head.copy() for b in ('hips', 'head', 'hand.L', 'hand.R', 'foot.L', 'foot.R')]
back = max((a - b).length for a, b in zip(pose(sc.frame_start), pose(sc.frame_end))) < .002      # the body returns to its first pose: so must the cloth
speed, more = act.get('speed', 0.), {}      # speed: a run on the spot, set by its build script
def clip(name):
    with bpy.data.libraries.load(str(Path(bpy.data.filepath).parent / f'torami-rei-{name.lower()}-model.blend')) as (a, b): b.actions = [n for n in a.actions if n == 'Rei_' + name]
    x = b.actions[0]; return x, 1, int(x.frame_range[1]), x.get('speed', 0.)      # a dressed loop ends on its first pose again
if 'travel' in act:      # she speeds up or slows down. the cloth joins the clips before and after
    import numpy as np
    speed = [float(x) for x in np.gradient(np.array(act['travel'])) * sc.render.fps]
    more = dict(before=clip(act['from']), after=clip(act['to']), stride=act['stride'])
elif 'to' in act: more = dict(after=clip(act['to']))
hold = set(act.get('hold', ()))      # hitstop, set by build_combo.py and retime.py
pace = act.get('pace', 0.); breeze = [max(0., x) for x in pace] if hasattr(pace, '__len__') else max(0., pace)      # a walk. backwards the coat only hangs: pulled forward its hem folds against the legs, and in unity the black side shows through the lining
home = 24 if more and 'before' not in more else 12 if more else min(20, (sc.frame_end - sc.frame_start) // 4) if back else 0
keys = swing.bake(rig, act, sc.frame_start, sc.frame_end + ('loop' in sys.argv), 'loop' in sys.argv, home=home, speed=speed, tied='sleeves' in sys.argv, hold=hold, breeze=breeze, low=.20 if 'floor' in sys.argv else .13, stand='stand' in sys.argv, **more)
if 'kick' in sys.argv: swing.aside(rig, keys, bpy.data.objects['Coat_Side'], bpy.data.objects['Coat_Sleeves_Side'], hold)
if more:
    for x in (more[k][0] for k in ('before', 'after') if k in more): bpy.data.actions.remove(x)
for o in ms: o.hide_viewport = False
if sc.view_settings.exposure:      # the floor was lit for the dummy's darker exposure. a second run must not dim it again
    for l in bpy.data.lights: l.energy *= .72
sc.view_settings.exposure = 0; sc.frame_set(1); bpy.ops.wm.save_mainfile(compress=True); print('dressed', act.name, sc.frame_start, sc.frame_end)
