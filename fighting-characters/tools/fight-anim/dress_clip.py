"""blender -b <clip.blend> -P dress_clip.py -- [loop]     finish a clip built on a full character model
bakes coat, hair and sash follow-through, turns the opponent back into a plain grey dummy, keeps the palette colours exact.
run it again after editing body keys"""
import bpy, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[2] / '.claude/skills/character-3d-model/scripts'))
import swing
sc = bpy.context.scene; rig = bpy.data.objects['Rig']; opp = bpy.data.objects['Opponent_Rig']; act = rig.animation_data.action
KEEP = ('Body', 'Eye.L', 'Eye.R', 'Face_Lines', 'Face_Lids', 'Hair_Cap', 'Hair_Locks')
for o in list(opp.children):
    if o.name.removeprefix('Opponent_') not in KEEP: bpy.data.objects.remove(o); continue
    for n in ('Covered', 'Outline'):
        if n in o.modifiers: o.modifiers.remove(o.modifiers[n])
import drape; drape.show('side')      # the parts fitted to the keypose
ms = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_viewport]
for o in ms: o.hide_viewport = True
def pose(f): sc.frame_set(f); bpy.context.view_layer.update(); return [rig.pose.bones[b].head.copy() for b in ('hips', 'head', 'hand.L', 'hand.R', 'foot.L', 'foot.R')]
back = max((a - b).length for a, b in zip(pose(sc.frame_start), pose(sc.frame_end))) < .002      # the body returns to its first pose: so must the cloth
swing.bake(rig, act, sc.frame_start, sc.frame_end + ('loop' in sys.argv), 'loop' in sys.argv, home=min(20, (sc.frame_end - sc.frame_start) // 4) if back else 0, speed=act.get('speed', 0.))      # speed: a run on the spot, set by its build script
for o in ms: o.hide_viewport = False
for l in bpy.data.lights: l.energy *= .72      # the floor was lit for the dummy's darker exposure
sc.view_settings.exposure = 0; sc.frame_set(1); bpy.ops.wm.save_mainfile(compress=True); print('dressed', act.name, sc.frame_start, sc.frame_end)
