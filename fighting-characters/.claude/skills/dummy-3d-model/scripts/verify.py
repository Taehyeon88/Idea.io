"""Blender: `-- blend` checks the open .blend (weights, rig, IK). `-- file.glb|fbx` re-imports an export"""
import bpy, sys, os
from mathutils import Vector
import rlib
arg = sys.argv[-1]; bad = []; up = bpy.context.view_layer.update


def ok(c, m):
    print(('  ok    ' if c else '  FAIL  ') + m)
    if not c: bad.append(m)


if arg == 'blend':
    sc = bpy.context.scene; arm = bpy.data.objects['Rig']; P = arm.pose.bones; B = arm.data.bones; LR = ('.L', '.R')
    def act(n): a = bpy.data.actions[n]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]; sc.frame_set(1); up()
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.modifiers]:
        w = [(len(v.groups), sum(g.weight for g in v.groups)) for v in o.data.vertices]
        ok(max(a for a, _ in w) <= 4 and all(abs(b - 1) < .02 for _, b in w), f'{o.name}: at most 4 influences, weights sum to 1')
    ok(sum(b.use_deform for b in B) == 54, '54 deform bones'); ok(len(bpy.data.actions) >= 7, f'{len(bpy.data.actions)} poses')
    act('00_Rest_APose'); dr = max((P[b.name].head - b.head_local).length for b in B) * 1000
    ok(dr < .5, f'the rest pose equals the rest bones ({dr:.2f} mm)')
    act('04_Test_Squat_Guard')
    for s in LR: h, k, f = P['thigh' + s].head, P['shin' + s].head, P['foot' + s].head; ok(k.y < min(h.y, f.y), f'knee{s} bends forward')
    act('01_Stance_Front'); L = B['thigh.L'].head_local.z; f0 = [P['foot' + s].head.copy() for s in LR]
    M = P['hips'].matrix.copy(); M.translation += Vector((.05 * L, 0, -.24 * L)); P['hips'].matrix = M; up()
    e = max((P['foot' + s].head - f).length for s, f in zip(LR, f0)) * 1000; ok(e < 1, f'feet stay planted when the hips drop {24 * L:.0f} cm ({e:.2f} mm)')
    q = P['ik_hand.R']; t = P['upper_arm.R'].head + Vector((.04, -.42 * L, .02)); M = q.matrix.copy(); M.translation = t; q.matrix = M; up()
    e = (P['hand.R'].head - t).length * 1000; ok(e < 1, f'the hand reaches its IK target ({e:.2f} mm)')
    q['IK'] = 0.; arm.update_tag(); up(); ok((P['hand.R'].head - t).length > .02, 'IK = 0 hands the arm back to FK')
else:
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; up = bpy.context.view_layer.update; ext = arg[-3:]
    (bpy.ops.import_scene.gltf if ext == 'glb' else bpy.ops.import_scene.fbx)(filepath=arg)
    arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; ms = [o.name for o in bpy.data.objects if o.type == 'MESH' and o.users_scene]
    ok('Body' in ms and len(arm.data.bones) == 55, f'{ext}: body and exactly 55 bones (no IK controls)'); ok(any(i.size[0] >= 1024 for i in bpy.data.images), f'{ext}: colour texture embedded')
    if ext == 'glb':
        ok(len(bpy.data.actions) >= 7, f'glb: {len(bpy.data.actions)} poses'); a = [a for a in bpy.data.actions if 'Punch' in a.name][0]
        ad = arm.animation_data_create(); [ad.nla_tracks.remove(t) for t in list(ad.nla_tracks)]
        ad.action = a; ad.action_slot = a.slots[0]; sc.frame_set(1); up()
    for m in bpy.data.materials:
        t = [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'] if m.node_tree else []
        if t: m.node_tree.nodes.active = t[0]
    hd = arm.matrix_world @ arm.pose.bones['head'].head; sh = arm.matrix_world @ arm.pose.bones['upper_arm.R'].head
    rlib.shot(os.path.abspath(f'v_{ext}.png'), (0, -.1, hd.z * .62), hd.z * 1.45, 62, 4, (900, 900), color='TEXTURE')
    rlib.shot(os.path.abspath(f'v_{ext}_shoulder.png'), sh, .5, 40, 8, (900, 900), color='TEXTURE')
print('VERIFY', 'PASS' if not bad else 'FAIL')
